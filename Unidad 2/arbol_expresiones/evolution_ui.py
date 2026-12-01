"""Evolución visible y controlable con Tkinter; nunca llama Tk desde un hilo."""
import math
import queue
import threading
import tkinter as tk
from tkinter import ttk
from expression import decimal, serialize
from evolution import Evolution
from mutations import KINDS, path_name
from widgets import TreeCanvas, PlotCanvas, GREEN, INK, AMBER, BLUE, format_number


class ErrorCurve(tk.Canvas):
    def __init__(self, parent):
        super().__init__(parent, height=75, bg='white', highlightthickness=0)
        self.values = []
        self.bind('<Configure>', lambda event: self.draw())

    def draw(self):
        self.delete('all')
        finite = [(i, value) for i, value in enumerate(self.values) if value is not None and math.isfinite(value)]
        if not finite:
            self.create_text(15, 20, text='El historial RMSE aparecerá al iniciar.', anchor='w', fill=INK)
            return
        w, h = max(200, self.winfo_width()), max(80, self.winfo_height())
        left, top, right, bottom = 72, 15, w-18, h-25
        low, high = min(v for _, v in finite), max(v for _, v in finite)
        span = high-low
        if span <= 1e-15:
            low, high = low-.1, high+.1
        else:
            low, high = low-span*.08, high+span*.08
        low = max(0, low)
        high = max(high, low+.0000001)
        X = lambda i: left + i/max(1, len(self.values)-1)*(right-left)
        Y = lambda v: top+(high-v)/(high-low)*(bottom-top)
        for value in (low, high):
            self.create_line(left, Y(value), right, Y(value), fill='#e7ece1')
            self.create_text(left-7, Y(value), text=f'{value:.5g}', anchor='e', font=('DejaVu Sans', 9))
        points = []
        for i, value in finite:
            points += [X(i), Y(value)]
        if len(points) >= 4:
            self.create_line(*points, fill=GREEN, width=2)
        else:
            self.create_oval(points[0]-2, points[1]-2, points[0]+2, points[1]+2, fill=GREEN)
        self.create_text(left, h-10, text='0', font=('DejaVu Sans', 9))
        self.create_text(right, h-10, text=str(max(0, len(self.values)-1)), font=('DejaVu Sans', 9))


