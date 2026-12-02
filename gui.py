import math
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
import algorithms
from models import Edge, Vertex
from utils import calculate_distance, point_to_segment_distance


class GraphEditor:

  def __init__(self, root):
    self.root = root
    self.root.title("Editor Visual de Grafos")
    self.root.geometry("950x650")

    # Estruturas de Dados
    self.vertices = []
    self.edges = []
    self.vertex_counter = 1

    # Estado da Aplicação
    self.mode = tk.StringVar(value="add_vertex")
    self.selected_vertex_for_edge = None
    self.dragged_vertex = None

    # Elementos destacados pelo último algoritmo executado
    self.highlight_vertices = set()
    self.highlight_edges = set()

    self._setup_ui()
    self._setup_menu()

  def _setup_ui(self):
    # 1. Barra de Ferramentas Superior
    self.toolbar = tk.Frame(self.root, bg="#f0f0f0", bd=2, relief=tk.RAISED)
    self.toolbar.pack(side=tk.TOP, fill=tk.X)

    tk.Label(
        self.toolbar, text="Modo:", bg="#f0f0f0", font=("Arial", 10, "bold")
    ).pack(side=tk.LEFT, padx=8, pady=5)

    modes = [
        ("Mover", "select"),
        ("Adicionar Vértice", "add_vertex"),
        ("Adicionar Aresta", "add_edge"),
        ("Remover", "remove"),
    ]

    for text, mode_value in modes:
      rb = tk.Radiobutton(
          self.toolbar,
          text=text,
          value=mode_value,
          variable=self.mode,
          indicatoron=0,
          padx=10,
          pady=5,
          bg="#ffffff",
          selectcolor="#d0e0ff",
          command=self._on_mode_change,
      )
      rb.pack(side=tk.LEFT, padx=3, pady=5)

    # Botões Extras na Barra de Ferramentas
    btn_matrix = tk.Button(
        self.toolbar,
        text="Matriz de Adjacência",
        command=self.show_adjacency_matrix,
        bg="#e1f5fe",
    )
    btn_matrix.pack(side=tk.RIGHT, padx=5, pady=5)

    btn_clear = tk.Button(
        self.toolbar,
        text="Limpar Tudo",
        command=self.clear_all,
        bg="#ffebee",
    )
    btn_clear.pack(side=tk.RIGHT, padx=5, pady=5)

    btn_export = tk.Button(
        self.toolbar,
        text="Exportar Grafo",
        command=self.export_graph,
        bg="#e8f5e9",
    )
    btn_export.pack(side=tk.RIGHT, padx=5, pady=5)

    btn_import = tk.Button(
        self.toolbar,
        text="Importar Grafo",
        command=self.import_graph,
        bg="#fff8e1",
    )
    btn_import.pack(side=tk.RIGHT, padx=5, pady=5)

    # 2. Tela de Desenho (Canvas)
    self.canvas = tk.Canvas(self.root, bg="white")
    self.canvas.pack(fill=tk.BOTH, expand=True)

    # Eventos do Mouse
    self.canvas.bind("<Button-1>", self.on_canvas_click)
    self.canvas.bind("<B1-Motion>", self.on_canvas_drag)
    self.canvas.bind("<ButtonRelease-1>", self.on_canvas_release)
    self.canvas.bind("<Double-Button-1>", self.on_canvas_double_click)

    # 3. Barra de Status Inferior
    self.status_var = tk.StringVar(
        value="Modo Adicionar Vértice: Clique em um local livre do canvas para criar um nó."
    )
    status_bar = tk.Label(
        self.root,
        textvariable=self.status_var,
        bd=1,
        relief=tk.SUNKEN,
        anchor=tk.W,
        bg="#fafafa",
    )
    status_bar.pack(side=tk.BOTTOM, fill=tk.X)

  def _setup_menu(self):
    """Cria o menu "Algoritmos" no topo da janela."""
    menubar = tk.Menu(self.root)
    menu = tk.Menu(menubar, tearoff=0)
    menu.add_command(
        label="Busca em Profundidade (Pilha)", command=self.run_dfs
    )
    menu.add_command(label="Busca em Largura (Fila)", command=self.run_bfs)
    menu.add_command(
        label="Menor Caminho (Dijkstra)", command=self.run_dijkstra
    )
    menu.add_command(
        label="Árvore Geradora Mínima (Kruskal)", command=self.run_kruskal
    )
    menu.add_separator()
    menu.add_command(label="Limpar Destaque", command=self.clear_highlight)
    menubar.add_cascade(label="Algoritmos", menu=menu)
    self.root.config(menu=menubar)

  def _on_mode_change(self):
    """Atualiza o texto da barra de status e limpa seleções pendentes ao trocar de modo."""
    self.selected_vertex_for_edge = None
    self.dragged_vertex = None
    self.clear_highlight()

    m = self.mode.get()
    if m == "add_vertex":
      self.status_var.set(
          "Modo Adicionar Vértice: Clique em um local livre do canvas."
      )
    elif m == "select":
      self.status_var.set(
          "Modo Mover: Clique e arraste um vértice. Duplo clique para editar."
      )
    elif m == "add_edge":
      self.status_var.set(
          "Modo Adicionar Aresta: Clique no vértice de ORIGEM."
      )
    elif m == "remove":
      self.status_var.set(
          "Modo Remover: Clique sobre um vértice ou aresta para excluí-lo."
      )

  def label_exists(self, label, ignore_vertex=None):
    """Verifica se já existe outro vértice com o mesmo rótulo."""
    return any(
        v.label == label and v is not ignore_vertex for v in self.vertices
    )

  def get_vertex_at(self, x, y):
    """Verifica se o clique (x, y) ocorreu dentro de algum vértice existente."""
    for v in reversed(self.vertices):
      if calculate_distance(x, y, v.x, v.y) <= v.radius:
        return v
    return None

  def _get_edge_geometry(self, edge):
    """Calcula os pontos de desenho (x1, y1, cx, cy, x2, y2, lx, ly) de uma aresta.

    Para arestas múltiplas entre os mesmos vértices (mesmo sentido ou sentidos opostos),
    gera um ponto de controle (cx, cy) deslocado perpendicularmente para formar um arco curvo.
    """
    src, tgt = edge.source, edge.target

    # Todas as arestas que conectam o mesmo par de vértices (em qualquer direção)
    pair_edges = [
        e
        for e in self.edges
        if {e.source, e.target} == {src, tgt}
    ]
    total = len(pair_edges)
    idx = pair_edges.index(edge)

    # Caso especial: laço (self-loop)
    if src == tgt:
      extra = idx * 12
      return (src.x, src.y, None, None, src.x, src.y, extra, extra)

    # Deslocamento simétrico ao redor da linha central:
    # 1 aresta -> [0]
    # 2 arestas -> [-28, +28]
    # 3 arestas -> [-36, 0, +36]
    spacing = 36 if total > 2 else 28
    offset = (idx - (total - 1) / 2) * spacing

    # Usa uma direção de referência fixa (menor índice -> maior índice) para que
    # o vetor perpendicular aponte sempre para lados diferentes em cada aresta
    if self.vertices.index(src) < self.vertices.index(tgt):
      ref_a, ref_b = src, tgt
    else:
      ref_a, ref_b = tgt, src

    ref_angle = math.atan2(ref_b.y - ref_a.y, ref_b.x - ref_a.x)
    perp_x = -math.sin(ref_angle)
    perp_y = math.cos(ref_angle)

    mid_x = (src.x + tgt.x) / 2
    mid_y = (src.y + tgt.y) / 2

    # Ponto de controle da curva (coincide com o ponto médio quando offset == 0)
    ctrl_x = mid_x + perp_x * offset
    ctrl_y = mid_y + perp_y * offset

    # Ângulo de saída em src e ângulo de chegada em tgt apontando para o ponto de controle
    start_angle = math.atan2(ctrl_y - src.y, ctrl_x - src.x)
    end_angle = math.atan2(tgt.y - ctrl_y, tgt.x - ctrl_x)

    x1 = src.x + src.radius * math.cos(start_angle)
    y1 = src.y + src.radius * math.sin(start_angle)
    x2 = tgt.x - tgt.radius * math.cos(end_angle)
    y2 = tgt.y - tgt.radius * math.sin(end_angle)

    # Posição do rótulo do peso (na crista da curva)
    if offset == 0:
      label_x = mid_x + perp_x * 13
      label_y = mid_y + perp_y * 13
    else:
      sign = 1 if offset > 0 else -1
      # No spline quadrático do Tkinter, o ponto médio da curva fica a ~0.5 * offset
      curve_mid_x = mid_x + perp_x * (offset * 0.55)
      curve_mid_y = mid_y + perp_y * (offset * 0.55)
      label_x = curve_mid_x + perp_x * (12 * sign)
      label_y = curve_mid_y + perp_y * (12 * sign)

    return x1, y1, ctrl_x, ctrl_y, x2, y2, label_x, label_y

  def get_edge_at(self, x, y):
    """Verifica se o clique (x, y) ocorreu próximo a alguma aresta existente."""
    for edge in reversed(self.edges):
      if edge.source == edge.target:
        v = edge.source
        _, _, _, _, _, _, extra, _ = self._get_edge_geometry(edge)
        loop_center_y = v.y - v.radius - 15 - extra / 2
        if calculate_distance(x, y, v.x, loop_center_y) <= 15 + extra / 2:
          return edge
      else:
        x1, y1, ctrl_x, ctrl_y, x2, y2, label_x, label_y = (
            self._get_edge_geometry(edge)
        )
        # Verifica também clique próximo ao texto do peso
        if calculate_distance(x, y, label_x, label_y) <= 10:
          return edge

        # Verifica proximidade aos dois segmentos que aproximam o arco
        d1 = point_to_segment_distance(x, y, x1, y1, ctrl_x, ctrl_y)
        d2 = point_to_segment_distance(x, y, ctrl_x, ctrl_y, x2, y2)
        if min(d1, d2) <= 8:
          return edge
    return None

  def on_canvas_click(self, event):
    """Gerencia o evento de clique simples com base no modo ativo."""
    x, y = event.x, event.y
    current_mode = self.mode.get()
    self.clear_highlight()

    # --- MODO: MOVER ---
    if current_mode == "select":
      self.dragged_vertex = self.get_vertex_at(x, y)

    # --- MODO: ADICIONAR VÉRTICE ---
    elif current_mode == "add_vertex":
      if not self.get_vertex_at(x, y):
        while self.label_exists(f"V{self.vertex_counter}"):
          self.vertex_counter += 1
        default_name = f"V{self.vertex_counter}"

        name = simpledialog.askstring(
            "Novo Vértice",
            "Nome do Vértice:",
            initialvalue=default_name,
            parent=self.root,
        )

        if name is not None and name.strip() != "":
          clean_name = name.strip()
          if self.label_exists(clean_name):
            messagebox.showwarning(
                "Nome Duplicado",
                f"Já existe um vértice chamado '{clean_name}'. Escolha outro nome.",
                parent=self.root,
            )
            return

          new_vertex = Vertex(self.vertex_counter, clean_name, x, y)
          self.vertices.append(new_vertex)
          self.vertex_counter += 1
          self.redraw_canvas()

    # --- MODO: ADICIONAR ARESTA ---
    elif current_mode == "add_edge":
      clicked_vertex = self.get_vertex_at(x, y)

      if clicked_vertex:
        if self.selected_vertex_for_edge is None:
          self.selected_vertex_for_edge = clicked_vertex
          self.status_var.set(
              f"Origem selecionada: '{clicked_vertex.label}'. Agora clique no vértice de DESTINO."
          )
          self.redraw_canvas()
        else:
          source_v = self.selected_vertex_for_edge
          target_v = clicked_vertex

          weight = simpledialog.askstring(
              "Nova Aresta",
              "Peso/Rótulo da aresta:",
              initialvalue="1",
              parent=self.root,
          )

          if weight is not None:
            is_directed = messagebox.askyesno(
                "Direção da Aresta",
                "A aresta é direcionada (com seta)?",
                parent=self.root,
            )
            new_edge = Edge(
                source_v, target_v, weight=weight, directed=is_directed
            )
            self.edges.append(new_edge)

          self.selected_vertex_for_edge = None
          self.status_var.set(
              "Aresta criada! Clique no próximo vértice de origem."
          )
          self.redraw_canvas()
      else:
        self.selected_vertex_for_edge = None
        self.status_var.set(
            "Seleção cancelada. Clique no vértice de ORIGEM."
        )
        self.redraw_canvas()

    # --- MODO: REMOVER ELEMENTO ---
    elif current_mode == "remove":
      clicked_vertex = self.get_vertex_at(x, y)
      if clicked_vertex:
        self.remove_vertex(clicked_vertex)
        return

      clicked_edge = self.get_edge_at(x, y)
      if clicked_edge:
        self.remove_edge(clicked_edge)
        return

  def on_canvas_drag(self, event):
    """Move o vértice arrastado acompanhando o cursor."""
    if self.mode.get() == "select" and self.dragged_vertex is not None:
      self.dragged_vertex.x = event.x
      self.dragged_vertex.y = event.y
      self.redraw_canvas()

  def on_canvas_release(self, event):
    """Finaliza o arrasto ao soltar o botão do mouse."""
    self.dragged_vertex = None

  def on_canvas_double_click(self, event):
    """Trata o duplo clique no canvas para alterar rótulos ou pesos."""
    x, y = event.x, event.y
    self.clear_highlight()

    # 1. Tenta alterar Vértice
    clicked_vertex = self.get_vertex_at(x, y)
    if clicked_vertex:
      new_name = simpledialog.askstring(
          "Alterar Vértice",
          "Novo nome/rótulo:",
          initialvalue=clicked_vertex.label,
          parent=self.root,
      )
      if new_name is not None and new_name.strip() != "":
        clean_name = new_name.strip()
        if self.label_exists(clean_name, ignore_vertex=clicked_vertex):
          messagebox.showwarning(
              "Nome Duplicado",
              f"Já existe um vértice chamado '{clean_name}'. Escolha outro nome.",
              parent=self.root,
          )
          return

        clicked_vertex.label = clean_name
        self.redraw_canvas()
      return

    # 2. Tenta alterar Aresta
    clicked_edge = self.get_edge_at(x, y)
    if clicked_edge:
      new_weight = simpledialog.askstring(
          "Alterar Aresta",
          "Novo peso/rótulo:",
          initialvalue=clicked_edge.weight,
          parent=self.root,
      )
      if new_weight is not None:
        is_directed = messagebox.askyesno(
            "Direção da Aresta",
            "A aresta é direcionada?",
            parent=self.root,
        )
        clicked_edge.weight = new_weight
        clicked_edge.directed = is_directed
        self.redraw_canvas()

  def remove_vertex(self, vertex):
    """Remove um vértice e limpa todas as arestas ligadas a ele."""
    self.vertices.remove(vertex)
    self.edges = [
        e for e in self.edges if e.source != vertex and e.target != vertex
    ]
    if self.selected_vertex_for_edge == vertex:
      self.selected_vertex_for_edge = None
    if self.dragged_vertex == vertex:
      self.dragged_vertex = None
    self.redraw_canvas()

  def remove_edge(self, edge):
    """Remove uma aresta específica."""
    self.edges.remove(edge)
    self.redraw_canvas()

  def clear_all(self):
    """Limpa todo o grafo do canvas."""
    if messagebox.askyesno(
        "Limpar Tudo",
        "Deseja remover todos os vértices e arestas?",
        parent=self.root,
    ):
      self.vertices.clear()
      self.edges.clear()
      self.highlight_vertices.clear()
      self.highlight_edges.clear()
      self.vertex_counter = 1
      self.selected_vertex_for_edge = None
      self.dragged_vertex = None
      self.redraw_canvas()

  def redraw_canvas(self):
    """Limpa o canvas e redesenha todas as arestas e vértices."""
    self.canvas.delete("all")

    # As arestas destacadas são desenhadas por último, para ficarem por cima
    for e in sorted(self.edges, key=lambda e: e in self.highlight_edges):
      self.draw_edge(e)

    for v in self.vertices:
      is_selected = v == self.selected_vertex_for_edge
      fill_color = "#ff8a80" if is_selected else "#82b1ff"
      outline_color = "#d50000" if is_selected else "#2979ff"
      if v in self.highlight_vertices:
        fill_color, outline_color = "#a5d6a7", "#2e7d32"

      self.canvas.create_oval(
          v.x - v.radius,
          v.y - v.radius,
          v.x + v.radius,
          v.y + v.radius,
          fill=fill_color,
          outline=outline_color,
          width=2,
      )

      self.canvas.create_text(
          v.x,
          v.y,
          text=v.label,
          font=("Arial", 10, "bold"),
          fill="#ffffff" if is_selected else "#000000",
      )

  def draw_edge(self, edge):
    """Calcula as posições e desenha uma única aresta no canvas."""
    src, tgt = edge.source, edge.target
    highlighted = edge in self.highlight_edges
    line_color = "#2e7d32" if highlighted else "#37474f"
    line_width = 4 if highlighted else 2

    if src == tgt:
      r = src.radius
      _, _, _, _, _, _, extra, _ = self._get_edge_geometry(edge)
      self.canvas.create_oval(
          src.x - r - extra / 2,
          src.y - 2 * r - 10 - extra,
          src.x + r + extra / 2,
          src.y,
          outline=line_color,
          width=line_width,
      )
      self.canvas.create_text(
          src.x,
          src.y - 2 * r - 18 - extra,
          text=edge.weight,
          font=("Arial", 9, "bold"),
          fill="#c62828",
      )
      return

    x1, y1, ctrl_x, ctrl_y, x2, y2, label_x, label_y = (
        self._get_edge_geometry(edge)
    )
    arrow_opt = tk.LAST if edge.directed else None

    self.canvas.create_line(
        x1,
        y1,
        ctrl_x,
        ctrl_y,
        x2,
        y2,
        smooth=True,
        splinesteps=24,
        fill=line_color,
        width=line_width,
        arrow=arrow_opt,
        arrowshape=(10, 12, 5),
    )

    self.canvas.create_text(
        label_x,
        label_y,
        text=edge.weight,
        font=("Arial", 9, "bold"),
        fill="#c62828",
    )

  def build_adjacency_matrix(self):
    """Monta e retorna a matriz de adjacência do grafo atual."""
    n = len(self.vertices)
    matrix = [[0] * n for _ in range(n)]

    for edge in self.edges:
      i = self.vertices.index(edge.source)
      j = self.vertices.index(edge.target)
      weight_val = algorithms.edge_weight(edge)

      matrix[i][j] += weight_val

      if not edge.directed and i != j:
        matrix[j][i] += weight_val

    return matrix

  def export_graph(self):
    """Salva o grafo em um .txt no formato de matriz de adjacência."""
    if not self.vertices:
      messagebox.showinfo("Exportar Grafo", "O grafo está vazio!")
      return

    path = filedialog.asksaveasfilename(
        title="Exportar grafo",
        defaultextension=".txt",
        filetypes=(
            ("Arquivos de texto", "*.txt"),
            ("Todos os arquivos", "*.*"),
        ),
    )
    if not path:
      return

    lines = [";".join(v.label.replace(";", ",") for v in self.vertices)]
    for row in self.build_adjacency_matrix():
      lines.append(";".join(str(val) for val in row))

    try:
      with open(path, "w", encoding="utf-8") as file:
        file.write("\n".join(lines) + "\n")
    except OSError as error:
      messagebox.showerror(
          "Exportar Grafo", f"Não foi possível salvar:\n{error}"
      )
      return

    self.status_var.set(f"Grafo exportado para: {path}")

  def parse_matrix(self, text):
    """Converte o texto do arquivo em (nomes, matriz). Gera ValueError se inválido."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
      raise ValueError("O arquivo está vazio.")

    separator = ";" if ";" in text else None
    rows = [[item.strip() for item in line.split(separator)] for line in lines]

    if len(rows) == len(rows[-1]) + 1:
      labels = rows.pop(0)
      if len(rows) == 1:
        labels = [lines[0]]
    else:
      labels = [f"V{i + 1}" for i in range(len(rows))]

    n = len(rows)
    if n == 0 or len(labels) != n or any(len(row) != n for row in rows):
      raise ValueError(
          "A matriz precisa ser quadrada (N linhas por N colunas)."
      )

    if any(label == "" for label in labels):
      raise ValueError("Há um vértice sem nome na primeira linha.")

    if len(set(labels)) != len(labels):
      raise ValueError("Há nomes de vértices duplicados no cabeçalho.")

    matrix = []
    for row in rows:
      values = []
      for item in row:
        try:
          val = float(item)
        except ValueError:
          raise ValueError(f"Valor não numérico na matriz: '{item}'")
        if not math.isfinite(val):
          raise ValueError(f"Valor inválido na matriz: '{item}'")
        values.append(int(val) if val.is_integer() else val)
      matrix.append(values)

    return labels, matrix

  def load_matrix(self, labels, matrix):
    """Substitui o grafo atual pelo grafo descrito na matriz."""
    self.vertices.clear()
    self.edges.clear()
    self.highlight_vertices.clear()
    self.highlight_edges.clear()
    self.selected_vertex_for_edge = None
    self.dragged_vertex = None

    self.canvas.update_idletasks()
    width = max(self.canvas.winfo_width(), 400)
    height = max(self.canvas.winfo_height(), 400)
    cx, cy = width / 2, height / 2
    n = len(labels)
    radius = 0 if n == 1 else min(width, height) / 2 - 60

    for i, label in enumerate(labels):
      angle = 2 * math.pi * i / n - math.pi / 2
      x = cx + radius * math.cos(angle)
      y = cy + radius * math.sin(angle)
      self.vertices.append(Vertex(i + 1, label, x, y))

    self.vertex_counter = n + 1

    for i in range(n):
      for j in range(i, n):
        ida, volta = matrix[i][j], matrix[j][i]
        a, b = self.vertices[i], self.vertices[j]

        if ida == volta:
          if ida != 0:
            self.edges.append(Edge(a, b, weight=ida, directed=False))
        else:
          if ida != 0:
            self.edges.append(Edge(a, b, weight=ida, directed=True))
          if volta != 0:
            self.edges.append(Edge(b, a, weight=volta, directed=True))

    self.redraw_canvas()

  def import_graph(self):
    """Escolhe um .txt com uma matriz de adjacência e desenha o grafo."""
    path = filedialog.askopenfilename(
        title="Importar grafo",
        filetypes=(
            ("Arquivos de texto", "*.txt"),
            ("Todos os arquivos", "*.*"),
        ),
    )
    if not path:
      return

    try:
      with open(path, "r", encoding="utf-8-sig") as file:
        labels, matrix = self.parse_matrix(file.read())
    except (OSError, ValueError) as error:
      messagebox.showerror(
          "Importar Grafo", f"Não foi possível importar:\n{error}"
      )
      return

    if self.vertices and not messagebox.askyesno(
        "Importar Grafo", "O grafo atual será substituído. Continuar?"
    ):
      return

    self.load_matrix(labels, matrix)
    self.status_var.set(f"Grafo importado de: {path}")

  def show_adjacency_matrix(self):
    """Gera e exibe a Matriz de Adjacência em uma nova janela."""
    if not self.vertices:
      messagebox.showinfo("Matriz de Adjacência", "O grafo está vazio!")
      return

    matrix = self.build_adjacency_matrix()

    labels = [v.label for v in self.vertices]
    header = "    " + "  ".join(f"{lbl:>6}" for lbl in labels)
    lines = [header, "-" * len(header)]

    for idx, row in enumerate(matrix):
      row_str = f"{labels[idx]:>3} |" + "  ".join(f"{val:>6}" for val in row)
      lines.append(row_str)

    self.show_text("Matriz de Adjacência", "\n".join(lines))

  def show_text(self, title, content):
    """Exibe um texto, apenas para leitura, em uma nova janela."""
    win = tk.Toplevel(self.root)
    win.title(title)
    win.geometry("500x350")

    text_widget = tk.Text(
        win,
        font=("Courier", 10, "bold"),
        bg="#ffffff",
        fg="#000000",
        padx=10,
        pady=10,
    )
    text_widget.insert(tk.END, content)

    text_widget.config(state=tk.DISABLED)
    text_widget.pack(fill=tk.BOTH, expand=True)

    win.lift()
    win.focus_force()

  # --- ALGORITMOS ---

  def ask_vertex(self, title, prompt):
    """Pede o nome de um vértice. Retorna o vértice ou None."""
    name = simpledialog.askstring(title, prompt, parent=self.root)
    if name is None:
      return None
    for v in self.vertices:
      if v.label == name.strip():
        return v
    messagebox.showerror(title, f"Vértice '{name}' não encontrado.")
    return None

  def highlight(self, vertices, edges):
    """Pinta de verde os vértices e arestas do resultado."""
    self.highlight_vertices = set(vertices)
    self.highlight_edges = set(edges)
    self.redraw_canvas()

  def clear_highlight(self):
    """Volta o desenho às cores normais."""
    self.highlight([], [])

  def run_search(self, title, search):
    """Parte comum entre a busca em profundidade e a em largura."""
    start = self.ask_vertex(title, "Vértice inicial:")
    if start is None:
      return
    order, tree, steps = search(self.vertices, self.edges, start)
    self.highlight(order, tree)
    result = "Ordem de visita: " + " -> ".join(v.label for v in order)
    self.show_text(title, result + "\n\n" + "\n".join(steps))

  def run_dfs(self):
    self.run_search("Busca em Profundidade (Pilha)", algorithms.dfs)

  def run_bfs(self):
    self.run_search("Busca em Largura (Fila)", algorithms.bfs)

  def run_dijkstra(self):
    title = "Menor Caminho (Dijkstra)"
    start = self.ask_vertex(title, "Vértice de origem:")
    if start is None:
      return
    end = self.ask_vertex(title, "Vértice de destino:")
    if end is None:
      return
    try:
      result = algorithms.dijkstra(self.vertices, self.edges, start, end)
    except ValueError as error:
      messagebox.showerror(title, str(error))
      return
    if result is None:
      self.clear_highlight()
      messagebox.showinfo(title, "Não existe caminho entre esses vértices.")
      return
    distance, path, path_edges = result
    self.highlight(path, path_edges)
    route = " -> ".join(v.label for v in path)
    self.show_text(title, f"Caminho: {route}\nCusto total: {distance}")

  def run_kruskal(self):
    title = "Árvore Geradora Mínima (Kruskal)"
    if not self.vertices:
      messagebox.showinfo(title, "O grafo está vazio!")
      return
    total, tree, steps = algorithms.kruskal(self.vertices, self.edges)
    self.highlight(self.vertices, tree)
    text = f"Peso total: {total}\n\n" + "\n".join(steps)
    if any(e.directed for e in self.edges):
      text += "\n\nAtenção: as direções das arestas foram ignoradas."
    if len(tree) < len(self.vertices) - 1:
      text += "\n\nO grafo é desconexo: o resultado é uma floresta."
    self.show_text(title, text)