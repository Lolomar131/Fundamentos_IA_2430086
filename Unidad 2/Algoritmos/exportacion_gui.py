"""Trabajo en segundo plano con progreso y cancelación, sin bloquear Tkinter."""
import queue
import threading
import tkinter as tk
from tkinter import ttk
from exportacion_capturas import ExportacionCancelada


class VentanaExportacion(tk.Toplevel):
    def __init__(self, parent, titulo, tarea, terminado):
        super().__init__(parent)
        self.title(titulo)
        self.geometry('660x275')
        self.configure(bg='#f3f5fc')
        self.cancelacion=threading.Event()
        self.cola=queue.Queue(maxsize=2)
        self.terminado=terminado
        self.activo=True
        self.texto=tk.StringVar(value='Preparando…')
        self.conteo=tk.StringVar()
        self.ruta=tk.StringVar()
        ttk.Label(self,textvariable=self.texto,padding=14,wraplength=620).pack(fill='x')
        self.barra=ttk.Progressbar(self,mode='determinate')
        self.barra.pack(fill='x',padx=14,pady=5)
        ttk.Label(self,textvariable=self.conteo,padding=(14,5)).pack(fill='x')
        ttk.Label(self,textvariable=self.ruta,padding=(14,5),wraplength=620).pack(fill='x')
        self.boton=ttk.Button(self,text='Cancelar exportación',command=self.cancelar)
        self.boton.pack(pady=8)
        self.protocol('WM_DELETE_WINDOW',self.cerrar)

        def progreso(datos):
            try: self.cola.put_nowait(('progreso',datos))
            except queue.Full: pass

        def trabajar():
            try:
                resultado=tarea(progreso,self.cancelacion)
                respuesta=('fin',resultado)
            except ExportacionCancelada:
                respuesta=('cancelado',None)
            except Exception as error:
                respuesta=('error',str(error))
            # La ventana puede cerrarse mientras termina el hilo.
            # El resultado no debe bloquearse detrás de mensajes de progreso.
            while not self.cola.empty():
                try: self.cola.get_nowait()
                except queue.Empty: break
            self.cola.put_nowait(respuesta)

        self.hilo=threading.Thread(target=trabajar,daemon=False)
        self.hilo.start()
        self.after(80,self.revisar)

    def revisar(self):
        try:
            while True:
                tipo,datos=self.cola.get_nowait()
                if tipo=='progreso':
                    self.texto.set(datos['texto'])
                    total=datos.get('total',0)
                    self.barra.configure(maximum=max(total,1),value=datos.get('actual',0))
                    self.conteo.set(f'{datos.get("actual",0)} de {total}' if total else '')
                    if datos.get('carpeta'): self.ruta.set(datos['carpeta'])
                else:
                    self.activo=False
                    self.boton.configure(text='Cerrar',command=self.destroy,state='normal')
                    self.texto.set('Exportación cancelada.' if tipo=='cancelado' else 'Error: '+datos if tipo=='error' else 'Exportación finalizada.')
                    if tipo=='fin':
                        self.ruta.set(str(datos));self.barra.configure(value=self.barra['maximum'])
                    self.terminado(tipo,datos)
        except queue.Empty: pass
        if self.activo: self.after(80,self.revisar)

    def cancelar(self):
        self.cancelacion.set()
        self.texto.set('Cancelando al finalizar el archivo actual…')
        self.boton.configure(state='disabled')

    def cerrar(self):
        if self.activo: self.cancelar()
        else: self.destroy()
