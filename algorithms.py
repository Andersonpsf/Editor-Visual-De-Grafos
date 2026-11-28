"""Algoritmos de grafos. Não usam Tkinter: recebem listas e devolvem resultados."""
import heapq
import math
from collections import deque


def edge_weight(edge):
  """Converte o peso (texto) em número. Rótulos não numéricos valem 1."""
  try:
    value = float(edge.weight)
  except ValueError:
    return 1
  if not math.isfinite(value):
    return 1
  return int(value) if value.is_integer() else value


def build_adjacency_list(vertices, edges):
  """Para cada vértice, lista os pares (vizinho, aresta usada para chegar)."""
  adj = {v: [] for v in vertices}
  for e in edges:
    adj[e.source].append((e.target, e))
    if not e.directed and e.source != e.target:
      adj[e.target].append((e.source, e))  # Não direcionada: vale nos dois sentidos
  return adj


def dfs(vertices, edges, start):
  """Busca em profundidade usando PILHA. Retorna (ordem, arestas, passos)."""
  adj = build_adjacency_list(vertices, edges)
  stack = [(start, None)]  # (vértice, aresta que levou até ele)
  visited = set()
  order, tree, steps = [], [], []

  while stack:
    vertex, used_edge = stack.pop()  # Retira o ÚLTIMO que entrou
    if vertex in visited:
      continue
    visited.add(vertex)
    order.append(vertex)
    if used_edge is not None:
      tree.append(used_edge)

    # Empilha ao contrário para o primeiro vizinho ficar no topo
    for neighbor, e in reversed(adj[vertex]):
      if neighbor not in visited:
        stack.append((neighbor, e))

    content = ", ".join(v.label for v, _ in stack)
    steps.append(f"Visita {vertex.label} | pilha (topo à direita): [{content}]")

  return order, tree, steps


def bfs(vertices, edges, start):
  """Busca em largura usando FILA. Retorna (ordem, arestas, passos)."""
  adj = build_adjacency_list(vertices, edges)
  queue = deque([start])
  visited = {start}
  order, tree, steps = [], [], []

  while queue:
    vertex = queue.popleft()  # Retira o PRIMEIRO que entrou
    order.append(vertex)

    for neighbor, e in adj[vertex]:
      if neighbor not in visited:
        visited.add(neighbor)  # Marca ao entrar, para não enfileirar duas vezes
        queue.append(neighbor)
        tree.append(e)

    content = ", ".join(v.label for v in queue)
    steps.append(f"Visita {vertex.label} | fila (frente à esquerda): [{content}]")

  return order, tree, steps


def dijkstra(vertices, edges, start, end):
  """Menor caminho. Retorna (distância, vértices, arestas) ou None se não houver."""
  if any(edge_weight(e) < 0 for e in edges):
    raise ValueError("Dijkstra não funciona com pesos negativos.")

  adj = build_adjacency_list(vertices, edges)
  dist = {v: math.inf for v in vertices}
  previous = {}  # vértice -> (vértice anterior, aresta usada)
  dist[start] = 0
  # O contador desempata distâncias iguais (o heap não sabe comparar vértices)
  counter = 0
  heap = [(0, counter, start)]

  while heap:
    d, _, vertex = heapq.heappop(heap)  # Sai o de menor distância
    if d > dist[vertex]:
      continue  # Entrada antiga: já achamos caminho melhor
    if vertex == end:
      break
    for neighbor, e in adj[vertex]:
      new_dist = d + edge_weight(e)
      if new_dist < dist[neighbor]:
        dist[neighbor] = new_dist
        previous[neighbor] = (vertex, e)
        counter += 1
        heapq.heappush(heap, (new_dist, counter, neighbor))

  if dist[end] == math.inf:
    return None

  # Reconstrói o caminho de trás para frente
  path, path_edges = [end], []
  while path[-1] != start:
    vertex, e = previous[path[-1]]
    path.append(vertex)
    path_edges.append(e)
  path.reverse()
  path_edges.reverse()
  return dist[end], path, path_edges


def kruskal(vertices, edges):
  """Árvore geradora mínima (direções ignoradas). Retorna (total, arestas, passos)."""
  parent = {v: v for v in vertices}  # União-busca: cada um começa em seu grupo

  def find(v):
    """Retorna o representante do grupo de v."""
    while parent[v] != v:
      parent[v] = parent[parent[v]]  # Encurta o caminho
      v = parent[v]
    return v

  total, tree, steps = 0, [], []

  for e in sorted(edges, key=edge_weight):  # Da mais barata para a mais cara
    root_a, root_b = find(e.source), find(e.target)
    name = f"{e.source.label} - {e.target.label} (peso {edge_weight(e)})"
    if root_a != root_b:
      parent[root_a] = root_b  # Junta os dois grupos
      tree.append(e)
      total += edge_weight(e)
      steps.append(f"Aceita  {name}")
    else:
      steps.append(f"Rejeita {name}: formaria ciclo")

  return total, tree, steps