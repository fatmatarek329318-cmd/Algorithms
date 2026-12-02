"""Cloud Resource Manager - single-file project.
Run:  python cloud_manager.py
Requires Python 3.8+ (Tkinter included, no extra packages)."""
import sys

import heapq


def fractional_knapsack(items, capacity):
    """items: list of (name, value, weight). Greedy by value/weight.
    Returns (rows, total_value) where rows = (name, ratio, fraction, taken_weight, gained_value)."""
    if capacity < 0:
        raise ValueError("Capacity must be >= 0")
    for n, v, w in items:
        if w <= 0 or v < 0:
            raise ValueError(f"Invalid item: {n}")
    remaining, total, rows = capacity, 0.0, []
    for n, v, w in sorted(items, key=lambda it: it[1] / it[2], reverse=True):
        take = min(w, remaining)
        frac = take / w
        gain = v * frac
        rows.append((n, v / w, frac, take, gain))
        remaining -= take
        total += gain
    return rows, total


def activity_selection(jobs):
    """jobs: list of (name, start, end). Greedy by earliest finish."""
    accepted, last = [], float("-inf")
    for n, s, e in sorted(jobs, key=lambda j: (j[2], j[1])):
        if s >= last:
            accepted.append((n, s, e))
            last = e
    return accepted


def build_graph(links):
    g = {}
    for u, v, w in links:
        g.setdefault(u, []).append((v, w))
        g.setdefault(v, []).append((u, w))
    return g


def dijkstra(graph, src):
    if src not in graph:
        raise ValueError(f"Unknown server: {src}")
    dist = {n: float("inf") for n in graph}
    prev, dist[src] = {}, 0
    pq, done = [(0, src)], set()
    while pq:
        d, u = heapq.heappop(pq)
        if u in done:
            continue
        done.add(u)
        for v, w in graph[u]:
            if w < 0:
                raise ValueError("Negative latency is not allowed")
            if d + w < dist[v]:
                dist[v], prev[v] = d + w, u
                heapq.heappush(pq, (dist[v], v))
    return dist, prev


def get_path(prev, src, dst):
    path = [dst]
    while path[-1] != src:
        if path[-1] not in prev:
            return []
        path.append(prev[path[-1]])
    return path[::-1]


alg = sys.modules[__name__]  # algorithms live in this same file

import math
import tkinter as tk
from tkinter import ttk, messagebox


SERVICES = """WebServer 60 10
Database 100 20
Cache 120 30
Analytics 80 40"""
JOBS = """Backup 0 3
Report 2 5
Email 3 6
Build 5 8
Sync 6 9
Cleanup 8 10"""
LINKS = """S1 S2 7
S1 S3 9
S1 S6 14
S2 S3 10
S2 S4 15
S3 S4 11
S3 S6 2
S4 S5 6
S5 S6 9"""

GREEN, GRAY, BLUE, RED = "#2da44e", "#9aa4b2", "#1f6feb", "#d1242f"


def lines(text, n, what):
    out = []
    for i, ln in enumerate(text.strip().splitlines(), 1):
        if not ln.strip():
            continue
        p = ln.split()
        if len(p) != n:
            raise ValueError(f"Line {i}: expected {what}")
        out.append(p)
    if not out:
        raise ValueError("Input is empty")
    return out


def box(parent, title, sample, w=26, h=8):
    fr = ttk.LabelFrame(parent, text=title)
    fr.pack(side="left", padx=6, pady=4)
    t = tk.Text(fr, width=w, height=h)
    t.insert("1.0", sample)
    t.pack(padx=4, pady=4)
    return t


