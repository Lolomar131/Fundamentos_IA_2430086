"""Representación nativa con Tkinter: árboles seleccionables y gráfica numérica."""
import math
import tkinter as tk
from tkinter import ttk
from expression import walk, compile_tree

INK = '#1e2544'
GREEN = '#4f46e5'
LIME = '#ddd6fe'
PAPER = '#f2f4fc'
LINE = '#ccd4eb'
AMBER = '#f9ca83'
BLUE = '#b5dbf5'


def format_number(value):
    if value is None or not math.isfinite(value):
        return 'No definido'
    return f'{value:.7g}'


class TreeCanvas(ttk.Frame):
    def __init__(self, master, on_select=None, height=330):
        super().__init__(master)
        self.on_select = on_select
        self.canvas = tk.Canvas(self, bg='white', height=height, highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky='nsew')
        xscroll = ttk.Scrollbar(self, orient='horizontal', command=self.canvas.xview)
        yscroll = ttk.Scrollbar(self, orient='vertical', command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=xscroll.set, yscrollcommand=yscroll.set)
        xscroll.grid(row=1, column=0, sticky='ew')
        yscroll.grid(row=0, column=1, sticky='ns')
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.tree = None
        self.zoom = 1.0
        self.active = None
        self.selected = None
        self.visited = set()
        self.changed = set()
        self.change_color = AMBER
        self.canvas.bind('<Configure>', lambda event: self.draw())
        self.canvas.bind('<ButtonPress-2>', lambda event: self.canvas.scan_mark(event.x, event.y))
        self.canvas.bind('<B2-Motion>', lambda event: self.canvas.scan_dragto(event.x, event.y, gain=1))

    def set_tree(self, tree, changed=(), color=AMBER, fit=True):
        self.tree = tree
        self.changed = set(changed)
        self.change_color = color
        self.active = None
        self.visited.clear()
        self.selected = None
        if tree is None:
            self.draw()
        elif fit:
            self.fit()
        else:
            self.draw()

    def fit(self):
        if not self.tree:
            return
        leaves = sum(not node.children for _, node in walk(self.tree))
        width = max(300, leaves * 86 + 50)
        height = max(240, self.tree.height * 80 + 100)
        self.zoom = min(1.25, max(.45, min(max(300, self.canvas.winfo_width()) / width,
                                           max(240, self.canvas.winfo_height()) / height)))
        self.draw()

    def zoom_by(self, factor):
        self.zoom = min(2.5, max(.4, self.zoom * factor))
        self.draw()

    def draw(self):
        canvas = self.canvas
        canvas.delete('all')
        if not self.tree:
            canvas.create_text(20, 30, text='Genera una expresión para comenzar.', anchor='w', fill=INK)
            return
        points, leaves = {}, [0]
        def layout(node, path=(), depth=0):
            for i, child in enumerate(node.children):
                layout(child, path + (i,), depth + 1)
            if node.children:
                x = sum(points[path + (i,)][0] for i in range(len(node.children))) / len(node.children)
            else:
                x = 50 + leaves[0] * 86
                leaves[0] += 1
            points[path] = (x, 50 + depth * 80)
        layout(self.tree)
        content_width = max(300, leaves[0] * 86 + 50) * self.zoom
        content_height = max(240, self.tree.height * 80 + 100) * self.zoom
        offset = max(0, (canvas.winfo_width() - content_width) / 2)
        points = {path: (x * self.zoom + offset, y * self.zoom) for path, (x, y) in points.items()}
        radius = max(15, 25 * self.zoom)
        for path, node in walk(self.tree):
            x, y = points[path]
            for i in range(len(node.children)):
                cx, cy = points[path + (i,)]
                canvas.create_line(x, y + radius, x, (y + cy) / 2, cx, (y + cy) / 2,
                                   cx, cy - radius, fill='#a5bba8', width=2, smooth=True)
        for path, node in walk(self.tree):
            x, y = points[path]
            fill = '#e6efda' if node.children else '#fafbf7'
            if path in self.visited:
                fill = LIME
            if path in self.changed:
                fill = self.change_color
            if path == self.active:
                fill = GREEN
            tag = 'node_' + ('root' if not path else '_'.join(map(str, path)))
            canvas.create_oval(x-radius, y-radius, x+radius, y+radius, fill=fill,
                               outline=GREEN if path == self.selected else '#a5bba8',
                               width=3 if path == self.selected else 1.5, tags=(tag,))
            text = node.label if len(node.label) <= 10 else node.label[:8] + '…'
            canvas.create_text(x, y, text=text, fill='white' if path == self.active else INK,
                               font=('DejaVu Sans Mono', max(8, int(11 * self.zoom))), tags=(tag,))
            canvas.tag_bind(tag, '<Button-1>', lambda event, p=path: self.select(p))
        canvas.configure(scrollregion=(0, 0, max(content_width, canvas.winfo_width()), max(content_height, canvas.winfo_height())))

    def select(self, path):
        self.selected = path
        self.draw()
        if self.on_select:
            self.on_select(path)


