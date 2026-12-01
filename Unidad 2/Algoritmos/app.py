"""Interfaz de escritorio: python app.py. Requiere Tk e igraph."""
from pathlib import Path
from collections import Counter, defaultdict
from math import hypot, inf
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkinter.scrolledtext import ScrolledText
from algoritmos import Modelo, ejecutar, NOMBRES, indexar_recorridos
from matriz_gui import VistaMatriz
from bellman_gui import VistaBellman
from exportacion_excel import exportar_floyd
from exportacion_capturas import exportar_capturas, leer_capturas
from exportacion_presentacion import crear_presentacion
from exportacion_gui import VentanaExportacion
import json

BASE = Path(__file__).resolve().parent
BG, PANEL, TEXT = '#f3f5fc', '#ffffff', '#192747'
BLUE, GREEN, GOLD, PURPLE, MUTED = '#2563eb', '#047857', '#b45309', '#7c3aed', '#526580'
RED, ROSE, CYAN = '#be123c', '#9d174d', '#0369a1'


def numero(x):
    if x == inf:
        return '∞'
    if x == -inf:
        return '−∞'
    return f'{x:.3f}'.rstrip('0').rstrip('.') if isinstance(x, float) else str(x)


class Aplicacion(tk.Tk):
    def __init__(self):
        super().__init__()
        self.tk.call("tk", "scaling", 1.333333)
        self.title('Explorador de grafos | 2430086')
        self.geometry('1440x900')
        self.minsize(1000, 680)
        self.configure(bg=BG)
        self.modelo = Modelo(BASE / 'grafo.json')
        self.pasos, self.indice, self.timer = [], 0, None
        self.matriz_ventana = None
        self.bellman_ventana = None
        self.recorridos_ventana = None
        self.inspeccion = None
        self.historial_recorridos = []
        self.cantidades_recorridos = []
        self.mejoras_recorridos = []
        self.visible_recorridos = 0
        self.paso_ventana = None
        self.exportacion = None
        self.ultima_carpeta_capturas = None
        self.estilo()
        self.construir()
        self.cargar()
        self.protocol('WM_DELETE_WINDOW', self.cerrar)

    def estilo(self):
        s = ttk.Style(self)
        s.theme_use('clam')
        s.configure('.', background=PANEL, foreground=TEXT, font=('DejaVu Sans', 10))
        s.configure('TFrame', background=BG)
        s.configure('TLabel', background=BG)
        s.configure('TButton', padding=(12, 9), background='#e3e9fa', foreground=TEXT)
        s.configure('TNotebook.Tab', padding=(14, 8))
        s.map('TNotebook.Tab', background=[('selected', '#c7d2fe')])
        s.map('Treeview', foreground=[('selected', TEXT)])
        s.map('TButton', background=[('active', '#dbe5f7')])
        s.configure('TCombobox', fieldbackground=PANEL, background=PANEL, foreground=TEXT)
        s.map('TCombobox', fieldbackground=[('readonly', PANEL)], foreground=[('readonly', TEXT)])
        s.configure('Treeview', background=PANEL, fieldbackground=PANEL, foreground=TEXT, rowheight=24)
        s.configure('Treeview.Heading', background='#dbe5f7', foreground=TEXT)
        s.map('Treeview', background=[('selected', '#c7d2fe')])
        self.option_add('*TCombobox*Listbox.background', PANEL)
        self.option_add('*TCombobox*Listbox.foreground', TEXT)

    def construir(self):
        encabezado = ttk.Frame(self, padding=(22, 16))
        encabezado.pack(fill='x')
        ttk.Label(encabezado, text='EXPLORADOR DE GRAFOS  /  2430086', font=('DejaVu Sans', 22, 'bold')).pack(anchor='w')
        ttk.Label(encabezado, text='Jose Oswaldo Tienda Mendoza', foreground=MUTED).pack(anchor='w', pady=(3, 0))
        self.resumen = tk.StringVar()
        ttk.Label(encabezado, textvariable=self.resumen, foreground=MUTED).pack(anchor='w', pady=(4, 0))
        controles = ttk.Frame(self, padding=(22, 4))
        controles.pack(fill='x')
        valores = [str(n) for n in sorted(self.modelo.nodos)]
        self.origen, self.destino = tk.StringVar(value='29'), tk.StringVar(value='70')
        self.algoritmo = tk.StringVar(value='Dijkstra')
        self.selectores_nodos = []
        for texto, var, opciones, ancho in [('Nodo A · origen', self.origen, valores, 6),
                                             ('Nodo B · destino', self.destino, valores, 6),
                                             ('Algoritmo', self.algoritmo, NOMBRES, 18)]:
            ttk.Label(controles, text=texto).pack(side='left', padx=(0, 8))
            box = ttk.Combobox(controles, textvariable=var, values=opciones, width=ancho, state='readonly')
            box.pack(side='left', padx=(0, 18))
            if var is self.origen or var is self.destino:
                self.selectores_nodos.append(box)
            box.bind('<<ComboboxSelected>>', lambda _e: self.cargar())
        ttk.Button(controles, text='Calcular / reiniciar', command=self.cargar).pack(side='left')
        barra_recorridos = ttk.Frame(self, padding=(22, 6))
        barra_recorridos.pack(fill='x')
        self.contador_recorridos = tk.StringVar()
        ttk.Label(barra_recorridos, textvariable=self.contador_recorridos, foreground=CYAN, font=('DejaVu Sans', 11, 'bold')).pack(side='left')
        ttk.Button(barra_recorridos, text='Ver caminos / recorridos', command=self.abrir_recorridos).pack(side='right')
        self.boton_presentacion = ttk.Button(barra_recorridos, text='Crear presentación', command=self.crear_presentacion)
        self.boton_presentacion.pack(side='right', padx=6)
        self.boton_capturas = ttk.Button(barra_recorridos, text='Tomar capturas', command=self.tomar_capturas)
        self.boton_capturas.pack(side='right', padx=6)
        cuerpo = ttk.Frame(self, padding=(16, 10))
        self.visualizacion = ttk.Panedwindow(cuerpo, orient='horizontal')
        self.visualizacion.pack(fill='both', expand=True)
        grafo_panel = ttk.Frame(self.visualizacion)
        self.visualizacion.add(grafo_panel, weight=1)
        self.canvas = tk.Canvas(grafo_panel, bg=BG, highlightthickness=0)
        self.canvas.bind('<Configure>', lambda _e: self.dibujar())
        leyenda = ttk.Frame(grafo_panel, padding=(8, 8))
        leyenda.pack(side='bottom', fill='x')
        for texto, color in [('● Pendiente', BLUE), ('● Visitado / intermediario usado', GREEN),
                             ('● Actual', GOLD), ('● Ruta final', PURPLE), ('● Ciclo negativo', RED)]:
            ttk.Label(leyenda, text=texto, foreground=color, font=('DejaVu Sans', 9)).pack(side='left', padx=8)
        self.canvas.pack(fill='both', expand=True)
        ancho_panel = min(640, max(440, self.winfo_screenwidth()//3))
        panel = ttk.Frame(self.visualizacion, width=ancho_panel, padding=(10, 0))
        panel.pack_propagate(False)
        self.visualizacion.add(panel, weight=0)
        self.visualizacion.insert(0, panel)
        acciones = ttk.Frame(panel)
        acciones.pack(side='bottom', fill='x')
        self.detalles = ttk.Panedwindow(panel, orient='vertical')
        self.detalles.pack(fill='both', expand=True)
        self.estado_panel = ttk.Frame(self.detalles, height=250)
        self.estado_panel.pack_propagate(False)
        self.detalles.add(self.estado_panel, weight=1)
        ttk.Label(self.estado_panel, text='ESTADO DEL ALGORITMO', font=('DejaVu Sans', 11, 'bold')).pack(anchor='w', pady=(6, 6))
        self.descripcion = tk.StringVar()
        descripcion = ttk.Label(self.estado_panel, textvariable=self.descripcion, wraplength=ancho_panel-28,
                                justify='left', foreground=TEXT)
        descripcion.pack(fill='x', pady=(0, 6))
        self.aviso = tk.StringVar()
        aviso = ttk.Label(self.estado_panel, textvariable=self.aviso, wraplength=ancho_panel-28,
                          foreground=GOLD, justify='left')
        aviso.pack(fill='x', pady=(0, 8))
        self.estado_panel.bind('<Configure>', lambda e: [w.configure(wraplength=max(200, e.width-8))
                                                        for w in (descripcion, aviso)])
        tabla_panel = ttk.Frame(self.estado_panel)
        self.tabla = ttk.Treeview(tabla_panel, columns=('nodo', 'dist', 'h', 'f', 'pred', 'estado'), show='headings', height=6)
        for col, titulo, ancho in [('nodo', 'Nodo', 48), ('dist', 'Costo', 70), ('h', 'h', 55), ('f', 'f=g+h', 65), ('pred', 'Π', 56), ('estado', 'Estado', 100)]:
            self.tabla.heading(col, text=titulo)
            self.tabla.column(col, width=ancho, anchor='center', stretch=True)
        scroll = ttk.Scrollbar(tabla_panel, orient='vertical', command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right', fill='y')
        self.tabla.pack(fill='both', expand=True)
        tabla_panel.pack(fill='both', expand=True)
        for n in sorted(self.modelo.nodos):
            self.tabla.insert('', 'end', iid=str(n), values=(n, '∞', '', '', '—', 'Pendiente'))
        self.matriz_panel = ttk.Frame(self.detalles, padding=(4, 6))
        self.matriz_principal_estado = tk.StringVar()
        ttk.Label(self.matriz_panel, text='FLOYD–WARSHALL · MATRIZ EN VIVO',
                  font=('DejaVu Sans', 10, 'bold')).pack(anchor='w')
        estado_matriz = ttk.Label(self.matriz_panel, textvariable=self.matriz_principal_estado,
                                 foreground=GOLD, justify='left', wraplength=ancho_panel-28)
        estado_matriz.pack(fill='x', pady=(3, 5))
        self.matriz_panel.bind('<Configure>', lambda e: estado_matriz.configure(wraplength=max(200, e.width-12)))
        tabs_matriz = ttk.Notebook(self.matriz_panel)
        self.matriz_principal_distancias = VistaMatriz(tabs_matriz, self.modelo.nodos, ancho=46, alto=25, fuente=9)
        self.matriz_principal_rutas = VistaMatriz(tabs_matriz, self.modelo.nodos, ancho=46, alto=25, fuente=9)
        tabs_matriz.add(self.matriz_principal_distancias, text='Distancias')
        tabs_matriz.add(self.matriz_principal_rutas, text='Recorridos')
        controles_matriz = ttk.Frame(self.matriz_panel)
        controles_matriz.pack(side='bottom', fill='x', pady=(4, 0))
        ttk.Button(controles_matriz, text='Siguiente fila', command=self.siguiente_fila).pack(side='left')
        ttk.Label(controles_matriz, text='k:').pack(side='left', padx=(12, 3))
        self.matriz_principal_k = ttk.Combobox(controles_matriz, values=[str(n) for n in self.modelo.nodos],
                                             width=5, state='readonly')
        self.matriz_principal_k.pack(side='left')
        self.matriz_principal_k.bind('<<ComboboxSelected>>', lambda _e: self.ir(next(i for i, p in enumerate(self.pasos)
                           if p.fase == 'intermediario' and p.indices_floyd == (self.modelo.indice[int(self.matriz_principal_k.get())],))))
        ttk.Label(self.matriz_panel, text='Dorado: celda actual · Verde: k · Marrón: fila i · Azul: columna j',
                  foreground=MUTED, wraplength=ancho_panel-28, font=('DejaVu Sans', 9)).pack(side='bottom', anchor='w', pady=(4, 0))
        tabs_matriz.pack(fill='both', expand=True)
        self.bellman_principal = VistaBellman(self.detalles, self.modelo, numero)
        self.boton_matriz = ttk.Button(acciones, text='Ver matriz completa', command=self.abrir_matriz)
        self.boton_excel = ttk.Button(acciones, text='Exportar matrices a Excel', command=self.exportar_matrices)
        self.boton_bellman = ttk.Button(acciones, text='Ver tablas completas', command=self.abrir_bellman)
        pie = ttk.Frame(self, padding=(22, 10))
        self.paso_texto = tk.StringVar()
        ttk.Label(pie, textvariable=self.paso_texto, font=('DejaVu Sans', 10, 'bold')).pack(side='left', padx=(0, 20))
        self.primero = ttk.Button(pie, text='⏮ Inicio', command=lambda: self.ir(0))
        self.primero.pack(side='left', padx=3)
        self.anterior = ttk.Button(pie, text='← Anterior', command=lambda: self.ir(self.indice - 1))
        self.anterior.pack(side='left', padx=3)
        self.play = ttk.Button(pie, text='▶ Reproducir', command=self.reproducir)
        self.play.pack(side='left', padx=3)
        self.siguiente = ttk.Button(pie, text='Siguiente →', command=lambda: self.ir(self.indice + 1))
        self.siguiente.pack(side='left', padx=3)
        self.ultimo = ttk.Button(pie, text='Fin ⏭', command=lambda: self.ir(len(self.pasos) - 1))
        self.ultimo.pack(side='left', padx=3)
        ttk.Label(pie, text='Intervalo (ms)').pack(side='left', padx=(20, 6))
        self.velocidad = tk.IntVar(value=450)
        ttk.Spinbox(pie, from_=40, to=3000, increment=50, width=6, textvariable=self.velocidad).pack(side='left')
        linea = ttk.Frame(self, padding=(22, 0, 22, 16))
        self.cursor = tk.DoubleVar(value=0)
        self.slider = ttk.Scale(linea, from_=0, to=1, variable=self.cursor)
        self.slider.pack(fill='x')
        self.slider.bind('<ButtonRelease-1>', lambda _e: self.ir(round(self.cursor.get())))
        # Reservar el espacio de los controles antes de repartir el resto
        # entre el grafo y la matriz, incluso cuando se reduce la ventana.
        linea.pack(side='bottom', fill='x')
        pie.pack(side='bottom', fill='x')
        cuerpo.pack(fill='both', expand=True)
        self.bind('<Left>', lambda _e: self.ir(self.indice - 1))
        self.bind('<Right>', lambda _e: self.ir(self.indice + 1))
        self.bind('<space>', lambda _e: self.reproducir())

    def cargar(self):
        self.pausar()
        try:
            nombre = self.algoritmo.get()
            modelo = Modelo(BASE / ('grafo_bellman.json' if nombre == 'Bellman–Ford' else 'grafo.json'))
            # La nueva imagen llama 666 al nodo 66 de los otros escenarios.
            for var in (self.origen, self.destino):
                nodo = int(var.get())
                if nodo not in modelo.indice:
                    equivalente = {66: 666, 666: 66}.get(nodo)
                    if equivalente in modelo.indice:
                        var.set(str(equivalente))
            pasos = ejecutar(modelo, nombre, int(self.origen.get()), int(self.destino.get()))
        except (ValueError, KeyError) as error:
            messagebox.showerror('Selección inválida', str(error))
            return
        self.modelo = modelo
        for box in self.selectores_nodos:
            box.configure(values=[str(n) for n in sorted(modelo.nodos)])
        self.tabla.delete(*self.tabla.get_children())
        for n in sorted(modelo.nodos):
            self.tabla.insert('', 'end', iid=str(n))
        escenario = 'pesos negativos · imagen dirigida' if nombre == 'Bellman–Ford' else 'pesos positivos'
        tipo = 'dirigido' if modelo.dirigido else 'no dirigido'
        self.resumen.set(f'{modelo.grafo.vcount()} nodos · {modelo.grafo.ecount()} aristas · {tipo} · {escenario}')
        self.tabla.configure(displaycolumns=('nodo', 'dist', 'h', 'f', 'estado') if nombre == 'A*' else ('nodo', 'dist', 'pred', 'estado') if nombre == 'Bellman–Ford' else ('nodo', 'dist', 'estado'))
        self.tabla.heading('dist', text='g' if nombre == 'A*' else 'Costo')
        for col, ancho in [('nodo', 48), ('dist', 70), ('h', 50), ('f', 68), ('pred', 56), ('estado', 92)]:
            self.tabla.column(col, width=ancho, stretch=(col == 'estado'))
        if self.recorridos_ventana and self.recorridos_ventana.winfo_exists():
            self.recorridos_ventana.destroy()
        self.inspeccion = None
        self.historial_recorridos, self.cantidades_recorridos, self.mejoras_recorridos = indexar_recorridos(pasos)
        self.visible_recorridos, self.paso_ventana = 0, None
        self.pasos, self.indice = pasos, 0
        self.slider.configure(to=len(pasos) - 1)
        nombre = self.algoritmo.get()
        mensajes = {
            'Dijkstra': 'Pesos positivos. Las distancias verdes están fijadas; la ruta aparece al terminar.',
            'Floyd–Warshall': 'La matriz de este panel sigue cada celda por filas y columnas. Exportar matrices a Excel permite guardarlas.',
            'Bellman–Ford': 'Grafo dirigido de la nueva imagen, con ocho pesos negativos y sin ciclos negativos. Las flechas indican los sentidos permitidos; ∞ significa que aún no se ha encontrado una ruta.',
            'A*': 'g: costo desde A; h: estimación geométrica admisible; f=g+h. Se detiene al extraer B. Los demás costos pueden ser tentativos.'
        }
        self.aviso.set(mensajes[nombre])
        self.boton_matriz.configure(state='normal' if nombre == 'Floyd–Warshall' else 'disabled')
        self.boton_excel.configure(state='normal' if nombre == 'Floyd–Warshall' else 'disabled')
        detalle = self.matriz_panel if nombre == 'Floyd–Warshall' else self.bellman_principal if nombre == 'Bellman–Ford' else None
        for vista in (self.matriz_panel, self.bellman_principal):
            visible = str(vista) in map(str, self.detalles.panes())
            if visible and vista is not detalle:
                self.detalles.forget(vista)
            elif not visible and vista is detalle:
                self.detalles.add(vista, weight=2)
        for boton in (self.boton_matriz, self.boton_excel, self.boton_bellman):
            boton.pack_forget()
        if nombre == 'Floyd–Warshall':
            self.boton_matriz.pack(side='left', fill='x', expand=True, pady=6, padx=(0, 4))
            self.boton_excel.pack(side='left', fill='x', expand=True, pady=6)
        elif nombre == 'Bellman–Ford':
            self.boton_bellman.pack(fill='x', pady=6)
        self.boton_bellman.configure(state='normal' if nombre == 'Bellman–Ford' else 'disabled')
        if self.bellman_ventana and self.bellman_ventana.winfo_exists():
            self.bellman_ventana.destroy()
        if self.matriz_ventana and self.matriz_ventana.winfo_exists():
            self.matriz_ventana.destroy()
        self.actualizar()

    def pausar(self):
        if self.timer is not None:
            self.after_cancel(self.timer)
            self.timer = None
        if hasattr(self, 'play'):
            self.play.configure(text='▶ Reproducir')
        if hasattr(self, 'matriz_play') and self.matriz_play.winfo_exists():
            self.matriz_play.configure(text='▶ Reproducir')

    def ir(self, indice):
        self.pausar()
        self.inspeccion = None
        self.indice = max(0, min(indice, len(self.pasos) - 1))
        self.actualizar()

    def reproducir(self):
        if self.timer is not None:
            self.pausar()
            return
        if self.indice == len(self.pasos) - 1:
            self.indice = 0
            self.actualizar()
        self.inspeccion = None
        self.play.configure(text='Ⅱ Pausar')
        if hasattr(self, 'matriz_play') and self.matriz_play.winfo_exists():
            self.matriz_play.configure(text='Ⅱ Pausar')
        self.programar()

    def programar(self):
        try:
            intervalo = max(40, min(3000, self.velocidad.get()))
        except (ValueError, tk.TclError):
            intervalo = 450
            self.velocidad.set(intervalo)
        self.timer = self.after(intervalo, self.tick)

    def tick(self):
        self.timer = None
        if self.indice < len(self.pasos) - 1:
            self.inspeccion = None
            self.indice += 1
            self.actualizar()
        if self.indice == len(self.pasos) - 1:
            self.pausar()
        else:
            self.programar()

    def actualizar(self):
        p = self.pasos[self.indice]
        self.cursor.set(self.indice)
        self.paso_texto.set(f'Paso {self.indice + 1} / {len(self.pasos)}')
        self.descripcion.set(p.texto)
        cantidad = self.cantidades_recorridos[self.indice]
        mejoras = self.mejoras_recorridos[self.indice]
        self.contador_recorridos.set(f'Caminos registrados: {cantidad}  ·  Mejoras: {mejoras}'
                                    + (f'  ·  Abiertos: {len(p.abiertos)}' if p.heuristica else ''))
        for n, d in zip(self.modelo.nodos, p.distancias):
            estado = ('Sin mínimo' if n in p.afectados else 'Ruta' if n in p.ruta else
                      'Actual' if n == p.actual else 'Abierto' if n in p.abiertos else
                      'Cerrado' if p.heuristica and n in p.visitados else
                      'Visitado' if n in p.visitados else 'Descubierto' if d != inf else 'Pendiente')
            if self.algoritmo.get() == 'Bellman–Ford' and p.terminado and d == inf:
                estado = 'Sin ruta'
            i = self.modelo.indice[n]
            h = numero(p.heuristica[i]) if p.heuristica else ''
            f = numero(p.estimados[i]) if p.estimados else ''
            self.tabla.item(str(n), values=(n, numero(d), h, f, str(p.predecesores[i]) if p.predecesores and p.predecesores[i] is not None else '—', estado))
        for boton in (self.primero, self.anterior):
            boton.configure(state='disabled' if self.indice == 0 else 'normal')
        for boton in (self.siguiente, self.ultimo):
            boton.configure(state='disabled' if self.indice == len(self.pasos) - 1 else 'normal')
        self.actualizar_recorridos()
        self.dibujar()
        self.actualizar_matriz()
        self.actualizar_bellman()

    def dibujar(self, canvas=None):
        if not self.pasos:
            return
        c, m, p = canvas if canvas is not None else self.canvas, self.modelo, self.pasos[self.indice]
        seleccionado = self.inspeccion is not None
        recorrido = (self.historial_recorridos[self.inspeccion][1] if seleccionado else
                     p.recorridos[0] if len(p.recorridos) == 1 else None)
        trazo_color = CYAN if seleccionado else GOLD
        ruta_nodos = set(recorrido.nodos) if recorrido else set()
        ruta_aristas = Counter(recorrido.aristas) if recorrido else Counter()
        c.delete('all')
        ancho, alto = max(c.winfo_width(), 100), max(c.winfo_height(), 100)
        escala = min((ancho - 60) / 1430, (alto - 60) / 840)
        escala = max(escala, .03)
        ox, oy = (ancho - 1430 * escala) / 2, (alto - 840 * escala) / 2
        pos = {n: (ox + (x - 80) * escala, oy + (y - 65) * escala) for n, (x, y) in m.posiciones.items()}
        radio = max(12, min(22, 27 * escala))
        fuente = max(8, min(12, int(15 * escala)))
        grupos = Counter(tuple(sorted((a, b))) for a, b, _ in m.aristas)
        usado = defaultdict(int)
        for eid, (a, b, peso) in enumerate(m.aristas):
            x1, y1 = pos[a]
            x2, y2 = pos[b]
            clave = tuple(sorted((a, b)))
            num = usado[clave]
            usado[clave] += 1
            dx, dy = x2 - x1, y2 - y1
            largo = hypot(dx, dy) or 1
            desplazamiento = (num - (grupos[clave] - 1) / 2) * 68 * escala
            cx, cy = (x1 + x2) / 2 - dy / largo * desplazamiento, (y1 + y2) / 2 + dx / largo * desplazamiento
            color = (trazo_color if eid in ruta_aristas else RED if eid in p.ciclo_aristas else PURPLE if eid in p.aristas_ruta else
                     GOLD if eid == p.arista else ROSE if peso < 0 else '#a5b4cc')
            grosor = 4 if eid in ruta_aristas or eid in p.aristas_ruta or eid in p.ciclo_aristas or eid == p.arista else 1.5
            ex, ey = (x2 - dx / largo * radio, y2 - dy / largo * radio) if m.dirigido else (x2, y2)
            c.create_line(x1, y1, cx, cy, ex, ey, smooth=True, fill=color, width=grosor, arrow=tk.LAST if m.dirigido else tk.NONE)
            # El punto medio de la curva cuadrática está a la mitad del desplazamiento.
            lx, ly = (x1 + x2 + 2 * cx) / 4, (y1 + y2 + 2 * cy) / 4
            etiqueta = f'{peso} ×{ruta_aristas[eid]}' if ruta_aristas[eid] > 1 else str(peso)
            tw = max(15, len(etiqueta) * fuente * .65 + 8)
            c.create_rectangle(lx - tw / 2, ly - 9, lx + tw / 2, ly + 9, fill=PANEL, outline=color)
            c.create_text(lx, ly, text=etiqueta, fill=TEXT if color == '#a5b4cc' else color, font=('DejaVu Sans', fuente))
        origen, destino = int(self.origen.get()), int(self.destino.get())
        for n, (x, y) in pos.items():
            color = (trazo_color if n in ruta_nodos else RED if n in p.ciclo_nodos else PURPLE if n in p.ruta else GOLD if n == p.actual else
                     ROSE if n in p.afectados else GREEN if n in p.visitados else BLUE)
            if n in (origen, destino) or n in p.candidatos:
                c.create_oval(x-radio-5, y-radio-5, x+radio+5, y+radio+5, outline=TEXT if n in (origen, destino) else GOLD, width=2)
            c.create_oval(x-radio, y-radio+3, x+radio, y+radio+3, fill='#050914', outline='')
            c.create_oval(x-radio, y-radio, x+radio, y+radio, fill=color, outline='')
            c.create_text(x, y, text=str(n), fill='#f3f5fc', font=('DejaVu Sans', fuente + 1, 'bold'))
            d = p.distancias[m.indice[n]]
            c.create_text(x, y+radio+14, text=f'd={numero(d)}', fill=MUTED, font=('DejaVu Sans', max(8, fuente-1)))
            if n in (origen, destino):
                c.create_text(x, y-radio-14, text='A · origen' if n == origen else 'B · destino', fill=TEXT, font=('DejaVu Sans', max(8, fuente-1)))

        if canvas is None and self.recorridos_ventana and self.recorridos_ventana.winfo_exists():
            self.dibujar(self.recorridos_canvas)

    def abrir_recorridos(self):
        self.pausar()
        if self.recorridos_ventana and self.recorridos_ventana.winfo_exists():
            self.recorridos_ventana.lift()
            return
        v = self.recorridos_ventana = tk.Toplevel(self)
        v.title(f'{self.algoritmo.get()} · Caminos y recorridos registrados')
        v.geometry('1280x780')
        v.minsize(980, 650)
        v.configure(bg=BG)
        v.protocol('WM_DELETE_WINDOW', self.cerrar_recorridos)
        self.resumen_recorridos = tk.StringVar()
        ttk.Label(v, textvariable=self.resumen_recorridos, padding=12, foreground=CYAN,
                  font=('DejaVu Sans', 11, 'bold')).pack(fill='x')
        nota = ('Floyd: conexiones iniciales y rutas que mejoraron entre todos los pares.'
                if self.algoritmo.get() == 'Floyd–Warshall' else
                'Cada fila registra un recorrido candidato evaluado desde A; puede repetirse en otra ronda.')
        ttk.Label(v, text=nota+' Sólo se muestran registros hasta el paso actual.', padding=(12, 0, 12, 8)).pack(fill='x')
        cuerpo = ttk.Frame(v, padding=(12, 0))
        cuerpo.pack(fill='both', expand=True)
        lista = ttk.Frame(cuerpo, width=475)
        lista.pack(side='left', fill='y')
        lista.pack_propagate(False)
        self.recorridos_tabla = ttk.Treeview(lista, columns=('id', 'paso', 'par', 'costo', 'estado'), show='headings')
        for col, titulo, ancho in [('id', '#', 40), ('paso', 'Paso', 52), ('par', 'Origen → fin', 100),
                                   ('costo', 'Costo', 90), ('estado', 'Resultado', 155)]:
            self.recorridos_tabla.heading(col, text=titulo)
            self.recorridos_tabla.column(col, width=ancho, anchor='center', stretch=(col == 'estado'))
        scroll = ttk.Scrollbar(lista, orient='vertical', command=self.recorridos_tabla.yview)
        self.recorridos_tabla.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right', fill='y')
        self.recorridos_tabla.pack(fill='both', expand=True)
        self.recorridos_tabla.bind('<<TreeviewSelect>>', self.seleccionar_recorrido)
        grafico = ttk.Frame(cuerpo, padding=(12, 0))
        grafico.pack(side='left', fill='both', expand=True)
        ttk.Label(grafico, text='Recorrido seleccionado en celeste · ×N indica cuántas veces usa esa arista',
                  foreground=CYAN, wraplength=650).pack(fill='x', pady=(0, 8))
        self.recorridos_canvas = tk.Canvas(grafico, bg=BG, highlightthickness=0)
        self.recorridos_canvas.pack(fill='both', expand=True)
        self.recorridos_canvas.bind('<Configure>', lambda _e: self.dibujar(self.recorridos_canvas))
        self.detalle_recorrido = ScrolledText(v, height=7, wrap='word', bg=PANEL, fg=TEXT,
                                             insertbackground=TEXT, font=('DejaVu Sans', 10))
        self.detalle_recorrido.pack(fill='x', padx=12, pady=10)
        pie = ttk.Frame(v, padding=(12, 0, 12, 12))
        pie.pack(fill='x')
        self.recorrido_anterior = ttk.Button(pie, text='← Recorrido anterior', command=lambda: self.mover_recorrido(-1))
        self.recorrido_anterior.pack(side='left', padx=3)
        self.recorrido_siguiente = ttk.Button(pie, text='Recorrido siguiente →', command=lambda: self.mover_recorrido(1))
        self.recorrido_siguiente.pack(side='left', padx=3)
        self.recorrido_paso = ttk.Button(pie, text='Ir a su paso', command=self.ir_paso_recorrido)
        self.recorrido_paso.pack(side='left', padx=3)
        ttk.Button(pie, text='Volver a la animación', command=self.limpiar_inspeccion).pack(side='right')
        self.visible_recorridos, self.paso_ventana = 0, None
        self.actualizar_recorridos()
        if self.visible_recorridos:
            self.elegir_recorrido(self.visible_recorridos - 1)
        self.dibujar()

    def actualizar_recorridos(self):
        if not self.recorridos_ventana or not self.recorridos_ventana.winfo_exists():
            return
        limite = self.cantidades_recorridos[self.indice]
        if self.paso_ventana != self.indice:
            self.inspeccion = None
            self.recorridos_tabla.selection_remove(self.recorridos_tabla.selection())
            self.escribir_detalle('Selecciona un recorrido para ver los nodos en orden, sus aristas y el costo acumulado.'
                                   if limite else 'Todavía no se han registrado recorridos en este paso.')
        if limite < self.visible_recorridos:
            self.recorridos_tabla.delete(*[str(i) for i in range(limite, self.visible_recorridos)])
        for i in range(self.visible_recorridos, limite):
            paso, r = self.historial_recorridos[i]
            self.recorridos_tabla.insert('', 'end', iid=str(i),
                                         values=(i+1, paso+1, f'{r.nodos[0]} → {r.nodos[-1]}', numero(r.costo), r.estado))
        self.visible_recorridos, self.paso_ventana = limite, self.indice
        self.resumen_recorridos.set(f'{self.algoritmo.get()} · Paso {self.indice+1}/{len(self.pasos)} · '
                                    f'{limite} recorridos registrados · {self.mejoras_recorridos[self.indice]} mejoras')
        self.botones_recorridos()

    def escribir_detalle(self, texto):
        self.detalle_recorrido.configure(state='normal')
        self.detalle_recorrido.delete('1.0', 'end')
        self.detalle_recorrido.insert('1.0', texto)
        self.detalle_recorrido.configure(state='disabled')

    def seleccionar_recorrido(self, _evento=None):
        ids = self.recorridos_tabla.selection()
        if not ids:
            return
        i = int(ids[0])
        if i >= self.cantidades_recorridos[self.indice]:
            return
        self.pausar()
        self.inspeccion = i
        paso, r = self.historial_recorridos[i]
        lineas = [f'Recorrido #{i+1} · Registrado en el paso {paso+1} · {r.estado} · Costo {numero(r.costo)}',
                  'Nodos en orden: '+' → '.join(map(str, r.nodos)),
                  f'{len(r.aristas)} movimientos. El grafo conserva los costos del paso actual; la lista detalla este recorrido.']
        acumulado = 0
        for movimiento, (a, b, eid) in enumerate(zip(r.nodos, r.nodos[1:], r.aristas), 1):
            peso = self.modelo.aristas[eid][2]
            acumulado += peso
            lineas.append(f'{movimiento}. {a} → {b} · arista #{eid} · peso {numero(peso)} · acumulado {numero(acumulado)}')
        self.escribir_detalle('\n'.join(lineas))
        self.botones_recorridos()
        self.dibujar()

    def botones_recorridos(self):
        i = self.inspeccion
        self.recorrido_anterior.configure(state='normal' if i is not None and i > 0 else 'disabled')
        self.recorrido_siguiente.configure(state='normal' if self.visible_recorridos and (i is None or i < self.visible_recorridos-1) else 'disabled')
        self.recorrido_paso.configure(state='normal' if i is not None else 'disabled')

    def elegir_recorrido(self, indice):
        if 0 <= indice < self.visible_recorridos:
            self.recorridos_tabla.selection_set(str(indice))
            self.recorridos_tabla.focus(str(indice))
            self.recorridos_tabla.see(str(indice))
            self.seleccionar_recorrido()

    def mover_recorrido(self, desplazamiento):
        indice = self.inspeccion if self.inspeccion is not None else -1
        self.elegir_recorrido(indice+desplazamiento)

    def ir_paso_recorrido(self):
        if self.inspeccion is not None:
            indice = self.inspeccion
            self.ir(self.historial_recorridos[indice][0])
            self.elegir_recorrido(indice)

    def limpiar_inspeccion(self):
        self.inspeccion = None
        if self.recorridos_ventana and self.recorridos_ventana.winfo_exists():
            self.recorridos_tabla.selection_remove(self.recorridos_tabla.selection())
            self.escribir_detalle('Inspección desactivada. El grafo muestra de nuevo el estado del algoritmo.')
            self.botones_recorridos()
        self.dibujar()

    def cerrar_recorridos(self):
        self.inspeccion = None
        self.recorridos_ventana.destroy()
        self.dibujar()

    def abrir_matriz(self):
        if self.pasos[self.indice].matriz is None:
            return
        if self.matriz_ventana and self.matriz_ventana.winfo_exists():
            self.matriz_ventana.lift()
            return
        v = self.matriz_ventana = tk.Toplevel(self)
        v.title('Floyd–Warshall · recorrido de matrices')
        n = len(self.modelo.nodos)+1
        ancho_celda = max(28, min(38, (self.winfo_screenwidth()-128)//n))
        alto_celda = max(16, min(21, (self.winfo_screenheight()-320)//n))
        ancho = min(self.winfo_screenwidth()-80, max(1000, n*ancho_celda+48))
        alto = min(self.winfo_screenheight()-80, max(700, n*alto_celda+240))
        v.geometry(f'{ancho}x{alto}')
        v.configure(bg=BG)
        self.matriz_estado = tk.StringVar()
        ttk.Label(v, textvariable=self.matriz_estado, padding=12, wraplength=1130,
                  foreground=GOLD).pack(fill='x')
        ttk.Label(v, text='Dorado: celda actual · Verde: fila/columna k · Marrón: fila i · Azul: columna j',
                  padding=(12, 0, 12, 8)).pack(fill='x')
        tabs = ttk.Notebook(v)
        tabs.pack(fill='both', expand=True, padx=12)
        self.matriz_distancias = VistaMatriz(tabs, self.modelo.nodos, ancho=ancho_celda, alto=alto_celda, fuente=9)
        self.matriz_rutas = VistaMatriz(tabs, self.modelo.nodos, ancho=ancho_celda, alto=alto_celda, fuente=9)
        tabs.add(self.matriz_distancias, text='Matriz de distancias')
        tabs.add(self.matriz_rutas, text='Matriz de recorridos')
        ttk.Label(v, text='Recorridos: destino j al inicio; cuando mejora se guarda el intermediario k. Diagonal de distancias = 0.',
                  padding=12, wraplength=1120).pack(fill='x')
        controles = ttk.Frame(v, padding=(12, 0, 12, 12))
        controles.pack(fill='x')
        ttk.Button(controles, text='← Anterior', command=lambda: self.ir(self.indice-1)).pack(side='left', padx=3)
        self.matriz_play = ttk.Button(controles, text=self.play['text'], command=self.reproducir)
        self.matriz_play.pack(side='left', padx=3)
        ttk.Button(controles, text='Siguiente →', command=lambda: self.ir(self.indice+1)).pack(side='left', padx=3)
        ttk.Button(controles, text='Siguiente fila', command=self.siguiente_fila).pack(side='left', padx=3)
        ttk.Label(controles, text='k:').pack(side='left', padx=(12, 3))
        self.matriz_k = ttk.Combobox(controles, values=[str(n) for n in self.modelo.nodos], width=5, state='readonly')
        self.matriz_k.pack(side='left')
        self.matriz_k.bind('<<ComboboxSelected>>', lambda _e: self.ir(next(i for i,p in enumerate(self.pasos)
                           if p.fase=='intermediario' and p.indices_floyd==(self.modelo.indice[int(self.matriz_k.get())],))))
        self.actualizar_matriz()

    def actualizar_matriz(self):
        p = self.pasos[self.indice]
        if p.matriz is None:
            return
        texto = f'Paso {self.indice+1}/{len(self.pasos)}. '
        if len(p.indices_floyd)==3:
            k,i,j=p.indices_floyd
            antes,izq,der,candidato,mejora=p.calculo_floyd
            texto += (f'Iteración {k+1}, k={self.modelo.nodos[k]}, fila i={self.modelo.nodos[i]}, columna j={self.modelo.nodos[j]}. '
                      f'D[i,j] = min({numero(antes)}, {numero(izq)} + {numero(der)}) = {numero(p.matriz[i][j])}. '
                      + ('Se actualiza el costo y el recorrido.' if mejora else 'Se conserva el valor.'))
        else:
            texto += p.texto
        self.matriz_principal_estado.set(texto)
        self.matriz_principal_distancias.actualizar(p.matriz, p.indices_floyd)
        self.matriz_principal_rutas.actualizar(p.matriz_recorridos, p.indices_floyd)
        if p.indices_floyd:
            self.matriz_principal_k.set(str(self.modelo.nodos[p.indices_floyd[0]]))
        if not self.matriz_ventana or not self.matriz_ventana.winfo_exists():
            return
        self.matriz_estado.set(texto)
        self.matriz_play.configure(text=self.play['text'])
        if p.indices_floyd:
            self.matriz_k.set(str(self.modelo.nodos[p.indices_floyd[0]]))
        self.matriz_distancias.actualizar(p.matriz, p.indices_floyd)
        self.matriz_rutas.actualizar(p.matriz_recorridos, p.indices_floyd)

    def siguiente_fila(self):
        p=self.pasos[self.indice]
        clave=p.indices_floyd[:2] if len(p.indices_floyd)==3 else None
        for i in range(self.indice+1,len(self.pasos)):
            q=self.pasos[i]
            if q.fase=='comparacion' and (clave is None or q.indices_floyd[:2]!=clave):
                self.ir(i)
                return
        self.ir(len(self.pasos)-1)

    def exportar_matrices(self, archivo=None):
        if self.pasos[self.indice].matriz is None:
            return
        self.pausar()
        interactivo=archivo is None
        if interactivo:
            archivo=filedialog.asksaveasfilename(parent=self,
                       title='Guardar matrices de Floyd–Warshall', defaultextension='.xlsx',
                       initialfile=f'floyd_{self.origen.get()}_{self.destino.get()}.xlsx',
                       filetypes=[('Libro Excel','*.xlsx')])
        if not archivo:
            return
        try:
            exportar_floyd(archivo,self.modelo,self.pasos,self.indice,int(self.origen.get()),int(self.destino.get()))
        except (OSError,ValueError) as error:
            if not interactivo:
                raise
            messagebox.showerror('Error al exportar',str(error))
            return
        if interactivo:
            messagebox.showinfo('Exportación completada',
                  f'Se guardaron el paso actual y la matriz inicial con las {len(self.modelo.nodos)} iteraciones completas, '
                  'cada una con distancias y recorridos. La diagonal null representa 0.')
        return archivo

    def abrir_bellman(self):
        if self.algoritmo.get()!='Bellman–Ford':
            return
        if self.bellman_ventana and self.bellman_ventana.winfo_exists():
            self.bellman_ventana.lift()
            return
        v=self.bellman_ventana=tk.Toplevel(self)
        v.title('Bellman–Ford · vectores d y Π, lista de arcos')
        v.geometry('1100x720')
        v.configure(bg=BG)
        self.bellman_ampliada = VistaBellman(v, self.modelo, numero)
        self.bellman_ampliada.pack(fill='both', expand=True, padx=12, pady=6)
        self.bellman_estado = self.bellman_ampliada.estado
        self.bellman_vectores = self.bellman_ampliada.vectores
        self.bellman_arcos = self.bellman_ampliada.arcos
        pie=ttk.Frame(v,padding=12)
        pie.pack(fill='x')
        ttk.Button(pie,text='← Anterior',command=lambda:self.ir(self.indice-1)).pack(side='left',padx=3)
        ttk.Button(pie,text='Reproducir / Pausar',command=self.reproducir).pack(side='left',padx=3)
        ttk.Button(pie,text='Siguiente →',command=lambda:self.ir(self.indice+1)).pack(side='left',padx=3)
        self.actualizar_bellman()

    def actualizar_bellman(self):
        if self.algoritmo.get() != 'Bellman–Ford':
            return
        p = self.pasos[self.indice]
        self.bellman_principal.actualizar(self.modelo, p, self.indice, len(self.pasos))
        if self.bellman_ventana and self.bellman_ventana.winfo_exists():
            self.bellman_ampliada.actualizar(self.modelo, p, self.indice, len(self.pasos))

    def exportacion_activa(self):
        if self.exportacion and self.exportacion.winfo_exists() and self.exportacion.activo:
            self.exportacion.lift()
            return True
        return False

    def tomar_capturas(self, carpeta=None):
        if self.exportacion_activa(): return
        if carpeta is None:
            carpeta=filedialog.askdirectory(parent=self,title='Carpeta para las capturas de los cuatro algoritmos',
                                            initialdir=str(BASE))
        if not carpeta: return
        self.pausar()
        origen,destino=int(self.origen.get()),int(self.destino.get())
        self.boton_capturas.configure(state='disabled')
        self.boton_presentacion.configure(state='disabled')

        def terminado(tipo,resultado):
            self.boton_capturas.configure(state='normal')
            self.boton_presentacion.configure(state='normal')
            if tipo=='fin':
                self.ultima_carpeta_capturas=Path(resultado)
                datos=json.loads((Path(resultado)/'capturas.json').read_text(encoding='utf-8'))
                guardadas=sum(s['guardadas'] for s in datos['secciones'])
                total=sum(s['total_pasos'] for s in datos['secciones'])
                self.exportacion.conteo.set(f'{guardadas} imágenes guardadas')
                self.exportacion.barra.configure(maximum=max(total,1),value=guardadas)
                if not datos['completo']:
                    self.exportacion.texto.set(f'Capturas canceladas. Se conservaron {guardadas} imágenes.')
                    self.exportacion.barra.configure(value=guardadas)
                else:
                    self.exportacion.texto.set(f'{guardadas} capturas guardadas en cuatro carpetas.')
        tarea=lambda progreso,cancelar:exportar_capturas(BASE,carpeta,origen,destino,progreso,cancelar)
        self.exportacion=VentanaExportacion(self,'Capturas de todos los pasos',tarea,terminado)

    def crear_presentacion(self, carpeta=None, archivo=None):
        if self.exportacion_activa(): return
        if carpeta is None:
            carpeta=self.ultima_carpeta_capturas
            if carpeta is None:
                carpeta=filedialog.askdirectory(parent=self,title='Elige el lote de capturas (la carpeta que contiene capturas.json)',
                                                initialdir=str(BASE))
        if not carpeta: return
        try:
            _,secciones=leer_capturas(carpeta)
        except (OSError,ValueError,KeyError) as error:
            messagebox.showerror('No hay capturas para la presentación',str(error))
            return
        if archivo is None:
            archivo=filedialog.asksaveasfilename(parent=self,title='Guardar presentación de todas las capturas',
                     initialdir=str(carpeta),initialfile='algoritmos_todos_los_pasos.pptx',defaultextension='.pptx',
                     filetypes=[('Presentación PowerPoint','*.pptx')])
        if not archivo: return
        self.pausar()
        self.boton_capturas.configure(state='disabled')
        self.boton_presentacion.configure(state='disabled')

        def terminado(tipo,resultado):
            self.boton_capturas.configure(state='normal')
            self.boton_presentacion.configure(state='normal')
            if tipo=='fin':
                total=sum(len(imgs) for _,imgs in secciones)+len(secciones)
                self.exportacion.conteo.set(f'{total} de {total} diapositivas')
                self.exportacion.barra.configure(maximum=total,value=total)
                self.exportacion.texto.set(f'Presentación creada: {total} diapositivas, todas las imágenes y títulos por algoritmo.')
        tarea=lambda progreso,cancelar:crear_presentacion(carpeta,archivo,progreso=progreso,cancelar=cancelar)
        self.exportacion=VentanaExportacion(self,'Crear presentación de todas las capturas',tarea,terminado)

    def cerrar(self):
        self.pausar()
        if self.exportacion and self.exportacion.winfo_exists() and self.exportacion.activo:
            self.exportacion.cancelacion.set()
        self.destroy()


if __name__ == '__main__':
    Aplicacion().mainloop()