class EvolutionPanel(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=10)
        self.app = app
        self.engine = None
        self.running = False
        self.paused = False
        self.inflight = False
        self.events = queue.Queue()
        self.cancel = threading.Event()
        self.delay_timer = None
        self.poll_timer = None
        self.token = 0
        self.limit = tk.StringVar(value='200')
        self.delay = tk.StringVar(value='350')
        self.seed = tk.StringVar(value='42')
        self.goal = tk.StringVar(value='0,001')
        self.message = tk.StringVar(value='Inicia para probar las cuatro mutaciones y observar cada propuesta, aceptada o rechazada.')
        self.details = tk.StringVar(value='Violeta: mejor árbol · naranja: objetivo · morado: propuesta actual. La escala sigue al objetivo y al mejor; una propuesta extrema puede quedar recortada.')
        self.count_text = tk.StringVar()
        self.expression_text = tk.StringVar()
        self.metrics_text = tk.StringVar()
        self.build()
        self.poll_timer = self.after(60, self.poll)

    def button(self, frame, text, command):
        ttk.Button(frame, text=text, command=command).pack(side='left', padx=(0, 7), pady=4)

    def build(self):
        ttk.Label(self, text='Las cuatro mutaciones trabajando sobre el error', style='Heading.TLabel').pack(anchor='w')
        settings = ttk.Frame(self)
        settings.pack(fill='x', pady=4)
        for title, variable, width in [('Intentos', self.limit, 7), ('Espera visible (ms)', self.delay, 7), ('Semilla', self.seed, 8), ('Parar con RMSE ≤', self.goal, 10)]:
            ttk.Label(settings, text=title).pack(side='left', padx=(0, 5))
            ttk.Entry(settings, textvariable=variable, width=width).pack(side='left', padx=(0, 16))
        buttons = ttk.Frame(self)
        buttons.pack(fill='x')
        for title, command in [('Iniciar evolución', self.start), ('Pausar / continuar', self.pause), ('Un paso', self.step_once), ('Detener', self.stop)]:
            self.button(buttons, title, command)
        ttk.Label(self, textvariable=self.message, wraplength=850).pack(fill='x', pady=4)
        ttk.Label(self, textvariable=self.count_text, wraplength=1000).pack(anchor='w')
        bottom = ttk.Frame(self)
        bottom.pack(side='bottom', fill='x')
        ttk.Label(bottom, textvariable=self.metrics_text, style='Heading.TLabel', wraplength=1000).pack(anchor='w', pady=4)
        ttk.Entry(bottom, textvariable=self.expression_text, state='readonly', font=('DejaVu Sans Mono', 10)).pack(fill='x')
        ttk.Label(bottom, text='RMSE del mejor individuo frente al número de intentos').pack(anchor='w', pady=(5, 0))
        self.error_curve = ErrorCurve(bottom)
        self.error_curve.pack(fill='x')
        log_frame = ttk.Frame(bottom)
        log_frame.pack(fill='x', pady=4)
        self.log = ttk.Treeview(log_frame, columns=('i', 'kind', 'path', 'trial', 'best', 'decision'), show='headings', height=3)
        for key, title, width in [('i','Intento',65), ('kind','Mutación',170), ('path','Nodo / rama',170), ('trial','RMSE propuesta',150), ('best','RMSE mejor',130), ('decision','Decisión',310)]:
            self.log.heading(key, text=title)
            self.log.column(key, width=width, minwidth=50, anchor='w', stretch=True)
        self.log.pack(side='left', fill='x', expand=True)
        scroll = ttk.Scrollbar(log_frame, orient='vertical', command=self.log.yview)
        scroll.pack(side='right', fill='y')
        self.log.configure(yscrollcommand=scroll.set)
        # La rueda permite revisar el historial incluso mientras continúa la búsqueda.
        ttk.Label(bottom, text='Cada bloque revisa los cuatro tipos compatibles. Una propuesta puede empeorar; el mejor se conserva. No se garantiza un óptimo ni precisión fuera de estas muestras.', wraplength=850).pack(anchor='w')
        pane = ttk.Panedwindow(self, orient='horizontal')
        pane.pack(fill='both', expand=True, pady=5)
        trees = ttk.LabelFrame(pane, text='Padre seleccionado → propuesta mutada', padding=4)
        graph = ttk.LabelFrame(pane, text='Gráfica de la función en vivo', padding=4)
        pane.add(trees, weight=1)
        pane.add(graph, weight=1)
        pane.bind('<Configure>', lambda event: pane.sashpos(0, max(250, event.width//2)))
        tree_row = ttk.Panedwindow(trees, orient='horizontal')
        tree_row.pack(fill='both', expand=True)
        before = ttk.Frame(tree_row)
        after = ttk.Frame(tree_row)
        tree_row.add(before, weight=1)
        tree_row.add(after, weight=1)
        ttk.Label(before, text='Antes · naranja').pack(anchor='w')
        ttk.Label(after, text='Después · azul').pack(anchor='w')
        self.before = TreeCanvas(before, height=250)
        self.after_tree = TreeCanvas(after, height=250)
        self.before.pack(fill='both', expand=True)
        self.after_tree.pack(fill='both', expand=True)
        legend = ttk.Label(graph, textvariable=self.details, wraplength=400)
        legend.pack(side='bottom', fill='x')
        graph.bind('<Configure>', lambda event: legend.configure(wraplength=max(150, event.width-16)))
        self.plot = PlotCanvas(graph)
        self.plot.pack(fill='both', expand=True)

    def show_inputs(self, candidate, reference, result):
        """Vista de los datos actuales; nunca reutiliza el historial de otra ecuación."""
        if self.running:
            return
        self.engine = None
        self.plot.set_data(result, candidate, reference)
        self.before.set_tree(candidate)
        self.after_tree.set_tree(candidate)
        self.expression_text.set(serialize(candidate))
        metrics = result.metrics
        rmse = metrics['rmse'] if metrics['complete'] else None
        self.metrics_text.set('RMSE actual: ' + format_number(rmse))
        self.error_curve.values = [rmse]
        self.error_curve.draw()
        self.log.delete(*self.log.get_children())
        self.count_text.set('Datos actuales: todavía no se ha iniciado una evolución para esta ecuación.')
        self.message.set('Gráfica actualizada. Pulsa Iniciar evolución para trabajar con la ecuación actual.')

    def clear_inputs(self, error):
        if self.running:
            self.stop()
        self.engine = None
        self.plot.clear()
        self.plot.readout.set('Sin gráfica: ' + error)
        self.before.set_tree(None)
        self.after_tree.set_tree(None)
        self.expression_text.set(self.app.expression.get())
        self.metrics_text.set('Corrige la ecuación o los datos.')
        self.error_curve.values = []
        self.error_curve.draw()
        self.log.delete(*self.log.get_children())
        self.count_text.set('')
        self.message.set(error)

    def update_counts(self):
        parts = [f'{KINDS[kind].split(" · ")[-1]}: {self.engine.counts[kind]} evaluadas, {self.engine.successes[kind]} aceptadas, {self.engine.skipped[kind]} omitidas' for kind in self.engine.counts]
        self.count_text.set('   ·   '.join(parts[:2]) + '\n' + '   ·   '.join(parts[2:]))

    def start(self, single=False):
        if self.running or self.app.busy:
            self.message.set('Ya hay una búsqueda en curso; pausa o detenla primero.')
            return
        try:
            limit = int(self.limit.get())
            delay = int(self.delay.get())
            if not 0 <= delay <= 10000:
                raise ValueError('La espera debe estar entre 0 y 10000 ms.')
            seed = int(self.seed.get())
            goal = decimal(self.goal.get())
            if not self.app.generate():
                raise ValueError(self.app.status.get())
            self.engine = Evolution(self.app.tree, [(r.x, r.y) for r in self.app.result.rows], self.app.settings()[3], seed, limit, goal)
        except ValueError as error:
            self.message.set(str(error))
            return
        self.token += 1
        self.snapshot = self.app.signature()
        self.reference_tree = self.app.reference_tree
        self.running, self.paused = True, single
        self.app.busy = True
        self.cancel = threading.Event()
        self.visible_delay = delay
        self.error_curve.values = [self.engine.best_result.metrics['rmse'] if self.engine.best_result.metrics['complete'] else None]
        self.error_curve.draw()
        self.log.delete(*self.log.get_children())
        self.before.set_tree(self.engine.best_tree)
        self.after_tree.set_tree(self.engine.best_tree)
        self.plot.set_data(self.engine.best_result, self.engine.best_tree, self.reference_tree)
        self.expression_text.set(serialize(self.engine.best_tree))
        self.metrics_text.set('Mejor RMSE inicial: ' + format_number(self.error_curve.values[0]))
        self.update_counts()
        self.message.set('Evolución iniciada: todos los cálculos usan las mismas muestras x,y.')
        self.launch()

    def launch(self):
        self.delay_timer = None
        if not self.running or self.inflight:
            return
        if self.app.signature() != self.snapshot:
            self.stop('Entradas modificadas: evolución detenida sin sobrescribir los cambios.')
            return
        if self.engine.finished:
            self.finish()
            return
        self.inflight = True
        token, engine, cancel = self.token, self.engine, self.cancel
        def worker():
            try:
                result = engine.advance(cancel.is_set)
                self.events.put((token, 'step', result))
            except Exception as error:
                self.events.put((token, 'error', str(error)))
        threading.Thread(target=worker, daemon=True).start()

    def poll(self):
        if self.running and self.app.signature() != self.snapshot:
            self.stop('Entradas modificadas: evolución detenida; no se aplican propuestas pendientes.')
        try:
            while True:
                token, kind, result = self.events.get_nowait()
                if token != self.token:
                    continue
                self.inflight = False
                if not self.running:
                    continue
                if kind == 'error':
                    self.stop(result)
                    continue
                self.show_step(result)
                if self.engine.finished:
                    self.finish()
                elif not self.paused:
                    self.delay_timer = self.after(self.visible_delay, self.launch)
        except queue.Empty:
            pass
        self.poll_timer = self.after(60, self.poll)

    def show_step(self, step):
        if step.accepted:
            # Solo el hilo principal cambia la interfaz y el individuo del laboratorio.
            self.app.accept_evolution_best(step.best_tree, step.best_result, self.reference_tree)
            self.snapshot = self.app.signature()
        self.plot.set_data(step.best_result, step.best_tree, self.reference_tree)
        if step.mutation is not None:
            self.before.set_tree(step.mutation.before, step.mutation.affected_before, AMBER)
            self.after_tree.set_tree(step.mutation.after, step.mutation.affected_after, BLUE)
            self.plot.set_trial(step.mutation.after)
        current = step.trial.metrics if step.trial is not None else None
        trial_rmse = current['rmse'] if current and current['complete'] else None
        best = step.best_result.metrics
        best_rmse = best['rmse'] if best['complete'] else None
        self.error_curve.values.append(best_rmse)
        self.error_curve.draw()
        self.expression_text.set(serialize(step.best_tree))
        self.metrics_text.set(f"Mejor RMSE: {format_number(best_rmse)}   MSE: {format_number(best['mse']) if best['complete'] else 'No definido'}   R²: {format_number(best['r2']) if best['complete'] else 'No definido'}")
        path = path_name(step.mutation.path) if step.mutation else 'No compatible'
        self.log.insert('', 'end', values=(step.iteration, KINDS[step.kind], path, format_number(trial_rmse), format_number(best_rmse), step.reason))
        self.log.yview_moveto(1)
        self.message.set(f'Intento {step.iteration}/{self.engine.max_steps} · {KINDS[step.kind]} · {step.reason}')
        self.update_counts()

    def pause(self):
        if not self.running:
            return
        self.paused = not self.paused
        if self.paused:
            if self.delay_timer is not None:
                self.after_cancel(self.delay_timer)
                self.delay_timer = None
            self.message.set('Pausa solicitada: si hay una evaluación en curso, se mostrará al terminar. Después puedes avanzar un paso.')
        elif not self.inflight:
            self.launch()

    def step_once(self):
        if not self.running:
            self.start(single=True)
            return
        self.paused = True
        if self.delay_timer is not None:
            self.after_cancel(self.delay_timer)
            self.delay_timer = None
        if not self.inflight:
            self.launch()

    def finish(self):
        reason = 'Objetivo RMSE alcanzado después de revisar los cuatro tipos.' if self.engine.iteration < self.engine.max_steps else 'Se alcanzó el límite de intentos.'
        self.stop(reason + ' Se conserva el mejor árbol encontrado.')

    def stop(self, message='Evolución detenida. Se conserva el último mejor árbol mostrado.'):
        was_running = self.running
        self.running = False
        self.paused = False
        self.cancel.set()
        self.token += 1
        self.inflight = False
        if self.delay_timer is not None:
            self.after_cancel(self.delay_timer)
            self.delay_timer = None
        # No libera el bloqueo de otra búsqueda que el panel no haya iniciado.
        if was_running:
            self.app.busy = False
        self.message.set(message)

    def close(self):
        self.stop()
        if self.poll_timer is not None:
            self.after_cancel(self.poll_timer)
            self.poll_timer = None
