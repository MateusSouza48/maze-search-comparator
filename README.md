# Maze Search Comparator

A Python tool for visually comparing and benchmarking classical graph-search algorithms on text-based mazes. Inspired by the **Search** module (Week 0) of Harvard's **CS50's Introduction to Artificial Intelligence with Python (CS50AI)**, it runs four strategies on the same grid — **Depth-First Search (DFS)**, **Breadth-First Search (BFS)**, **Greedy Best-First Search (GBFS)**, and **A\* Search** — reporting terminal metrics and exporting `.png` snapshots plus step-by-step **animated `.gif` visualizations**.

---

## Project Objectives

- Implement and compare four classical uninformed and informed graph-search algorithms on identical maze topologies.
- Visualize both the step-by-step exploration process and the final reconstructed solution paths.
- Evaluate the practical trade-offs between search efficiency (states explored, runtime) and solution optimality.
- Experiment with custom maze configurations and heuristic-guided search behavior.

---

## Visual Comparison

> **Color Legend:** 🟥 Start (`A`) • 🟩 Goal (`B`) • 🟨 Final Solution Path • 🔴 Explored States • ⬜ Unvisited Space

| Depth-First Search (DFS) | Breadth-First Search (BFS) |
| :---: | :---: |
| ![DFS](assets/maze_dfs.gif) | ![BFS](assets/maze_bfs.gif) |

| Greedy Best-First Search (GBFS) | A\* Search |
| :---: | :---: |
| ![Greedy](assets/maze_greedy.gif) | ![A*](assets/maze_astar.gif) |

---

## Benchmark Results (`mazes/maze1.txt`)

| Algorithm | Solution Steps | States Explored | Median Time (100 runs) | Optimal? |
| :--- | :---: | :---: | :---: | :---: |
| **DFS** | 36 | 55 | 0.163 ms | No |
| **BFS** | 22 | 115 | 0.369 ms | Yes |
| **Greedy (GBFS)** | 36 | 44 | 0.166 ms | No |
| **A\*** | 22 | 42 | 0.157 ms | Yes |

**Takeaway from this map:** Both BFS and A\* found the optimal 22-step path, but A\* reached it while exploring nearly **3× fewer states** than BFS (42 vs. 115) and achieving the lowest median runtime (0.157 ms). Greedy (GBFS) and DFS both explored fewer cells than BFS, yet fell into suboptimal 36-step routes.

---

## Benchmark Methodology

To keep the comparison transparent and reproducible, all metrics are computed directly inside `Maze.solve()` and `main()` under the following definitions:

- **Execution Time:** Measured with `time.perf_counter()` in milliseconds. Timing covers **only** the search loop and path reconstruction — file I/O, terminal printing, and PNG/GIF rendering are excluded. Because sub-millisecond runs are sensitive to OS scheduling noise, each algorithm is executed **100 times** and the **median** runtime is reported.
- **States Explored (`num_explored`):** Incremented every time a node is removed from the frontier, meaning the count **includes** both the start state (`A`) and the goal state (`B`).
- **Solution Steps:** Measured as the number of movement actions from `A` to `B` (`len(actions)`), **excluding** the starting cell itself.
- **Determinism:** Neighbor expansion follows a fixed order (`up`, `down`, `left`, `right`), so solution steps and explored-state counts are deterministic across runs.

---

## How It Works

### 1. Modeling the Maze as a Search Problem
Each maze is parsed into a 2D grid of valid `(row, col)` **states**, starting at `A` (**initial state**) and ending at `B` (**goal test**). From any open cell, the agent can move `up`, `down`, `left`, or `right`, with a uniform **step cost** of `1`.

Each discovered position is stored in a `Node` holding:
- `state` — current `(row, col)` coordinates
- `parent` — previous node, used to backtrack and rebuild the solution path once `B` is reached
- `action` — move taken from the parent to reach this state
- `cost` — path cost $g(n)$, i.e., total steps taken from `A`

### 2. One Loop, Four Algorithms
All four algorithms share the same graph-search loop using a **frontier** (discovered nodes waiting to be expanded) and an **explored set** (visited states, preventing cycles):

1. Initialize the frontier with the start node and an empty explored set.
2. Pop a node from the frontier. If it matches the goal, backtrack through `parent` references and return the path.
3. Otherwise, add the state to the explored set and evaluate its valid neighbors.

The behavior of each strategy is defined by how the frontier prioritizes nodes:

