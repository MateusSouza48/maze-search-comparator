"""
Maze Search Algorithm Comparator (DFS, BFS, Greedy Best-First Search, A*)

Built on top of the base Maze and Frontier structure from Harvard's CS50AI (Week 0),
extended to compare uninformed and informed search strategies with step counts,
explored states, execution time, and animated GIF visualizations.
"""

import statistics
import sys
import time


def manhattan_distance(state, goal):
    """
    Estimates the distance between two grid cells ignoring walls.
    Since movement is only up, down, left, or right, this serves as our heuristic h(n).
    """
    return abs(state[0] - goal[0]) + abs(state[1] - goal[1])


class Node:
    """Represents a single position in the search tree along with how we got there."""

    def __init__(self, state, parent, action, cost=0):
        self.state = state    # Current (row, col) position in the maze
        self.parent = parent  # Previous Node, used later to reconstruct the path
        self.action = action  # Move taken from parent to reach this state
        self.cost = cost      # g(n): total steps taken from the start


class StackFrontier:
    """
    LIFO (Last-In, First-Out) frontier used by Depth-First Search (DFS).
    Always explores the most recently discovered node first.
    """

    def __init__(self):
        self.frontier = []

    def add(self, node):
        """Adds a new node to the frontier."""
        self.frontier.append(node)

    def contains_state(self, state):
        """Checks if a given (row, col) coordinate is already waiting in the frontier."""
        return any(node.state == state for node in self.frontier)

    def empty(self):
        """Returns True if there are no more nodes left to explore."""
        return len(self.frontier) == 0

    def remove(self):
        """Removes and returns the last node added (stack behavior)."""
        if self.empty():
            raise Exception("empty frontier")
        node = self.frontier[-1]
        self.frontier = self.frontier[:-1]
        return node


class QueueFrontier(StackFrontier):
    """
    First-In, First-Out - frontier used by Breadth-First Search (BFS).
    Explores the maze layer by layer, guaranteeing the shortest path.
    """

    def remove(self):
        """Removes and returns the oldest node in the frontier (like a normal queue)."""
        if self.empty():
            raise Exception("empty frontier")
        node = self.frontier[0]
        self.frontier = self.frontier[1:]
        return node


class GreedyFrontier(StackFrontier):
    """
    Frontier for Greedy Best-First Search.
    Always picks the node that looks closest to the goal using only h(n).
    """

    def __init__(self, goal):
        super().__init__()
        self.goal = goal

    def remove(self):
        """Finds and removes the node with the lowest Manhattan distance to the goal."""
        if self.empty():
            raise Exception("empty frontier")

        best_node = self.frontier[0]
        best_h = manhattan_distance(best_node.state, self.goal)

        for node in self.frontier:
            h = manhattan_distance(node.state, self.goal)
            if h < best_h:
                best_h = h
                best_node = node

        self.frontier.remove(best_node)
        return best_node


class AStarFrontier(StackFrontier):
    """
    Frontier for A* Search.
    Balances the distance already walked g(n) with the estimated distance left h(n).
    """

    def __init__(self, goal):
        super().__init__()
        self.goal = goal

    def replace_if_better(self, node):
        """Replaces an existing frontier node with the same state if the new path is cheaper."""
        for i, existing in enumerate(self.frontier):
            if existing.state == node.state:
                if node.cost < existing.cost:
                    self.frontier[i] = node
                return True
        return False

    def remove(self):
        """Finds and removes the node with the lowest total score f(n) = g(n) + h(n)."""
        if self.empty():
            raise Exception("empty frontier")

        best_node = self.frontier[0]
        best_f = best_node.cost + manhattan_distance(best_node.state, self.goal)

        for node in self.frontier:
            f = node.cost + manhattan_distance(node.state, self.goal)
            if f < best_f:
                best_f = f
                best_node = node

        self.frontier.remove(best_node)
        return best_node