class PlotCanvas(ttk.Frame):
    def __init__(self, master):
        super().__init__(master)
        self.canvas = tk.Canvas(self, bg='white', highlightthickness=0, height=330)
        self.readout = tk.StringVar(value='Violeta: árbol ŷ · naranja: objetivo y. Mueve el cursor para explorar.')
        ttk.Label(self, textvariable=self.readout, wraplength=620).pack(side='bottom', fill='x', padx=10, pady=4)
        self.canvas.pack(fill='both', expand=True)
        self.result = None
        self.trial_values = None
        self.trial_function = None
        self.canvas.bind('<Configure>', lambda event: self.draw())
        self.canvas.bind('<Motion>', self.hover)

    def set_data(self, result, candidate, reference):
        self.result = result
        self.trial_values = None
        self.trial_function = None
        self.predict = compile_tree(candidate)
        self.reference = compile_tree(reference)
        self.draw()

    def set_trial(self, tree):
        self.trial_function = compile_tree(tree) if tree is not None else None
        self.trial_values = [self.trial_function(row.x) for row in self.result.rows] if self.result and tree is not None else None
        self.draw()

    def clear(self):
        self.result = None
        self.canvas.delete('all')

    def draw(self):
        c = self.canvas
        c.delete('all')
        if not self.result:
            return
        rows = self.result.rows
        w, h = max(200, c.winfo_width()), max(160, c.winfo_height())
        left, right, top, bottom = 64, w - 18, 18, h - 34
        lo, hi = rows[0].x, rows[-1].x
        finite = sorted(v for row in rows for v in (row.y, row.estimated) if math.isfinite(v))
        ymin = finite[int(len(finite) * .02)] if finite else -1
        ymax = finite[min(len(finite)-1, math.ceil((len(finite)-1) * .98))] if finite else 1
        scale = max(abs(ymin), abs(ymax), 1)
        ylo, yhi = ymin / scale, ymax / scale
        span = yhi - ylo
        margin = span * .14 if span > 1e-12 else max(.1, abs(ylo) * .1)
        ylo -= margin
        yhi += margin
        X = lambda x: left + (x - lo) / (hi - lo) * (right - left)
        Y = lambda y: top + (yhi - y / scale) / (yhi - ylo) * (bottom - top)
        for i in range(5):
            x = lo + (hi-lo)*i/4
            normalized = ylo + (yhi-ylo)*i/4
            px, py = X(x), top + (4-i)*(bottom-top)/4
            c.create_line(px, top, px, bottom, fill='#e7ece1')
            c.create_line(left, py, right, py, fill='#e7ece1')
            c.create_text(px, h-15, text=f'{x:.4g}', font=('DejaVu Sans', 9), fill='#69786d')
            c.create_text(left-7, py, text=f'{normalized*scale:.4g}', anchor='e', font=('DejaVu Sans', 9), fill='#69786d')
        if lo <= 0 <= hi:
            c.create_line(X(0), top, X(0), bottom, fill='#a5bba8')
        if ylo <= 0 <= yhi:
            c.create_line(left, Y(0), right, Y(0), fill='#a5bba8')
        # Para la pantalla conservamos primero/mínimo/máximo/último por píxel.
        # Los cálculos y CSV mantienen TODAS las muestras, sin reducción.
        series = []
        if self.trial_values is not None:
            series.append((self.trial_values, '#8854ba', (3, 2)))
        series += [([row.estimated for row in rows], GREEN, None), ([row.y for row in rows], '#b56325', (4, 3))]
        for values, color, dash in series:
            runs, run, bucket, bucket_id = [], [], [], None
            def flush_bucket():
                if not bucket:
                    return
                indices = sorted(set((0, len(bucket)-1,
                                      min(range(len(bucket)), key=lambda i: bucket[i][1]),
                                      max(range(len(bucket)), key=lambda i: bucket[i][1]))))
                run.extend(bucket[i] for i in indices)
                bucket.clear()
            for row, value in zip(rows, values):
                px = X(row.x)
                py = Y(value) if math.isfinite(value) else math.nan
                if not math.isfinite(py) or py < top - h*3 or py > bottom + h*3:
                    flush_bucket()
                    if run:
                        runs.append(run[:])
                        run.clear()
                    bucket_id = None
                    continue
                pixel = int(px)
                if pixel != bucket_id:
                    flush_bucket()
                    bucket_id = pixel
                bucket.append((px, min(bottom, max(top, py))))
            flush_bucket()
            if run:
                runs.append(run)
            for segment in runs:
                coords = [v for point in segment for v in point]
                if len(coords) >= 4:
                    c.create_line(*coords, fill=color, width=1.6, dash=dash)
                elif coords:
                    x, y = coords
                    c.create_oval(x-2, y-2, x+2, y+2, fill=color, outline=color)
        self.plot_bounds = (left, right, top, bottom, lo, hi)

    def hover(self, event):
        if not self.result or not hasattr(self, 'plot_bounds'):
            return
        left, right, _, _, lo, hi = self.plot_bounds
        if left <= event.x <= right:
            x = lo + (event.x-left)/(right-left)*(hi-lo)
            trial = f'   propuesta={format_number(self.trial_function(x))}' if self.trial_function else ''
            self.readout.set(f'x={x:.6g}   ŷ={format_number(self.predict(x))}   y={format_number(self.reference(x))}' + trial)
