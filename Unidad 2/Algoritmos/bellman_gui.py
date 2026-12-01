"""Detalle de Bellman–Ford compartido por el panel y la vista ampliada."""
import tkinter as tk
from tkinter import ttk


class VistaBellman(ttk.Frame):
    def __init__(self, parent, modelo, formatear):
        super().__init__(parent, padding=(4, 6))
        self.modelo = None
        self.formatear = formatear
        self.estado = tk.StringVar()
        ttk.Label(self, text='BELLMAN–FORD · VECTORES Y ARCOS',
                  font=('DejaVu Sans', 10, 'bold')).pack(anchor='w')
        descripcion = ttk.Label(self, textvariable=self.estado, foreground='#b45309',
                                wraplength=550, justify='left')
        descripcion.pack(fill='x', pady=(4, 8))
        self.bind('<Configure>', lambda e: descripcion.configure(wraplength=max(200, e.width-12)))
        cuerpo = ttk.Frame(self)
        cuerpo.pack(fill='both', expand=True)
        cuerpo.columnconfigure(0, weight=1, uniform='tablas')
        cuerpo.columnconfigure(1, weight=1, uniform='tablas')
        cuerpo.rowconfigure(0, weight=1)
        self.vectores = self.crear_tabla(cuerpo, 0, [('v', 'V: nodo', 60), ('d', 'd: costo', 75),
                                                    ('pred', 'Π: previo', 75)])
        self.arcos = self.crear_tabla(cuerpo, 1, [('n', '#', 35), ('arco', 'Arco (u,v)', 95),
                                                ('peso', 'Peso', 55)])
        self.arcos.tag_configure('negativo', foreground='#9d174d')
        for nodo in modelo.nodos:
            self.vectores.insert('', 'end', iid=str(nodo))

    @staticmethod
    def crear_tabla(parent, columna, columnas):
        contenedor = ttk.Frame(parent)
        contenedor.grid(row=0, column=columna, sticky='nsew', padx=(0, 5) if columna == 0 else (5, 0))
        tabla = ttk.Treeview(contenedor, columns=tuple(c for c, _, _ in columnas), show='headings', height=8)
        for col, titulo, ancho in columnas:
            tabla.heading(col, text=titulo)
            tabla.column(col, width=ancho, minwidth=30, anchor='center', stretch=True)
        scroll = ttk.Scrollbar(contenedor, command=tabla.yview)
        scroll.pack(side='right', fill='y')
        tabla.configure(yscrollcommand=scroll.set)
        tabla.pack(fill='both', expand=True)
        return tabla

    def actualizar(self, modelo, paso, indice, total):
        if modelo is not self.modelo:
            self.vectores.delete(*self.vectores.get_children())
            for nodo in modelo.nodos:
                self.vectores.insert('', 'end', iid=str(nodo))
            self.arcos.delete(*self.arcos.get_children())
            for i, (u, v, peso, _) in enumerate(modelo.arcos):
                self.arcos.insert('', 'end', iid=str(i), values=(i+1, f'{u} → {v}', peso),
                                  tags=('negativo',) if peso < 0 else ())
            self.modelo = modelo
        numero = self.formatear
        texto = f'Paso {indice+1}/{total}. '
        if paso.comparacion_bellman:
            u, v, antes, base, peso, candidato, mejora = paso.comparacion_bellman
            texto += (f'Ronda {paso.ronda}, arco {paso.arco_bellman+1}/{len(modelo.arcos)}: '
                      f'¿d({v})={numero(antes)} > d({u})={numero(base)} + ({peso}) = {numero(candidato)}? '
                      + ('Sí: actualizar d y Π.' if mejora else 'No: conservar d y Π.'))
            self.arcos.selection_set(str(paso.arco_bellman))
            self.arcos.see(str(paso.arco_bellman))
        else:
            texto += paso.texto
            self.arcos.selection_remove(self.arcos.selection())
        self.estado.set(texto)
        for i, nodo in enumerate(modelo.nodos):
            pred = paso.predecesores[i] if paso.predecesores else None
            self.vectores.item(str(nodo), values=(nodo, numero(paso.distancias[i]), '—' if pred is None else pred))
