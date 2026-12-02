"""Smart Compressor & Merger - single-file project.
Run:  python compressor_merger.py
Requires Python 3.8+ (Tkinter included, no extra packages)."""
import sys

# ======================= ALGORITHMS =======================
import heapq
import itertools
import json
import struct
from collections import Counter


class Node:
    def __init__(self, ch, freq, left=None, right=None):
        self.ch, self.freq, self.left, self.right = ch, freq, left, right

    @property
    def is_leaf(self):
        return self.left is None and self.right is None


def build_tree(text):
    """Returns (root, freq, steps). steps = list of forests (one snapshot per merge)."""
    freq = Counter(text)
    if not freq:
        raise ValueError("Text is empty")
    tie = itertools.count()
    heap = [(f, next(tie), Node(ch, f)) for ch, f in sorted(freq.items())]
    heapq.heapify(heap)
    steps = [[n for _, _, n in sorted(heap)]]
    while len(heap) > 1:
        f1, _, a = heapq.heappop(heap)
        f2, _, b = heapq.heappop(heap)
        parent = Node(None, f1 + f2, a, b)
        heapq.heappush(heap, (parent.freq, next(tie), parent))
        steps.append([n for _, _, n in sorted(heap)])
    return heap[0][2], freq, steps


def make_codes(root):
    if root.is_leaf:  # text with one distinct symbol
        return {root.ch: "0"}
    codes = {}

    def walk(n, prefix):
        if n.is_leaf:
            codes[n.ch] = prefix
            return
        walk(n.left, prefix + "0")
        walk(n.right, prefix + "1")

    walk(root, "")
    return codes


def encode(text, codes):
    return "".join(codes[c] for c in text)


def decode(bits, codes):
    inv = {v: k for k, v in codes.items()}
    out, cur = [], ""
    for b in bits:
        cur += b
        if cur in inv:
            out.append(inv[cur])
            cur = ""
    return "".join(out)


def compress(text):
    root, freq, steps = build_tree(text)
    codes = make_codes(root)
    bits = encode(text, codes)
    original = len(text.encode("utf-8")) * 8
    compressed = len(bits)
    return {
        "root": root, "freq": freq, "steps": steps, "codes": codes, "bits": bits,
        "original_bits": original, "compressed_bits": compressed,
        "ratio": compressed / original,
        "saved_pct": (1 - compressed / original) * 100,
    }


# ---- tiny file format (.huff): [4B header len][JSON codes][1B padding][data] ----
def save_compressed(path, text):
    r = compress(text)
    bits = r["bits"]
    pad = (8 - len(bits) % 8) % 8
    bits += "0" * pad
    data = bytes(int(bits[i:i + 8], 2) for i in range(0, len(bits), 8))
    header = json.dumps(r["codes"], ensure_ascii=False).encode("utf-8")
    with open(path, "wb") as f:
        f.write(struct.pack(">I", len(header)) + header + bytes([pad]) + data)
    return r


def load_compressed(path):
    with open(path, "rb") as f:
        blob = f.read()
    n = struct.unpack(">I", blob[:4])[0]
    codes = json.loads(blob[4:4 + n].decode("utf-8"))
    pad = blob[4 + n]
    bits = "".join(f"{b:08b}" for b in blob[5 + n:])
    if pad:
        bits = bits[:-pad]
    return decode(bits, codes)


# ---------------- Optimal Merge Patterns ----------------
def optimal_merge(sizes):
    """Always merge the two smallest. Returns (steps, total_cost)."""
    if len(sizes) < 2:
        raise ValueError("Need at least two files")
    if any(s <= 0 for s in sizes):
        raise ValueError("Sizes must be positive")
    heap = list(sizes)
    heapq.heapify(heap)
    steps, total = [], 0
    while len(heap) > 1:
        a = heapq.heappop(heap)
        b = heapq.heappop(heap)
        c = a + b
        total += c
        steps.append((a, b, c))
        heapq.heappush(heap, c)
    return steps, total


# ======================= GUI =======================
hf = sys.modules[__name__]  # algorithms live in this same file

import tkinter as tk
from tkinter import ttk, messagebox, filedialog


SAMPLE_TEXT = "ابرا كادابرا abracadabra"


def show(ch):
    return {" ": "␣", "\n": "\\n", "\t": "\\t"}.get(ch, ch)