class Maze:
    """Loads a text-based maze, solves it with different algorithms, and exports visuals."""

    def __init__(self, filename):
        """Reads a .txt maze file and maps out walls, start ('A'), and goal ('B')."""
        with open(filename) as f:
            contents = f.read()

        # Make sure the maze has valid start and end points
        if contents.count("A") != 1:
            raise Exception("maze must have exactly one start point")
        if contents.count("B") != 1:
            raise Exception("maze must have exactly one goal")

        contents = contents.splitlines()
        self.height = len(contents)
        self.width = max(len(line) for line in contents)

        # Build a 2D boolean grid where True represents a wall
        self.walls = []
        for i in range(self.height):
            row = []
            for j in range(self.width):
                try:
                    if contents[i][j] == "A":
                        self.start = (i, j)
                        row.append(False)
                    elif contents[i][j] == "B":
                        self.goal = (i, j)
                        row.append(False)
                    elif contents[i][j] == " ":
                        row.append(False)
                    else:
                        row.append(True)
                except IndexError:
                    row.append(False)
            self.walls.append(row)

        # Metrics and state tracked during each solve() run
        self.solution = None
        self.explored = set()
        self.explored_order = []  # Preserves visit order for the GIF animation
        self.num_explored = 0
        self.solve_time = 0

    def print(self, show_explored=False):
        """Prints the maze in the terminal with walls, path (*), and optionally explored cells (.)."""
        solution = self.solution[1] if self.solution is not None else None
        print()
        for i, row in enumerate(self.walls):
            for j, col in enumerate(row):
                if col:
                    print("█", end="")
                elif (i, j) == self.start:
                    print("A", end="")
                elif (i, j) == self.goal:
                    print("B", end="")
                elif solution is not None and (i, j) in solution:
                    print("*", end="")
                elif show_explored and (i, j) in self.explored:
                    print(".", end="")
                else:
                    print(" ", end="")
            print()
        print()

    def neighbors(self, state):
        """Returns all valid, non-wall neighboring cells reachable in one move."""
        row, col = state
        candidates = [
            ("up", (row - 1, col)),
            ("down", (row + 1, col)),
            ("left", (row, col - 1)),
            ("right", (row, col + 1))
        ]

        result = []
        for action, (r, c) in candidates:
            if 0 <= r < self.height and 0 <= c < self.width and not self.walls[r][c]:
                result.append((action, (r, c)))
        return result

    def solve(self, method="dfs"):
        """
        Solves the maze using the selected algorithm ('dfs', 'bfs', 'greedy', or 'astar')
        and records explored states and execution time in milliseconds.
        """
        # Clear data from any previous run so we can compare algorithms on the same maze
        self.num_explored = 0
        self.solution = None
        self.explored = set()
        self.explored_order = []

        start_time = time.perf_counter()

        # Pick the frontier data structure that defines the search strategy
        start = Node(state=self.start, parent=None, action=None, cost=0)
        if method == "dfs":
            frontier = StackFrontier()
        elif method == "bfs":
            frontier = QueueFrontier()
        elif method == "greedy":
            frontier = GreedyFrontier(self.goal)
        elif method == "astar":
            frontier = AStarFrontier(self.goal)
        else:
            raise Exception("unknown search method")

        frontier.add(start)

        while True:
            # If the frontier is empty, there is no path from A to B
            if frontier.empty():
                raise Exception("no solution")

            node = frontier.remove()
            self.num_explored += 1

            # Goal reached: walk backward through parents to rebuild the path
            if node.state == self.goal:
                actions = []
                cells = []
                while node.parent is not None:
                    actions.append(node.action)
                    cells.append(node.state)
                    node = node.parent
                actions.reverse()
                cells.reverse()
                self.solution = (actions, cells)
                self.solve_time = (time.perf_counter() - start_time) * 1000
                return

            # Mark cell as visited so we don't loop back to it
            self.explored.add(node.state)
            self.explored_order.append(node.state)

            # Expand current node and queue unvisited neighbors
            for action, state in self.neighbors(node.state):
                if state in self.explored:
                    continue

                child = Node(
                    state=state,
                    parent=node,
                    action=action,
                    cost=node.cost + 1
                )

                if isinstance(frontier, AStarFrontier):
                    if not frontier.replace_if_better(child):
                        frontier.add(child)
                elif not frontier.contains_state(state):
                    frontier.add(child)

    def _draw_frame(self, explored_cells, solution_cells, method="", steps_count=None, explored_count=0, show_time=False):
        """
        Renders a single visual frame of the maze with a stats header using Pillow.
        Used both for static PNG snapshots and individual frames of the GIF animation.
        """
        from PIL import Image, ImageDraw, ImageFont

        cell_size = 50
        cell_border = 2
        header_height = 80

        # Keep a minimum width so the header text never gets clipped on narrow mazes
        maze_width = self.width * cell_size
        img_width = max(maze_width, 460)
        img_height = self.height * cell_size + header_height
        offset_x = (img_width - maze_width) // 2

        img = Image.new("RGB", (img_width, img_height), (20, 20, 20))
        draw = ImageDraw.Draw(img)

        title_font = ImageFont.load_default(size=22)
        info_font = ImageFont.load_default(size=16)

        title_text = method.upper() if method else "MAZE"
        steps_str = str(steps_count) if steps_count is not None else "-"
        time_str = f"{self.solve_time:.3f} ms" if show_time else "..."
        info_text = f"Steps: {steps_str}  |  Explored: {explored_count}  |  Time: {time_str}"

        draw.text((15, 12), title_text, fill=(255, 255, 255), font=title_font)
        draw.text((15, 45), info_text, fill=(220, 235, 113), font=info_font)

        for i, row in enumerate(self.walls):
            for j, col in enumerate(row):
                if col:
                    fill = (40, 40, 40)        # Wall 
                elif (i, j) == self.start:
                    fill = (255, 0, 0)         # Start (A)
                elif (i, j) == self.goal:
                    fill = (0, 171, 28)        # Goal (B)
                elif (i, j) in solution_cells:
                    fill = (220, 235, 113)     # Final path
                elif (i, j) in explored_cells:
                    fill = (212, 97, 85)       # Explored dead-ends / branches
                else:
                    fill = (237, 240, 252)     # Unvisited open space

                draw.rectangle(
                    [
                        (offset_x + j * cell_size + cell_border, header_height + i * cell_size + cell_border),
                        (offset_x + (j + 1) * cell_size - cell_border, header_height + (i + 1) * cell_size - cell_border)
                    ],
                    fill=fill
                )

        return img

    def output_image(self, filename, show_solution=True, show_explored=False, method=""):
        """Saves a static PNG image showing the final state of the solved maze."""
        solution_cells = set(self.solution[1]) if (self.solution is not None and show_solution) else set()
        explored_cells = self.explored if (self.solution is not None and show_explored) else set()
        steps = len(self.solution[0]) if self.solution is not None else 0

        img = self._draw_frame(
            explored_cells=explored_cells,
            solution_cells=solution_cells,
            method=method,
            steps_count=steps,
            explored_count=self.num_explored,
            show_time=True
        )
        img.save(filename)

    def output_gif(self, filename, method="", frame_duration=60):
        """Generates an animated GIF showing the search exploration and final path step by step."""
        frames = []
        durations = []

        # Start with a brief pause on the empty maze
        frames.append(self._draw_frame(set(), set(), method=method))
        durations.append(400)

        # Animate each explored cell in the exact order it was visited
        explored_so_far = set()
        for step, state in enumerate(self.explored_order, start=1):
            explored_so_far.add(state)
            if state == self.start:
                continue
            frames.append(
                self._draw_frame(
                    explored_so_far,
                    set(),
                    method=method,
                    steps_count=None,
                    explored_count=step
                )
            )
            durations.append(frame_duration)

        # Trace the final yellow path once the goal is found
        if self.solution is not None:
            solution_path = self.solution[1]
            solution_so_far = set()
            for step, state in enumerate(solution_path, start=1):
                solution_so_far.add(state)
                is_last = (step == len(solution_path))
                frames.append(
                    self._draw_frame(
                        self.explored,
                        solution_so_far,
                        method=method,
                        steps_count=step,
                        explored_count=self.num_explored,
                        show_time=is_last
                    )
                )
                # Hold the final frame for 2 seconds before looping
                durations.append(2000 if is_last else 50)

        frames[0].save(
            filename,
            save_all=True,
            append_images=frames[1:],
            duration=durations,
            loop=0
        )


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: python maze_runner.py <maze_file.txt>")

    maze = Maze(sys.argv[1])
    print("Maze:")
    maze.print()

    methods = ["dfs", "bfs", "greedy", "astar"]
    benchmark_runs = 100
    results = []

    for method in methods:
        times = []
        for _ in range(benchmark_runs):
            maze.solve(method)
            times.append(maze.solve_time)

        # Use median time to reduce OS scheduling noise across sub-millisecond runs
        maze.solve_time = statistics.median(times)
        steps = len(maze.solution[0])

        print(f"=== {method.upper()} ===")
        print(f"Steps: {steps} | States Explored: {maze.num_explored} | Median Time ({benchmark_runs} runs): {maze.solve_time:.3f} ms")
        maze.print(show_explored=True)

        # Export both static PNG and animated GIF for comparison
        maze.output_image(f"maze_{method}.png", show_explored=True, method=method)
        maze.output_gif(f"maze_{method}.gif", method=method)

        results.append((method.upper(), steps, maze.num_explored, maze.solve_time))

    # Print final summary table
    print(f"=== COMPARISON (Median of {benchmark_runs} runs) ===")
    print(f"{'Algorithm':<10} | {'Steps':<6} | {'Explored':<10} | {'Time (ms)':<10}")
    print("-" * 46)
    for name, steps, explored, elapsed in results:
        print(f"{name:<10} | {steps:<6} | {explored:<10} | {elapsed:.3f} ms")


if __name__ == "__main__":
    main()