"""Smart Campus Assistant - single-file project.
Run:  python smart_campus.py
Requires Python 3.8+ (Tkinter included, no extra packages)."""
import sys

# ======================= ALGORITHMS =======================
import heapq


def build_graph(edges):
    """edges: list of (u, v, w) -> undirected adjacency dict."""
    g = {}
    for u, v, w in edges:
        g.setdefault(u, []).append((v, w))
        g.setdefault(v, []).append((u, w))
    return g


# ---------------- Dijkstra ----------------
def dijkstra(graph, src, dst=None):
    if src not in graph:
        raise ValueError(f"Unknown building: {src}")
    dist = {n: float("inf") for n in graph}
    prev = {}
    dist[src] = 0
    pq = [(0, src)]
    done = set()
    while pq:
        d, u = heapq.heappop(pq)
        if u in done:
            continue
        done.add(u)
        if u == dst:
            break
        for v, w in graph[u]:
            if w < 0:
                raise ValueError("Dijkstra needs non-negative weights")
            if d + w < dist[v]:
                dist[v] = d + w
                prev[v] = u
                heapq.heappush(pq, (dist[v], v))
    return dist, prev


def get_path(prev, src, dst):
    path = [dst]
    while path[-1] != src:
        if path[-1] not in prev:
            return []
        path.append(prev[path[-1]])
    return path[::-1]


# ---------------- Kruskal (Union-Find) ----------------
class UnionFind:
    def __init__(self, items):
        self.parent = {x: x for x in items}
        self.rank = {x: 0 for x in items}

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1
        return True


def kruskal(edges):
    nodes = {n for u, v, _ in edges for n in (u, v)}
    uf = UnionFind(nodes)
    mst, total = [], 0
    for u, v, w in sorted(edges, key=lambda e: e[2]):
        if uf.union(u, v):
            mst.append((u, v, w))
            total += w
    if len(mst) != len(nodes) - 1:
        raise ValueError("The map is not connected")
    return mst, total


# ---------------- Prim ----------------
def prim(graph, start=None):
    if not graph:
        return [], 0
    start = start or next(iter(graph))
    visited = {start}
    pq = [(w, start, v) for v, w in graph[start]]
    heapq.heapify(pq)
    mst, total = [], 0
    while pq and len(visited) < len(graph):
        w, u, v = heapq.heappop(pq)
        if v in visited:
            continue
        visited.add(v)
        mst.append((u, v, w))
        total += w
        for x, wx in graph[v]:
            if x not in visited:
                heapq.heappush(pq, (wx, v, x))
    if len(visited) != len(graph):
        raise ValueError("The map is not connected")
    return mst, total


# ---------------- Activity Selection ----------------
def activity_selection(requests):
    """requests: list of (name, start, end). Greedy by earliest finish time."""
    accepted, last_end = [], float("-inf")
    for name, s, e in sorted(requests, key=lambda r: (r[2], r[1])):
        if s >= last_end:
            accepted.append((name, s, e))
            last_end = e
    return accepted


# ======================= GUI =======================
alg = sys.modules[__name__]  # algorithms live in this same file

import math
import tkinter as tk
from tkinter import ttk, messagebox


SAMPLE_EDGES = """Library Lab 4
Library Hall 2
Lab Hall 1
Lab Admin 5
Hall Admin 8
Hall Cafeteria 10
Admin Cafeteria 2
Admin Gate 6
Cafeteria Gate 3"""

SAMPLE_REQUESTS = """Algorithms 9 10.5
Databases 10 11
Networks 10.5 12
AI 11 12.5
OS 12 13
Math 13 14.5
Physics 13.5 15"""

BLUE, GREEN, GRAY, RED = "#1f6feb", "#2da44e", "#9aa4b2", "#d1242f"


def parse_edges(text):
    edges = []
    for i, line in enumerate(text.strip().splitlines(), 1):
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) != 3:
            raise ValueError(f"Line {i}: expected 'building building distance'")
        edges.append((parts[0], parts[1], float(parts[2])))
    if not edges:
        raise ValueError("Please enter at least one road/cable")
    return edges


def fmt(x):
    return str(int(x)) if float(x).is_integer() else f"{x:g}"