def fmt(x):
    return f"{x:g}"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Cloud Resource Manager")
        self.geometry("1100x680")
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=6, pady=6)
        self._alloc_tab(nb)
        self._job_tab(nb)
        self._route_tab(nb)

    # ---------- Allocator ----------
    def _alloc_tab(self, nb):
        f = ttk.Frame(nb)
        nb.add(f, text="CPU/Bandwidth Allocator (Fractional Knapsack)")
        top = ttk.Frame(f)
        top.pack(fill="x")
        self.svc = box(top, "Services: name value weight(demand)", SERVICES)
        side = ttk.Frame(top)
        side.pack(side="left", padx=10)
        ttk.Label(side, text="Total capacity (cores / Mbps):").pack(anchor="w")
        self.cap = ttk.Entry(side, width=10)
        self.cap.insert(0, "50")
        self.cap.pack(anchor="w", pady=4)
        ttk.Button(side, text="Allocate", command=self.run_alloc).pack(anchor="w", pady=4)
        self.alloc_out = ttk.Label(side, text="", font=("Arial", 11, "bold"))
        self.alloc_out.pack(anchor="w")
        cols = ("svc", "ratio", "frac", "alloc", "gain")
        self.alloc_tbl = ttk.Treeview(f, columns=cols, show="headings", height=6)
        for c, t in zip(cols, ("Service", "Value/Unit", "Fraction", "Allocated", "Value gained")):
            self.alloc_tbl.heading(c, text=t)
            self.alloc_tbl.column(c, width=120, anchor="center")
        self.alloc_tbl.pack(fill="x", padx=6, pady=4)
        self.alloc_cv = tk.Canvas(f, bg="white")
        self.alloc_cv.pack(fill="both", expand=True, padx=6, pady=4)

    def run_alloc(self):
        try:
            items = [(p[0], float(p[1]), float(p[2])) for p in lines(self.svc.get("1.0", "end"), 3, "'name value weight'")]
            rows, total = alg.fractional_knapsack(items, float(self.cap.get()))
        except ValueError as e:
            messagebox.showerror("Error", str(e))
            return
        self.alloc_out.config(text=f"Total value = {fmt(total)}")
        self.alloc_tbl.delete(*self.alloc_tbl.get_children())
        c = self.alloc_cv
        c.delete("all")
        c.update_idletasks()
        W = max(c.winfo_width(), 600)
        for i, (n, ratio, fr, take, gain) in enumerate(rows):
            self.alloc_tbl.insert("", "end", values=(n, fmt(round(ratio, 3)), f"{fr:.0%}", fmt(take), fmt(round(gain, 2))))
            y = 20 + i * 40
            c.create_text(8, y + 12, text=n, anchor="w", font=("Arial", 10, "bold"))
            c.create_rectangle(120, y, W - 40, y + 24, outline=GRAY)
            c.create_rectangle(120, y, 120 + (W - 160) * fr, y + 24, fill=GREEN if fr == 1 else BLUE if fr > 0 else "white",
                               outline="")
            c.create_text(125, y + 12, anchor="w", text=f"{fr:.0%}", fill="white" if fr > 0.1 else "black")

    # ---------- Job scheduler ----------
    def _job_tab(self, nb):
        f = ttk.Frame(nb)
        nb.add(f, text="Job Scheduler (Activity Selection)")
        top = ttk.Frame(f)
        top.pack(fill="x")
        self.jobs = box(top, "Jobs: name start end", JOBS)
        ttk.Button(top, text="Pick max jobs", command=self.run_jobs).pack(side="left", padx=10)
        self.job_out = ttk.Label(top, text="", font=("Arial", 11, "bold"))
        self.job_out.pack(side="left")
        self.job_cv = tk.Canvas(f, bg="white")
        self.job_cv.pack(fill="both", expand=True, padx=6, pady=4)

    def run_jobs(self):
        try:
            jobs = []
            for p in lines(self.jobs.get("1.0", "end"), 3, "'name start end'"):
                s, e = float(p[1]), float(p[2])
                if e <= s:
                    raise ValueError(f"{p[0]}: end must be after start")
                jobs.append((p[0], s, e))
        except ValueError as e:
            messagebox.showerror("Error", str(e))
            return
        acc = alg.activity_selection(jobs)
        names = {a[0] for a in acc}
        self.job_out.config(text=f"Accepted {len(acc)} of {len(jobs)}: " + ", ".join(a[0] for a in acc))
        c = self.job_cv
        c.delete("all")
        c.update_idletasks()
        W = max(c.winfo_width(), 600)
        t0, t1 = min(j[1] for j in jobs), max(j[2] for j in jobs)
        sx = (W - 150) / (t1 - t0)
        for i, (n, s, e) in enumerate(sorted(jobs, key=lambda j: j[1])):
            y = 20 + i * 32
            ok = n in names
            c.create_text(8, y + 10, text=n, anchor="w", font=("Arial", 9, "bold"))
            c.create_rectangle(100 + (s - t0) * sx, y, 100 + (e - t0) * sx, y + 22,
                               fill=GREEN if ok else "#e5e7eb", outline=GREEN if ok else GRAY)
            c.create_text(105 + (s - t0) * sx, y + 11, anchor="w", text=f"{fmt(s)}-{fmt(e)}", font=("Arial", 8))

    # ---------- Routing ----------
    def _route_tab(self, nb):
        f = ttk.Frame(nb)
        nb.add(f, text="Routing Simulator (Dijkstra)")
        top = ttk.Frame(f)
        top.pack(fill="x")
        self.links = box(top, "Links: server server latency", LINKS, h=9)
        side = ttk.Frame(top)
        side.pack(side="left", padx=10)
        ttk.Label(side, text="Source server:").pack(anchor="w")
        self.rsrc = ttk.Entry(side, width=10)
        self.rsrc.insert(0, "S1")
        self.rsrc.pack(anchor="w", pady=4)
        ttk.Button(side, text="Build routing table", command=self.run_route).pack(anchor="w")
        cols = ("dst", "cost", "path")
        self.rtbl = ttk.Treeview(top, columns=cols, show="headings", height=7)
        for c, t, w in zip(cols, ("To", "Latency", "Path"), (70, 80, 260)):
            self.rtbl.heading(c, text=t)
            self.rtbl.column(c, width=w, anchor="center")
        self.rtbl.pack(side="left", padx=10)
        self.route_cv = tk.Canvas(f, bg="white")
        self.route_cv.pack(fill="both", expand=True, padx=6, pady=4)

    def run_route(self):
        try:
            links = [(p[0], p[1], float(p[2])) for p in lines(self.links.get("1.0", "end"), 3, "'server server latency'")]
            g = alg.build_graph(links)
            src = self.rsrc.get().strip()
            dist, prev = alg.dijkstra(g, src)
        except ValueError as e:
            messagebox.showerror("Error", str(e))
            return
        self.rtbl.delete(*self.rtbl.get_children())
        tree_edges = set()
        for n in sorted(g):
            if n == src:
                continue
            path = alg.get_path(prev, src, n)
            self.rtbl.insert("", "end", values=(n, fmt(dist[n]) if path else "inf", " -> ".join(path) or "unreachable"))
            tree_edges.update(frozenset(p) for p in zip(path, path[1:]))
        c = self.route_cv
        c.delete("all")
        c.update_idletasks()
        W, H = max(c.winfo_width(), 500), max(c.winfo_height(), 300)
        nodes = sorted(g)
        cx, cy, r = W / 2, H / 2, min(W, H) / 2 - 40
        pos = {n: (cx + r * math.cos(2 * math.pi * i / len(nodes) - math.pi / 2),
                   cy + r * math.sin(2 * math.pi * i / len(nodes) - math.pi / 2)) for i, n in enumerate(nodes)}
        for u, v, w in links:
            on = frozenset((u, v)) in tree_edges
            (x1, y1), (x2, y2) = pos[u], pos[v]
            c.create_line(x1, y1, x2, y2, fill=BLUE if on else GRAY, width=3 if on else 1)
            c.create_text((x1 + x2) / 2, (y1 + y2) / 2, text=fmt(w), fill=RED if on else "#555", font=("Arial", 9, "bold"))
        for n, (x, y) in pos.items():
            c.create_oval(x - 17, y - 17, x + 17, y + 17, fill=BLUE if n == src else "white", outline=BLUE, width=2)
            c.create_text(x, y, text=n, fill="white" if n == src else "black", font=("Arial", 9, "bold"))


if __name__ == "__main__":
    App().mainloop()