def layout(node, depth, xc, pos):
    if node.is_leaf:
        x = xc[0]
        xc[0] += 1
    else:
        layout(node.left, depth + 1, xc, pos)
        layout(node.right, depth + 1, xc, pos)
        x = (pos[node.left][0] + pos[node.right][0]) / 2
    pos[node] = (x, depth)


def draw_forest(canvas, forest):
    canvas.delete("all")
    canvas.update_idletasks()
    pos, xc = {}, [0]
    for t in forest:
        layout(t, 0, xc, pos)
        xc[0] += 0.7
    maxx = max(x for x, _ in pos.values()) or 1
    maxd = max(d for _, d in pos.values())
    W = max(canvas.winfo_width(), 600)
    H = max(canvas.winfo_height(), 350)
    ux = min(70, (W - 60) / (maxx + 1))
    uy = min(80, (H - 70) / (maxd + 1))
    P = {n: (35 + x * ux + ux / 2, 40 + d * uy) for n, (x, d) in pos.items()}

    def edges(n):
        if not n.is_leaf:
            for child, bit in ((n.left, "0"), (n.right, "1")):
                (x1, y1), (x2, y2) = P[n], P[child]
                canvas.create_line(x1, y1, x2, y2, fill="#9aa4b2")
                canvas.create_text((x1 + x2) / 2 - 7, (y1 + y2) / 2, text=bit, fill="#d1242f",
                                   font=("Arial", 9, "bold"))
                edges(child)

    for t in forest:
        edges(t)
    for n, (x, y) in P.items():
        fill = "#d7f3e3" if n.is_leaf else "#dbeafe"
        canvas.create_oval(x - 17, y - 17, x + 17, y + 17, fill=fill, outline="#1f6feb")
        canvas.create_text(x, y, text=str(n.freq), font=("Arial", 9, "bold"))
        if n.is_leaf:
            canvas.create_text(x, y + 28, text=show(n.ch), font=("Arial", 11, "bold"))


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Smart Compressor & Merger")
        self.geometry("1100x680")
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=6, pady=6)
        self._zip_tab(nb)
        self._tree_tab(nb)
        self._merge_tab(nb)

    # ---------- Mini ZIP ----------
    def _zip_tab(self, nb):
        f = ttk.Frame(nb)
        nb.add(f, text="Mini ZIP (Huffman)")
        top = ttk.Frame(f)
        top.pack(fill="x", padx=6, pady=6)
        self.zip_txt = tk.Text(top, height=5, width=70)
        self.zip_txt.insert("1.0", SAMPLE_TEXT)
        self.zip_txt.pack(side="left")
        btns = ttk.Frame(top)
        btns.pack(side="left", padx=10)
        ttk.Button(btns, text="Open text file", command=self.open_file).pack(fill="x", pady=2)
        ttk.Button(btns, text="Compress", command=self.run_zip).pack(fill="x", pady=2)
        ttk.Button(btns, text="Save .huff", command=self.save_huff).pack(fill="x", pady=2)
        ttk.Button(btns, text="Open .huff", command=self.open_huff).pack(fill="x", pady=2)
        self.zip_out = ttk.Label(f, text="", font=("Arial", 11, "bold"))
        self.zip_out.pack(anchor="w", padx=8)
        cols = ("sym", "freq", "code", "len")
        self.table = ttk.Treeview(f, columns=cols, show="headings", height=9)
        for c, t, w in zip(cols, ("Symbol", "Frequency", "Code", "Length"), (80, 90, 220, 70)):
            self.table.heading(c, text=t)
            self.table.column(c, width=w, anchor="center")
        self.table.pack(fill="x", padx=8, pady=4)
        ttk.Label(f, text="Bit string:").pack(anchor="w", padx=8)
        self.bits_txt = tk.Text(f, height=6, wrap="char")
        self.bits_txt.pack(fill="both", expand=True, padx=8, pady=4)

    def open_file(self):
        p = filedialog.askopenfilename(filetypes=[("Text", "*.txt"), ("All", "*.*")])
        if p:
            with open(p, encoding="utf-8", errors="replace") as fh:
                self.zip_txt.delete("1.0", "end")
                self.zip_txt.insert("1.0", fh.read())

    def run_zip(self):
        text = self.zip_txt.get("1.0", "end-1c")
        try:
            r = hf.compress(text)
        except ValueError as e:
            messagebox.showerror("Error", str(e))
            return
        assert hf.decode(r["bits"], r["codes"]) == text  # lossless check
        self.zip_out.config(text=f"Original: {r['original_bits']} bits | Compressed: {r['compressed_bits']} bits "
                                 f"| Ratio: {r['ratio']:.2f} | Saved: {r['saved_pct']:.1f}%")
        self.table.delete(*self.table.get_children())
        for ch, code in sorted(r["codes"].items(), key=lambda kv: (len(kv[1]), kv[1])):
            self.table.insert("", "end", values=(show(ch), r["freq"][ch], code, len(code)))
        self.bits_txt.delete("1.0", "end")
        self.bits_txt.insert("1.0", r["bits"])

    def save_huff(self):
        text = self.zip_txt.get("1.0", "end-1c")
        p = filedialog.asksaveasfilename(defaultextension=".huff")
        if p:
            try:
                r = hf.save_compressed(p, text)
                messagebox.showinfo("Saved", f"Saved. Saved space: {r['saved_pct']:.1f}% (of the text bits)")
            except ValueError as e:
                messagebox.showerror("Error", str(e))

    def open_huff(self):
        p = filedialog.askopenfilename(filetypes=[("Huffman", "*.huff")])
        if p:
            self.zip_txt.delete("1.0", "end")
            self.zip_txt.insert("1.0", hf.load_compressed(p))

    # ---------- Tree visualizer ----------
    def _tree_tab(self, nb):
        f = ttk.Frame(nb)
        nb.add(f, text="Tree Visualizer")
        bar = ttk.Frame(f)
        bar.pack(fill="x", pady=6)
        ttk.Label(bar, text="Text:").pack(side="left", padx=4)
        self.tree_in = ttk.Entry(bar, width=36)
        self.tree_in.insert(0, "abracadabra")
        self.tree_in.pack(side="left")
        ttk.Button(bar, text="Start", command=self.tree_start).pack(side="left", padx=6)
        ttk.Button(bar, text="< Back", command=lambda: self.tree_move(-1)).pack(side="left")
        ttk.Button(bar, text="Next >", command=lambda: self.tree_move(1)).pack(side="left", padx=4)
        self.tree_lbl = ttk.Label(bar, text="")
        self.tree_lbl.pack(side="left", padx=8)
        self.tree_canvas = tk.Canvas(f, bg="white")
        self.tree_canvas.pack(fill="both", expand=True, padx=4, pady=4)
        self.steps, self.idx = [], 0

    def tree_start(self):
        try:
            _, _, self.steps = hf.build_tree(self.tree_in.get())
        except ValueError as e:
            messagebox.showerror("Error", str(e))
            return
        self.idx = 0
        self.tree_draw()

    def tree_move(self, d):
        if self.steps:
            self.idx = max(0, min(len(self.steps) - 1, self.idx + d))
            self.tree_draw()

    def tree_draw(self):
        self.tree_lbl.config(text=f"Step {self.idx} of {len(self.steps) - 1}  "
                                  f"({'final tree' if self.idx == len(self.steps) - 1 else 'merging two smallest'})")
        draw_forest(self.tree_canvas, self.steps[self.idx])

    # ---------- Merger ----------
    def _merge_tab(self, nb):
        f = ttk.Frame(nb)
        nb.add(f, text="Chunk Merger (Optimal Merge)")
        bar = ttk.Frame(f)
        bar.pack(fill="x", pady=8)
        ttk.Label(bar, text="File sizes (space separated):").pack(side="left", padx=6)
        self.sizes = ttk.Entry(bar, width=36)
        self.sizes.insert(0, "4 6 9 2 3")
        self.sizes.pack(side="left")
        ttk.Button(bar, text="Plan merge", command=self.run_merge).pack(side="left", padx=8)
        self.merge_out = ttk.Label(f, text="", font=("Arial", 12, "bold"))
        self.merge_out.pack(anchor="w", padx=8)
        self.merge_txt = tk.Text(f, height=18)
        self.merge_txt.pack(fill="both", expand=True, padx=8, pady=6)

    def run_merge(self):
        try:
            sizes = [float(x) if "." in x else int(x) for x in self.sizes.get().split()]
            steps, total = hf.optimal_merge(sizes)
        except ValueError as e:
            messagebox.showerror("Error", f"Invalid input: {e}")
            return
        self.merge_out.config(text=f"Total merge cost = {total:g}")
        self.merge_txt.delete("1.0", "end")
        for i, (a, b, c) in enumerate(steps, 1):
            self.merge_txt.insert("end", f"Step {i}: merge {a:g} + {b:g} -> {c:g}   (cost {c:g})\n")


if __name__ == "__main__":
    App().mainloop()