- **DFS (Uninformed — Stack / LIFO):** Always expands the most recently added node, following one branch to a dead end before backtracking. Not guaranteed to be optimal.
- **BFS (Uninformed — Queue / FIFO):** Always expands the oldest node, exploring outward layer by layer. Guaranteed to find the shortest path when step costs are uniform, at the cost of broader exploration.
- **Greedy Best-First Search (Informed — Lowest $h(n)$):** Prioritizes the node closest to the goal according to the **Manhattan distance** heuristic:

$$h(n) = \vert{}x_{\text{current}} - x_{\text{goal}}\vert{} + \vert{}y_{\text{current}} - y_{\text{goal}}\vert{}$$

  It typically explores fewer states than BFS, but because it ignores the cost already incurred, it can get trapped in suboptimal detours.
- **A\* Search (Informed — Lowest $f(n) = g(n) + h(n)$):** Combines the path cost so far $g(n)$ with the estimated remaining distance $h(n)$. On this uniform-cost 4-directional grid, Manhattan distance is both **admissible** (never overestimates the true distance) and **consistent** ($h(n) \le h(n') + 1$). Combined with updating frontier entries whenever a lower-cost path $g(n)$ is found to an already-queued state, this guarantees an optimal solution.

---

## Algorithm Comparison

| Algorithm | Category | Frontier Priority | Optimal? | Trade-off |
| :--- | :--- | :--- | :---: | :--- |
| **DFS** | Uninformed | Stack (LIFO) | No | Goes deep first; fast by luck, rarely optimal |
| **BFS** | Uninformed | Queue (FIFO) | Yes | Always shortest path, but explores broadly |
| **GBFS** | Informed | Lowest $h(n)$ | No | Focused and fast, but vulnerable to local traps |
| **A\*** | Informed | Lowest $g(n) + h(n)$ | Yes | Optimal and guided, balancing past cost and heuristic |

---

## Project Structure

```text
maze-search-comparator/
├── assets/               # Animated GIFs displayed in this README
│   ├── maze_dfs.gif
│   ├── maze_bfs.gif
│   ├── maze_greedy.gif
│   └── maze_astar.gif
├── mazes/                # Sample and custom .txt maze files
│   ├── maze1.txt
│   └── maze2.txt
├── .gitignore
├── maze_runner.py        # Search algorithms, CLI benchmark, and visualizer
├── requirements.txt      # Dependencies (Pillow)
└── README.md
```

---

## Requirements & Assumptions

- **Runtime:** Python 3.x
- **Dependency:** `Pillow` (used only for `.png` and `.gif` export)
- **Maze Format:** Rectangular, plain-text grids with exactly one start (`A`) and one goal (`B`)
- **Movement Model:** Four-directional movement (`up`, `down`, `left`, `right`) with uniform step cost (`1`)

---

## Installation & Running Locally

1. **Clone the repository:**
   ```bash
   git clone https://github.com/MateusSouza48/maze-search-comparator.git
   cd maze-search-comparator
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv .venv

   # Windows (PowerShell):
   .venv\Scripts\Activate.ps1

   # Linux / macOS:
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the comparator on any `.txt` maze:**
   ```bash
   python maze_runner.py mazes/maze1.txt
   ```

The script prints each solved maze and the median benchmark table in the terminal, and saves `maze_<method>.png` and `maze_<method>.gif` for all four algorithms.

---

## Creating Custom Mazes

Any `.txt` file works as long as it uses:
- `#` — Wall
- ` ` (space) — Open path
- `A` — Start position (exactly one)
- `B` — Goal position (exactly one)

---

## Credits & Acknowledgments

- **Course Foundation:** Base search architecture (`Node`, `StackFrontier`, `QueueFrontier`, `Maze`) adapted from **Week 0 – Search** of Harvard's [CS50's Introduction to Artificial Intelligence with Python](https://cs50.harvard.edu/ai/).
- **Extensions Implemented:** Added path cost tracking $g(n)$, Manhattan distance heuristic $h(n)$, `GreedyFrontier`, `AStarFrontier` (with frontier cost updates), multi-run median benchmarking, explored-cell terminal rendering, and custom maze support.
- **GIF Rendering:** The Pillow frame-drawing and GIF export helpers (`_draw_frame` and `output_gif`) were built with AI assistance so the primary focus remained on implementing, verifying, and analyzing the search algorithms.