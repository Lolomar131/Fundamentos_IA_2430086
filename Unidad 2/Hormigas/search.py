"""Búsqueda de grafos sin dependencias gráficas ni modelos de lenguaje."""
from collections import deque
from dataclasses import dataclass, field

@dataclass
class Board:
    rows: int = 12
    cols: int = 16
    start: tuple = (1, 1)
    food: tuple = (5, 7)
    goal: tuple = (10, 14)
    walls: set = field(default_factory=set)

    def neighbors(self, cell):
        r, c = cell
        for dr, dc in [(-1, 0), (0, 1), (1, 0), (0, -1)]:
            nxt = (r + dr, c + dc)
            if 0 <= nxt[0] < self.rows and 0 <= nxt[1] < self.cols and nxt not in self.walls:
                yield nxt

@dataclass
class Result:
    visited: list
    path: list
    frontier: list


def search(board, start, target, algorithm):
    if algorithm not in ('BFS', 'DFS'):
        raise ValueError('Algoritmo inválido')
    for cell in (start, target):
        if cell in board.walls or not (0 <= cell[0] < board.rows and 0 <= cell[1] < board.cols):
            raise ValueError('Inicio y destino deben ser celdas libres del tablero')
    pending = deque([start])
    parent = {start: None}
    visited, sizes = [], []
    while pending:
        cell = pending.popleft() if algorithm == 'BFS' else pending.pop()
        visited.append(cell)
        if cell == target:
            sizes.append(len(pending))
            path = []
            while cell is not None:
                path.append(cell)
                cell = parent[cell]
            return Result(visited, path[::-1], sizes)
        neighbors = list(board.neighbors(cell))
        for nxt in neighbors if algorithm == 'BFS' else reversed(neighbors):
            if nxt not in parent:
                parent[nxt] = cell
                pending.append(nxt)
        sizes.append(len(pending))
    return Result(visited, [], sizes)


def mission(board, algorithm):
    first = search(board, board.start, board.food, algorithm)
    return [first, search(board, board.food, board.goal, algorithm)] if first.path else [first]