def draw_graph(canvas, edges, hl_edges=(), hl_nodes=(), color=GREEN):
    canvas.delete("all")
    canvas.update_idletasks()
    W = max(canvas.winfo_width(), 500)
    H = max(canvas.winfo_height(), 350)
    nodes = sorted({n for u, v, _ in edges for n in (u, v)})
    cx, cy, r = W / 2, H / 2, min(W, H) / 2 - 45
    pos = {n: (cx + r * math.cos(2 * math.pi * i / len(nodes) - math.pi / 2),
               cy + r * math.sin(2 * math.pi * i / len(nodes) - math.pi / 2))
           for i, n in enumerate(nodes)}
    hl = {frozenset((u, v)) for u, v, *_ in hl_edges}
    for u, v, w in edges:
        on = frozenset((u, v)) in hl
        (x1, y1), (x2, y2) = pos[u], pos[v]
        canvas.create_line(x1, y1, x2, y2, fill=color if on else GRAY, width=4 if on else 1)
        canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2, text=fmt(w), fill=RED if on else "#555",
                           font=("Arial", 9, "bold"), )
    for n, (x, y) in pos.items():
        on = n in hl_nodes
        canvas.create_oval(x - 18, y - 18, x + 18, y + 18, fill=color if on else "white", outline=BLUE, width=2)
        canvas.create_text(x, y - 28, text=n, font=("Arial", 9, "bold"))


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Smart Campus Assistant")
        self.geometry("1150x650")

        left = ttk.LabelFrame(self, text="Campus map: building building distance")
        left.pack(side="left", fill="y", padx=6, pady=6)
        self.edges_txt = tk.Text(left, width=28, height=22)
        self.edges_txt.insert("1.0", SAMPLE_EDGES)
        self.edges_txt.pack(padx=5, pady=5)

        nb = ttk.Notebook(self)
        nb.pack(side="right", fill="both", expand=True, padx=6, pady=6)
        self._nav_tab(nb)
        self._cable_tab(nb)
        self._hall_tab(nb)

    # ---------- Navigator ----------
    def _nav_tab(self, nb):
        f = ttk.Frame(nb)
        nb.add(f, text="Navigator (Dijkstra)")
        bar = ttk.Frame(f)
        bar.pack(fill="x", pady=5)
        ttk.Label(bar, text="From:").pack(side="left", padx=4)
        self.src = ttk.Entry(bar, width=12)
        self.src.insert(0, "Library")
        self.src.pack(side="left")
        ttk.Label(bar, text="To:").pack(side="left", padx=4)
        self.dst = ttk.Entry(bar, width=12)
        self.dst.insert(0, "Gate")
        self.dst.pack(side="left")
        ttk.Button(bar, text="Find shortest path", command=self.run_nav).pack(side="left", padx=8)
        self.nav_out = ttk.Label(f, text="", font=("Arial", 11, "bold"))
        self.nav_out.pack(anchor="w", padx=6)
        self.nav_canvas = tk.Canvas(f, bg="white")
        self.nav_canvas.pack(fill="both", expand=True, padx=4, pady=4)

    def run_nav(self):
        try:
            edges = parse_edges(self.edges_txt.get("1.0", "end"))
            g = alg.build_graph(edges)
            s, d = self.src.get().strip(), self.dst.get().strip()
            if d not in g:
                raise ValueError(f"Unknown building: {d}")
            dist, prev = alg.dijkstra(g, s, d)
            path = alg.get_path(prev, s, d)
            if not path:
                raise ValueError("No path between these buildings")
            self.nav_out.config(text=f"Path: {' -> '.join(path)}   |   Distance: {fmt(dist[d])}")
            pe = [(path[i], path[i + 1]) for i in range(len(path) - 1)]
            draw_graph(self.nav_canvas, edges, pe, path, BLUE)
        except ValueError as e:
            messagebox.showerror("Error", str(e))

    # ---------- Cabling ----------
    def _cable_tab(self, nb):
        f = ttk.Frame(nb)
        nb.add(f, text="Cabling Planner (Kruskal/Prim)")
        bar = ttk.Frame(f)
        bar.pack(fill="x", pady=5)
        self.algo = tk.StringVar(value="Kruskal")
        ttk.Radiobutton(bar, text="Kruskal", variable=self.algo, value="Kruskal").pack(side="left", padx=6)
        ttk.Radiobutton(bar, text="Prim", variable=self.algo, value="Prim").pack(side="left", padx=6)
        ttk.Button(bar, text="Build cheapest network", command=self.run_mst).pack(side="left", padx=8)
        self.mst_out = ttk.Label(f, text="", font=("Arial", 11, "bold"))
        self.mst_out.pack(anchor="w", padx=6)
        self.mst_list = tk.Text(f, height=6)
        self.mst_list.pack(fill="x", padx=6)
        self.mst_canvas = tk.Canvas(f, bg="white")
        self.mst_canvas.pack(fill="both", expand=True, padx=4, pady=4)

    def run_mst(self):
        try:
            edges = parse_edges(self.edges_txt.get("1.0", "end"))
            if self.algo.get() == "Kruskal":
                mst, total = alg.kruskal(edges)
            else:
                mst, total = alg.prim(alg.build_graph(edges))
            self.mst_out.config(text=f"{self.algo.get()}: {len(mst)} cables, total cost = {fmt(total)}")
            self.mst_list.delete("1.0", "end")
            for i, (u, v, w) in enumerate(mst, 1):
                self.mst_list.insert("end", f"{i}. {u} - {v}  (cost {fmt(w)})\n")
            draw_graph(self.mst_canvas, edges, mst, {n for u, v, _ in mst for n in (u, v)}, GREEN)
        except ValueError as e:
            messagebox.showerror("Error", str(e))

    # ---------- Hall booking ----------
    def _hall_tab(self, nb):
        f = ttk.Frame(nb)
        nb.add(f, text="Hall Booking (Activity Selection)")
        top = ttk.Frame(f)
        top.pack(fill="x", pady=5)
        box = ttk.LabelFrame(top, text="Requests: name start end (hours)")
        box.pack(side="left", padx=6)
        self.req_txt = tk.Text(box, width=28, height=9)
        self.req_txt.insert("1.0", SAMPLE_REQUESTS)
        self.req_txt.pack(padx=4, pady=4)
        ttk.Button(top, text="Select max lectures", command=self.run_hall).pack(side="left", padx=10)
        self.hall_out = ttk.Label(top, text="", font=("Arial", 11, "bold"))
        self.hall_out.pack(side="left")
        self.hall_canvas = tk.Canvas(f, bg="white")
        self.hall_canvas.pack(fill="both", expand=True, padx=4, pady=4)

    def run_hall(self):
        try:
            reqs = []
            for i, line in enumerate(self.req_txt.get("1.0", "end").strip().splitlines(), 1):
                if not line.strip():
                    continue
                p = line.split()
                if len(p) != 3:
                    raise ValueError(f"Line {i}: expected 'name start end'")
                s, e = float(p[1]), float(p[2])
                if e <= s:
                    raise ValueError(f"Line {i}: end must be after start")
                reqs.append((p[0], s, e))
            if not reqs:
                raise ValueError("Please enter at least one request")
        except ValueError as e:
            messagebox.showerror("Error", str(e))
            return
        acc = alg.activity_selection(reqs)
        names = {a[0] for a in acc}
        self.hall_out.config(text=f"Accepted {len(acc)} of {len(reqs)}: " + ", ".join(a[0] for a in acc))
        c = self.hall_canvas
        c.delete("all")
        c.update_idletasks()
        W = max(c.winfo_width(), 600)
        t0 = min(r[1] for r in reqs)
        t1 = max(r[2] for r in reqs)
        sx = (W - 140) / (t1 - t0)
        for i, (n, s, e) in enumerate(sorted(reqs, key=lambda r: r[1])):
            y = 25 + i * 32
            ok = n in names
            c.create_text(8, y + 10, text=n, anchor="w", font=("Arial", 9, "bold"))
            c.create_rectangle(110 + (s - t0) * sx, y, 110 + (e - t0) * sx, y + 22,
                               fill=GREEN if ok else "#e5e7eb", outline=GREEN if ok else GRAY)
            c.create_text(115 + (s - t0) * sx, y + 11, anchor="w", text=f"{fmt(s)}-{fmt(e)}", font=("Arial", 8))


if __name__ == "__main__":
    App().mainloop()
