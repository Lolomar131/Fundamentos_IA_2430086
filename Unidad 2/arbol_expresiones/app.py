"""Aplicación de escritorio 100 % Python/Tkinter. Ejecutar: python3 app.py."""
import math
from pathlib import Path
import queue
import random
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from expression import (Node, parse, serialize, sample, walk, validate_height, decimal,
                        complete_parentheses, random_tree, DEFAULT_REFERENCE, DEFAULT_CANDIDATE)
from analysis import compare, compare_data, write_csv, improve
from mutations import KINDS, mutate, path_name, eligible
from symbols import SYMBOLS
from evolution_ui import EvolutionPanel
from widgets import TreeCanvas, PlotCanvas, GREEN, PAPER, INK, AMBER, BLUE, format_number


class App:
    def __init__(self, root):
        self.root = root
        root.tk.call("tk", "scaling", 1.333333)
        root.title('Estudio de expresiones | 2430086')
        root.geometry('1440x980')
        root.minsize(1080, 820)
        root.configure(bg=PAPER)
        self.rng = random.Random()
        self.tree = None
        self.result = None
        self.pending = None
        self.history = []
        self.sequence = []
        self.position = -1
        self.timer = None
        self.busy = False
        self.refresh_timer = None
        self.internal_edit = False
        self.events = queue.Queue()
        self.cancel_event = threading.Event()
        self.status = tk.StringVar()
        self.expression = tk.StringVar(value=DEFAULT_CANDIDATE)
        self.reference = tk.StringVar(value=DEFAULT_REFERENCE)
        self.start = tk.StringVar(value='-10')
        self.end = tk.StringVar(value='10')
        self.step = tk.StringVar(value='0,001')
        self.max_height = tk.StringVar(value='6')
        self.order = tk.StringVar(value='in')
        self.random_node = tk.BooleanVar(value=True)
        self.selected_path = ()
        self.mutation_value = tk.StringVar()
        self.metric_vars = {key: tk.StringVar(value='—') for key in ('rmse', 'mse', 'nmse', 'r2')}
        self.coverage = tk.StringVar()
        self.stats = tk.StringVar()
        self.traversal_status = tk.StringVar()
        self.mutation_text = tk.StringVar(value='Elige una mutación. Naranja: antes; azul: después. Previsualizar no modifica el árbol actual.')
        self.improvement_text = tk.StringVar()
        self.configure_style()
        ttk.Label(root, text='ESTUDIO DE EXPRESIONES  /  2430086', style='Title.TLabel').pack(anchor='w', padx=24, pady=(16, 8))
        ttk.Label(root, text='Jose Oswaldo Tienda Mendoza', foreground='#566783').pack(anchor='w', padx=24)
        ttk.Label(root, textvariable=self.status, wraplength=1360).pack(side='bottom', fill='x', padx=22, pady=(3, 10))
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill='both', expand=True, padx=18, pady=6)
        self.lab = ttk.Frame(self.notebook, padding=12)
        self.mutations_tab = ttk.Frame(self.notebook, padding=12)
        self.help_tab = ttk.Frame(self.notebook, padding=16)
        self.notebook.add(self.lab, text='01  Explorar')
        self.notebook.add(self.mutations_tab, text='02  Mutaciones')
        self.evolution = EvolutionPanel(self.notebook, self)
        self.notebook.add(self.evolution, text='03  Evolución')
        self.notebook.add(self.help_tab, text='04  Referencia')
        self.build_lab()
        self.build_mutations()
        self.build_help()
        for variable in (self.expression, self.reference, self.start, self.end, self.step, self.max_height):
            variable.trace_add('write', self.mark_stale)
        root.protocol('WM_DELETE_WINDOW', self.close)
        self.initial_timer = root.after(100, self.generate)
        self.poll_timer = root.after(80, self.poll_worker)

    def configure_style(self):
        style = ttk.Style(self.root)
        style.theme_use('clam')
        style.configure('.', font=('DejaVu Sans', 10), background=PAPER, foreground=INK)
        style.configure('TButton', padding=(10, 6))
        style.configure('Accent.TButton', background=GREEN, foreground='white')
        style.map('Accent.TButton', background=[('active', '#3730a3')])
        style.configure('Title.TLabel', font=('DejaVu Sans', 20, 'bold'))
        style.configure('Heading.TLabel', font=('DejaVu Sans', 12, 'bold'))
        style.configure('Metric.TLabel', font=('DejaVu Sans Mono', 17, 'bold'))
        style.configure('TNotebook', tabposition='wn')
        style.configure('TNotebook.Tab', padding=(14, 16))
        style.map('TNotebook.Tab', background=[('selected', '#ddd6fe')], foreground=[('selected', INK)])
        style.configure('Treeview', rowheight=28, background='white', fieldbackground='white')
        style.configure('Treeview.Heading', background='#e0e7ff', padding=7)

    def button(self, master, text, command, accent=False):
        button = ttk.Button(master, text=text, command=command, style='Accent.TButton' if accent else 'TButton')
        button.pack(side='left', padx=(0, 7), pady=3)
        return button

    def build_lab(self):
        inputs = ttk.Frame(self.lab)
        inputs.pack(fill='x')
        for i, (label, variable) in enumerate((('Árbol estimado · ŷ', self.expression), ('Función objetivo · y', self.reference))):
            ttk.Label(inputs, text=label).grid(row=i, column=0, sticky='w', padx=(0, 10), pady=4)
            entry = ttk.Entry(inputs, textvariable=variable, font=('DejaVu Sans Mono', 11))
            entry.grid(row=i, column=1, sticky='ew', pady=4)
            entry.bind('<Return>', lambda event: self.generate())
        inputs.columnconfigure(1, weight=1)
        settings = ttk.Frame(self.lab)
        settings.pack(fill='x', pady=5)
        for label, var, width in [('Desde', self.start, 9), ('Hasta', self.end, 9), ('Paso Δx', self.step, 10), ('Altura máx.', self.max_height, 5)]:
            ttk.Label(settings, text=label).pack(side='left', padx=(0, 5))
            entry = ttk.Entry(settings, textvariable=var, width=width)
            entry.pack(side='left', padx=(0, 15))
            entry.bind('<Return>', lambda event: self.generate())
        self.button(settings, 'Restablecer intervalo', self.reset_interval)
        ttk.Label(settings, text='0,001 = 0.001 · raíz en altura 0').pack(side='left', padx=5)
        actions = ttk.Frame(self.lab)
        actions.pack(fill='x')
        self.button(actions, 'Generar / calcular error', self.generate, True)
        self.button(actions, 'Expresión aleatoria', self.random_expression)
        self.button(actions, 'Mejorar árbol', self.start_improve)
        self.button(actions, 'Cancelar búsqueda', self.cancel_event.set)
        self.button(actions, 'CSV objetivo (x,y)', lambda: self.export_csv('reference'))
        self.button(actions, 'CSV con errores', lambda: self.export_csv('comparison'))
        examples = ttk.Frame(self.lab)
        examples.pack(fill='x')
        ttk.Label(examples, text='Ejemplos:').pack(side='left', padx=(0, 6))
        for label, text in [('Ajuste de la foto', DEFAULT_CANDIDATE), ('Raíz', 'raiz(2*x^2+5*x-3)'), ('Ondas', 'sen(x)+cos(2*x)'), ('Racional', '(x+1)/(x-2)')]:
            self.button(examples, label, lambda value=text: self.load_expression(value))
        bottom = ttk.Frame(self.lab)
        bottom.pack(side='bottom', fill='x')
        pane = ttk.Panedwindow(self.lab, orient='horizontal')
        pane.pack(fill='both', expand=True, pady=8)
        tree_panel = ttk.LabelFrame(pane, text='Árbol de expresión', padding=7)
        plot_panel = ttk.LabelFrame(pane, text='Gráfica: árbol ŷ (violeta), objetivo y (naranja)', padding=7)
        pane.add(tree_panel, weight=1)
        pane.add(plot_panel, weight=1)
        controls = ttk.Frame(tree_panel)
        controls.pack(fill='x')
        ttk.Label(controls, textvariable=self.stats).pack(side='left', expand=True, anchor='w')
        self.button(controls, '−', lambda: self.tree_canvas.zoom_by(.8))
        self.button(controls, '+', lambda: self.tree_canvas.zoom_by(1.25))
        self.button(controls, 'Ajustar', lambda: self.tree_canvas.fit())
        self.tree_canvas = TreeCanvas(tree_panel, on_select=self.select_main_node)
        self.tree_canvas.pack(fill='both', expand=True)
        self.plot = PlotCanvas(plot_panel)
        self.plot.pack(fill='both', expand=True)
        metric_frame = ttk.Frame(bottom)
        metric_frame.pack(fill='x')
        for i, (name, key) in enumerate((('RMSE', 'rmse'), ('MSE', 'mse'), ('NMSE (energía)', 'nmse'), ('R²', 'r2'))):
            box = ttk.LabelFrame(metric_frame, text=name, padding=8)
            box.grid(row=0, column=i, sticky='ew', padx=4)
            metric_frame.columnconfigure(i, weight=1)
            ttk.Label(box, textvariable=self.metric_vars[key], style='Metric.TLabel').pack(anchor='w')
        ttk.Label(bottom, textvariable=self.coverage).pack(anchor='w', pady=4)
        ttk.Label(bottom, textvariable=self.improvement_text, wraplength=1280).pack(anchor='w')
        traversal = ttk.LabelFrame(bottom, text='Recorridos del árbol', padding=6)
        traversal.pack(fill='x', pady=(5, 0))
        line = ttk.Frame(traversal)
        line.pack(fill='x')
        for label, value in [('Inorden (Inorder)', 'in'), ('Preorden (Preorder)', 'pre'), ('Postorden (Postorder)', 'post')]:
            ttk.Radiobutton(line, text=label, variable=self.order, value=value, command=self.reset_traversal).pack(side='left', padx=6)
        self.button(line, 'Reiniciar', self.reset_traversal)
        self.button(line, 'Paso →', self.next_step)
        self.play_button = self.button(line, '▶ Reproducir', self.toggle_play)
        ttk.Label(line, textvariable=self.traversal_status).pack(side='left', padx=8)
        self.sequence_canvas = tk.Canvas(traversal, bg='white', height=40, highlightthickness=0)
        self.sequence_canvas.pack(fill='x')
        scroll = ttk.Scrollbar(traversal, orient='horizontal', command=self.sequence_canvas.xview)
        scroll.pack(fill='x')
        self.sequence_canvas.configure(xscrollcommand=scroll.set)

    def build_mutations(self):
        ttk.Label(self.mutations_tab, text='Cuatro formas de cambiar un individuo', style='Heading.TLabel').pack(anchor='w')
        ttk.Label(self.mutations_tab, text='Selecciona un nodo o usa selección aleatoria. El reemplazo de rama permite elegir la raíz del árbol.').pack(anchor='w', pady=6)
        controls = ttk.Frame(self.mutations_tab)
        controls.pack(fill='x')
        ttk.Checkbutton(controls, text='Nodo aleatorio entre los compatibles', variable=self.random_node).pack(side='left', padx=(0, 16))
        self.node_choice = ttk.Combobox(controls, state='readonly', width=48)
        self.node_choice.pack(side='left', padx=6)
        self.node_choice.bind('<<ComboboxSelected>>', self.choose_node)
        self.button(controls, 'Volver a raíz', self.select_root)
        manual = ttk.Frame(self.mutations_tab)
        manual.pack(fill='x', pady=(5, 0))
        ttk.Label(manual, text='Nuevo valor de hoja u operador (opcional):').pack(side='left', padx=(0, 8))
        ttk.Entry(manual, textvariable=self.mutation_value, width=18).pack(side='left')
        ttk.Label(manual, text='Vacío = valor aleatorio. Se usa solo en los tipos 1 y 2.').pack(side='left', padx=10)
        buttons = ttk.Frame(self.mutations_tab)
        buttons.pack(fill='x', pady=7)
        for kind, title in KINDS.items():
            self.button(buttons, title, lambda value=kind: self.preview_mutation(value))
        bottom = ttk.Frame(self.mutations_tab)
        bottom.pack(side='bottom', fill='x')
        views = ttk.Panedwindow(self.mutations_tab, orient='horizontal')
        views.pack(fill='both', expand=True, pady=8)
        before_frame = ttk.LabelFrame(views, text='ANTES · naranja: nodo o rama afectados', padding=6)
        after_frame = ttk.LabelFrame(views, text='DESPUÉS · azul: reemplazo o ramas intercambiadas', padding=6)
        views.add(before_frame, weight=1)
        views.add(after_frame, weight=1)
        self.before_canvas = TreeCanvas(before_frame, on_select=self.select_mutation_node, height=220)
        self.after_canvas = TreeCanvas(after_frame, height=220)
        self.before_canvas.pack(fill='both', expand=True)
        self.after_canvas.pack(fill='both', expand=True)
        self.before_expression = tk.StringVar()
        self.after_expression = tk.StringVar()
        for frame, var in ((before_frame, self.before_expression), (after_frame, self.after_expression)):
            ttk.Entry(frame, textvariable=var, state='readonly', font=('DejaVu Sans Mono', 10)).pack(fill='x', pady=5)
        ttk.Label(bottom, textvariable=self.mutation_text, wraplength=1280).pack(fill='x', pady=8)
        self.mutation_metrics = ttk.Treeview(bottom, columns=('metric', 'before', 'after'), show='headings', height=5)
        for col, title in [('metric', 'Indicador'), ('before', 'Antes'), ('after', 'Después')]:
            self.mutation_metrics.heading(col, text=title)
            self.mutation_metrics.column(col, width=200, anchor='center')
        self.mutation_metrics.pack(fill='x')
        apply_line = ttk.Frame(bottom)
        apply_line.pack(fill='x', pady=8)
        self.button(apply_line, 'Aplicar esta mutación', self.apply_mutation, True)
        self.button(apply_line, 'Descartar vista previa', self.discard_mutation)
        self.button(apply_line, 'Deshacer último cambio', self.undo)
        self.button(apply_line, 'Ajustar ambos árboles', lambda: (self.before_canvas.fit(), self.after_canvas.fit()))
        ttk.Label(bottom, text='Una mutación puede mejorar o empeorar el error, o dejarlo igual. Solo cambia el individuo al pulsar Aplicar.').pack(anchor='w')

    def build_help(self):
        table = ttk.Treeview(self.help_tab, columns=('token', 'name', 'arity', 'aliases'), show='headings', height=16)
        for key, title in [('token', 'Símbolo'), ('name', 'Operación'), ('arity', 'Hijos (aridad)'), ('aliases', 'Alias')]:
            table.heading(key, text=title)
            table.column(key, width=200)
        for symbol in SYMBOLS:
            table.insert('', 'end', values=(symbol.token, symbol.name, symbol.arity, ', '.join(symbol.aliases) or '—'))
        table.pack(fill='x', pady=(0, 12))
        help_text = (
            'HOJAS: reemplaza solo un terminal por x, pi, e o un número finito.\n'
            'OPERADORES INTERNOS: reemplaza la operación por otra de igual aridad. Las ramas se conservan.\n'
            'SWITCHING: intercambia subárboles izquierdo y derecho de un nodo binario. + y * pueden dar el mismo resultado.\n'
            'RAMA ALEATORIA: reemplaza un subárbol; la raíz también es válida. Respeta la altura restante y el presupuesto de nodos.\n\n'
            'MSE = Σ(y−ŷ)²/n · RMSE = √MSE · NMSE = Σ(y−ŷ)²/Σy²\n'
            'R² = 1−Σ(y−ŷ)²/Σ(y−ȳ)²; ȳ = Σy/n. R² puede ser negativo.\n'
            'NMSE no se define si todos los y son cero; R² no se define para objetivos constantes.\n'
            'Si hay muestras inválidas no se presenta un error parcial como global. No se eliminan filas del CSV.\n\n'
            'El paso admite coma o punto decimal; dentro de las expresiones usa punto y * explícito. Ángulos en radianes.\n'
            'Altura en aristas: una hoja tiene altura 0. Máximo configurable 0–12; límite 150 nodos y 100001 muestras.\n'
            'Inorden: izquierda → raíz → derecha. Preorden: raíz → izquierda → derecha. Postorden: izquierda → derecha → raíz.\n'
            'Las funciones tienen un solo hijo izquierdo; en inorden se visita ese hijo antes de la función.\n\n'
            'Mejorar árbol ajusta constantes y simplifica. No garantiza descubrir una estructura nueva ni valida fuera de las muestras.\n'
            'La búsqueda se ejecuta en un hilo de trabajo y puede cancelarse. Los dibujos de la gráfica agrupan por píxel; CSV y métricas usan todos los puntos.'
        )
        text = tk.Text(self.help_tab, wrap='word', height=18, bg='white', fg=INK, font=('DejaVu Sans', 10), relief='flat', padx=12, pady=10)
        text.insert('1.0', help_text)
        text.configure(state='disabled')
        text.pack(fill='both', expand=True)

    def cancel_refresh(self):
        if self.refresh_timer is not None:
            self.root.after_cancel(self.refresh_timer)
            self.refresh_timer = None

    def mark_stale(self, *_):
        if self.internal_edit:
            return
        for var in self.metric_vars.values():
            var.set('—')
        self.coverage.set('Actualizando la ecuación y las gráficas…')
        self.pending = None
        if self.evolution.running:
            self.evolution.stop('Entradas modificadas: evolución detenida para actualizar la gráfica.')
        if self.busy:
            self.cancel_event.set()
        self.status.set('Al terminar de escribir se actualizarán ambas gráficas automáticamente.')
        self.cancel_refresh()
        self.refresh_timer = self.root.after(450, self.auto_refresh)

    def auto_refresh(self):
        self.refresh_timer = None
        if self.busy:
            self.refresh_timer = self.root.after(120, self.auto_refresh)
            return
        self.generate(auto=True)

    def settings(self):
        text = self.max_height.get().strip()
        if not text.isdigit():
            raise ValueError('La altura máxima debe ser un entero entre 0 y 12.')
        return decimal(self.start.get()), decimal(self.end.get()), decimal(self.step.get()), validate_height(int(text))

    def signature(self):
        return tuple(var.get() for var in (self.expression, self.reference, self.start, self.end, self.step, self.max_height))

    def calculate(self, auto=False):
        start, end, step, height = self.settings()
        source = self.expression.get().strip()
        source, completed = (source, False) if auto else complete_parentheses(source)
        try:
            candidate = parse(source, height)
        except ValueError as error:
            raise ValueError('Expresión del árbol: ' + str(error)) from None
        try:
            reference = parse(self.reference.get(), 12)
        except ValueError as error:
            raise ValueError('Función objetivo: ' + str(error)) from None
        result = compare(reference, candidate, start, end, step)
        return source, completed, candidate, reference, result

    def generate(self, record=False, auto=False):
        self.cancel_refresh()
        if self.busy:
            if not self.evolution.running:
                self.refresh_timer = self.root.after(120, self.auto_refresh)
            self.status.set('Hay una búsqueda en curso. Esperando a que se cancele para actualizar.')
            return False
        self.stop_play()
        try:
            source, completed, candidate, reference, result = self.calculate(auto=auto)
            if record and self.tree is not None and candidate != self.tree:
                self.history.append(self.tree)
            if source != self.expression.get():
                self.internal_edit = True
                try:
                    self.expression.set(source)
                finally:
                    self.internal_edit = False
            self.tree, self.reference_tree, self.result = candidate, reference, result
            self.stats.set(f'{candidate.size} nodos · altura {candidate.height} / {self.settings()[3]}')
            self.tree_canvas.set_tree(candidate)
            self.plot.set_data(result, candidate, reference)
            self.show_metrics(result)
            self.evolution.show_inputs(candidate, reference, result)
            self.reset_traversal()
            self.pending = None
            self.populate_nodes()
            self.before_canvas.set_tree(candidate)
            self.after_canvas.set_tree(candidate)
            self.before_expression.set(serialize(candidate))
            self.after_expression.set('Elige una mutación para ver el resultado.')
            self.mutation_metrics.delete(*self.mutation_metrics.get_children())
            self.status.set('Se completaron los paréntesis finales faltantes.' if completed else 'Expresión y métricas actualizadas. Haz clic en un nodo para seleccionarlo.')
            return True
        except (ValueError, OverflowError) as error:
            self.result = None
            for var in self.metric_vars.values():
                var.set('—')
            self.coverage.set(str(error))
            self.status.set(str(error))
            self.plot.clear()
            self.plot.readout.set('Sin gráfica: ' + str(error))
            self.tree_canvas.set_tree(None)
            self.stats.set('Expresión o datos no válidos')
            self.sequence = []
            self.position = -1
            self.sequence_canvas.delete('all')
            self.evolution.clear_inputs(str(error))
            return False

    def show_metrics(self, result):
        metrics = result.metrics
        for key, var in self.metric_vars.items():
            var.set(format_number(metrics[key]) if metrics['complete'] else 'No definido')
        self.coverage.set(f"{metrics['valid']} de {metrics['total']} muestras válidas · " +
                          ('comparación global completa.' if metrics['complete'] else f"{metrics['invalid']} no evaluables: comparación global incompleta."))

    def load_expression(self, source):
        if self.busy:
            return
        self.expression.set(source)
        self.generate(record=True)

    def reset_interval(self):
        if self.busy:
            return
        self.start.set('-10')
        self.end.set('10')
        self.step.set('0,001')
        self.generate()

    def random_expression(self):
        if self.busy:
            return
        try:
            start, end, step, height = self.settings()
            points = sample(Node('x'), start, end, step)
            from expression import compile_tree
            tree = Node('x')
            for _ in range(60):
                candidate = random_tree(height, rng=self.rng, require_x=True)
                function = compile_tree(candidate)
                if any(math.isfinite(function(x)) for x, _ in points):
                    tree = candidate
                    break
            self.expression.set(serialize(tree))
            self.generate(record=True)
        except ValueError as error:
            self.status.set(str(error))

    def stop_play(self):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer = None
        if hasattr(self, 'play_button'):
            self.play_button.configure(text='▶ Reproducir')

    def reset_traversal(self):
        self.stop_play()
        self.position = -1
        self.sequence = list(walk(self.tree, self.order.get())) if self.tree else []
        self.highlight()

    def highlight(self):
        c = self.sequence_canvas
        c.delete('all')
        x = 8
        positions = []
        for i, (path, node) in enumerate(self.sequence):
            width = max(42, len(node.label) * 9 + 22)
            fill = GREEN if i == self.position else '#ddd6fe' if i < self.position else '#f2f4fc'
            tag = f'seq_{i}'
            c.create_rectangle(x, 3, x+width, 35, fill=fill, outline='#bcc7e3', tags=(tag,))
            c.create_text(x+width/2, 19, text=node.label, fill='white' if i == self.position else INK, tags=(tag,))
            c.tag_bind(tag, '<Button-1>', lambda event, index=i: self.jump(index))
            positions.append(x)
            x += width + 7
        c.configure(scrollregion=(0, 0, max(x, c.winfo_width()), 40))
        self.tree_canvas.active = self.sequence[self.position][0] if self.position >= 0 and self.sequence else None
        self.tree_canvas.visited = {path for path, _ in self.sequence[:max(0, self.position)]}
        self.tree_canvas.draw()
        self.traversal_status.set('Listo para comenzar' if self.position < 0 else f'Paso {self.position+1} de {len(self.sequence)}')
        if 0 <= self.position < len(positions) and x > c.winfo_width():
            c.xview_moveto(max(0, (positions[self.position]-c.winfo_width()/2) / x))

    def jump(self, index):
        self.stop_play()
        self.position = index
        self.highlight()

    def next_step(self):
        self.stop_play()
        if not self.sequence:
            return
        self.position = 0 if self.position >= len(self.sequence)-1 else self.position + 1
        self.highlight()

    def toggle_play(self):
        if self.timer is not None:
            self.stop_play()
            return
        if not self.sequence:
            return
        if self.position >= len(self.sequence)-1:
            self.position = -1
        self.play_button.configure(text='Ⅱ Pausar')
        self.play_tick()

    def play_tick(self):
        self.position += 1
        self.highlight()
        if self.position >= len(self.sequence)-1:
            self.timer = None
            self.play_button.configure(text='▶ Reproducir')
        else:
            self.timer = self.root.after(650, self.play_tick)

    def select_main_node(self, path):
        self.selected_path = path
        self.random_node.set(False)
        if hasattr(self, 'node_paths') and path in self.node_paths:
            self.node_choice.current(self.node_paths.index(path))
        for i, (node_path, _) in enumerate(self.sequence):
            if node_path == path:
                self.jump(i)
                break
        self.status.set(f'Nodo seleccionado: {path_name(path)}. Puedes usarlo en la pestaña de mutaciones.')

    def populate_nodes(self):
        items = list(walk(self.tree))
        self.node_paths = [path for path, _ in items]
        self.node_choice['values'] = [f'{path_name(path)} · {node.value} · {len(node.children)} hijo(s)' for path, node in items]
        self.node_choice.current(0)
        self.selected_path = ()

    def choose_node(self, event=None):
        index = self.node_choice.current()
        if index >= 0:
            self.select_mutation_node(self.node_paths[index])

    def select_mutation_node(self, path):
        self.selected_path = path
        self.random_node.set(False)
        if path in self.node_paths:
            self.node_choice.current(self.node_paths.index(path))
        self.before_canvas.selected = path
        self.before_canvas.draw()

    def select_root(self):
        self.select_mutation_node(())

    def preview_mutation(self, kind):
        if self.busy:
            return
        # Garantiza que la mutación se aplica a la expresión visible actual.
        selection = self.selected_path
        random_selection = self.random_node.get()
        self.notebook.select(self.mutations_tab)
        if not self.generate():
            self.pending = None
            self.mutation_text.set('No se pudo preparar la mutación: ' + self.status.get())
            return
        self.selected_path = selection if selection in self.node_paths else ()
        self.random_node.set(random_selection)
        self.notebook.select(self.mutations_tab)
        try:
            path = None if random_selection else self.selected_path
            override = self.mutation_value.get().strip()
            kwargs = {}
            if override and kind == 'leaf':
                kwargs['leaf_value'] = override if override in ('x', 'pi', 'e') else repr(decimal(override))
            if override and kind == 'operator':
                kwargs['operator'] = override
            mutation = mutate(self.tree, kind, self.settings()[3], path=path, rng=self.rng, **kwargs)
            self.pending = mutation
            self.pending_signature = self.signature()
            self.show_mutation(mutation)
            self.status.set('Vista previa preparada. Aplicar conserva una copia para deshacer; descartar no cambia el árbol.')
        except ValueError as error:
            self.mutation_text.set(str(error))
            self.status.set(str(error))

    def show_mutation(self, mutation, applied=False):
        """Conserva el antes/después incluso después de aplicar la propuesta."""
        self.notebook.select(self.mutations_tab)
        self.before_canvas.set_tree(mutation.before, mutation.affected_before, AMBER)
        self.after_canvas.set_tree(mutation.after, mutation.affected_after, BLUE)
        self.before_expression.set(serialize(mutation.before))
        self.after_expression.set(serialize(mutation.after))
        prefix = 'APLICADA · ' if applied else 'VISTA PREVIA · '
        self.mutation_text.set(prefix + mutation.description)
        data = [(row.x, row.y) for row in self.result.rows]
        before = compare_data(data, mutation.before).metrics
        after = compare_data(data, mutation.after).metrics
        self.mutation_metrics.delete(*self.mutation_metrics.get_children())
        for key, label in [('rmse', 'RMSE'), ('mse', 'MSE'), ('nmse', 'NMSE'), ('r2', 'R²')]:
            self.mutation_metrics.insert('', 'end', values=(label,
                format_number(before[key]) if before['complete'] else 'No definido',
                format_number(after[key]) if after['complete'] else 'No definido'))
        self.mutation_metrics.insert('', 'end', values=('Cobertura', f"{before['valid']}/{before['total']}", f"{after['valid']}/{after['total']}"))

    def apply_mutation(self):
        if self.busy:
            return
        if self.pending is None:
            self.status.set('Primero previsualiza una mutación.')
            return
        if self.signature() != self.pending_signature:
            self.pending = None
            self.status.set('Los datos cambiaron. Genera otra vista previa antes de aplicar.')
            return
        mutation = self.pending
        self.history.append(self.tree)
        self.expression.set(serialize(mutation.after))
        self.generate()
        self.show_mutation(mutation, applied=True)
        self.pending = None
        self.status.set('Mutación aplicada. Conservas el antes/después; puedes deshacer o preparar otra mutación.')

    def discard_mutation(self):
        self.pending = None
        if self.tree:
            self.before_canvas.set_tree(self.tree)
            self.after_canvas.set_tree(self.tree)
            self.after_expression.set('Vista previa descartada; el árbol actual no cambió.')
        self.mutation_metrics.delete(*self.mutation_metrics.get_children())
        self.mutation_text.set('Vista previa descartada.')

    def undo(self):
        if self.busy:
            return
        if not self.history:
            self.status.set('No hay cambios aplicados para deshacer.')
            return
        previous = self.history[-1]
        try:
            parse(serialize(previous), self.settings()[3])
        except ValueError:
            self.status.set('El árbol anterior supera la altura actual. Aumenta el límite para recuperarlo.')
            return
        self.history.pop()
        self.expression.set(serialize(previous))
        self.generate()
        self.status.set('Se restauró el árbol anterior.')

    def export_csv(self, kind):
        if self.busy:
            return
        try:
            start, end, step, height = self.settings()
            reference = parse(self.reference.get(), 12)
            candidate = reference if kind == 'reference' else parse(self.expression.get(), height)
            result = compare(reference, candidate, start, end, step)
            path = filedialog.asksaveasfilename(parent=self.root, title='Guardar CSV', defaultextension='.csv',
                initialfile='objetivo_x_y.csv' if kind == 'reference' else 'comparacion_errores.csv',
                filetypes=[('CSV', '*.csv')])
            if path:
                write_csv(path, result, kind)
                self.status.set(f'CSV guardado: {len(result.rows)} filas de datos. {path}')
        except (ValueError, OSError) as error:
            self.status.set(str(error))

    def start_improve(self):
        if self.busy or not self.generate():
            return
        self.busy = True
        self.cancel_event.clear()
        signature = self.signature()
        tree = self.tree
        data = [(row.x, row.y) for row in self.result.rows]
        height = self.settings()[3]
        self.improvement_text.set('Buscando mejoras… Puedes cancelar. No edites las entradas mientras termina.')
        def worker():
            try:
                result = improve(tree, data, height,
                    progress=lambda count, mse: self.events.put(('progress', count, mse)),
                    cancelled=self.cancel_event.is_set)
                self.events.put(('done', signature, result))
            except Exception as error:
                self.events.put(('error', str(error)))
        threading.Thread(target=worker, daemon=True).start()

    def poll_worker(self):
        try:
            while True:
                event = self.events.get_nowait()
                if event[0] == 'progress':
                    self.improvement_text.set(f'{event[1]} propuestas; mejor MSE = {format_number(event[2])}.')
                elif event[0] == 'error':
                    self.busy = False
                    self.improvement_text.set(event[1])
                else:
                    _, signature, result = event
                    self.busy = False
                    if signature != self.signature() or self.cancel_event.is_set():
                        self.improvement_text.set('Entradas modificadas o búsqueda cancelada: no se aplica el resultado.')
                        continue
                    checked = compare_data([(row.x, row.y) for row in self.result.rows], result['tree'])
                    old = self.result.metrics['mse'] if self.result.metrics['complete'] else math.inf
                    new = checked.metrics['mse'] if checked.metrics['complete'] else math.inf
                    if result['improved'] and (new < old or new == old and result['tree'].size < self.tree.size):
                        self.history.append(self.tree)
                        self.expression.set(serialize(result['tree']))
                        self.generate()
                        self.improvement_text.set(f"Mejora aplicada: MSE {format_number(old)} → {format_number(new)}; {result['evaluations']} propuestas. Ajuste sobre estas muestras, sin validación externa.")
                    else:
                        self.improvement_text.set(f"No se encontró mejora en {result['evaluations']} propuestas; se conserva el árbol.")
        except queue.Empty:
            pass
        self.poll_timer = self.root.after(80, self.poll_worker)

    def accept_evolution_best(self, tree, result, reference):
        """Instala el mejor genotipo exacto, sin volver a analizar ni perder sus nodos."""
        if self.tree != tree:
            self.history.append(self.tree)
        self.internal_edit = True
        try:
            self.expression.set(serialize(tree))
        finally:
            self.internal_edit = False
        self.tree, self.result, self.reference_tree = tree, result, reference
        self.stats.set(f'{tree.size} nodos · altura {tree.height} / {self.settings()[3]}')
        self.tree_canvas.set_tree(tree)
        self.plot.set_data(result, tree, reference)
        self.show_metrics(result)
        self.reset_traversal()
        self.populate_nodes()
        self.pending = None
        self.status.set('La evolución aplicó una mejora. El objetivo x,y permanece fijo.')

    def close(self):
        self.cancel_refresh()
        self.evolution.close()
        self.cancel_event.set()
        self.stop_play()
        for timer in (self.initial_timer, self.poll_timer):
            try:
                self.root.after_cancel(timer)
            except tk.TclError:
                pass
        self.root.destroy()


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()

if __name__ == '__main__':
    main()
