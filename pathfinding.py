"""Breadth-first search on the grid. All moves cost 1 and are 4-directional."""

from collections import deque

DIRECTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1))


def shortest_paths(start, passable):
    """Breadth-first search over a set of passable cells.

    Returns (distance, parent) dictionaries covering every cell reachable from
    `start`. Use reconstruct_path() to turn `parent` into a route.
    """
    passable = set(passable)
    passable.add(start)

    distance = {start: 0}
    parent = {start: None}
    queue = deque([start])

    while queue:
        current = queue.popleft()
        row, col = current
        for row_change, col_change in DIRECTIONS:
            neighbor = (row + row_change, col + col_change)
            if neighbor in passable and neighbor not in distance:
                distance[neighbor] = distance[current] + 1
                parent[neighbor] = current
                queue.append(neighbor)

    return distance, parent


def reconstruct_path(parent, goal):
    """Route from the search start to `goal` (empty list if unreachable)."""
    if goal not in parent:
        return []

    path = []
    current = goal
    while current is not None:
        path.append(current)
        current = parent[current]

    path.reverse()
    return path


def bfs(start, goal, rows, cols, obstacles):
    """Shortest path from start to goal avoiding `obstacles` (kept for simple use)."""
    passable = {
        (r, c)
        for r in range(rows)
        for c in range(cols)
        if (r, c) not in obstacles
    }
    _, parent = shortest_paths(start, passable)
    return reconstruct_path(parent, goal)


if __name__ == "__main__":
    demo = bfs((1, 1), (10, 15), 15, 20, [(2, 3), (2, 4), (3, 4), (5, 7), (6, 7), (7, 7), (9, 10), (9, 11)])
    print("Calculated path:")
    print(demo)
    print("Number of positions:", len(demo))
