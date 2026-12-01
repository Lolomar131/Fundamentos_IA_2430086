"""Matriz con resaltado por celda, filas/columnas y desplazamiento automático."""
import tkinter as tk
from tkinter import ttk
from exportacion_excel import estilo_celda


class VistaMatriz(ttk.Frame):
    def __init__(self, parent, nodos, *, ancho=56, alto=29, fuente=10):
        super().__init__(parent)
        self.nodos=nodos
        self.ancho,self.alto=ancho,alto
        self.canvas=tk.Canvas(self,bg='#f3f5fc',highlightthickness=0)
        v=ttk.Scrollbar(self,orient='vertical',command=self.canvas.yview)
        h=ttk.Scrollbar(self,orient='horizontal',command=self.canvas.xview)
        self.canvas.configure(xscrollcommand=h.set,yscrollcommand=v.set)
        h.pack(side='bottom',fill='x'); v.pack(side='right',fill='y')
        self.canvas.pack(fill='both',expand=True)
        self.celdas={}; self.valores={}; self.colores={}
        n=len(nodos)
        for i in range(-1,n):
            for j in range(-1,n):
                x,y=(j+1)*self.ancho,(i+1)*self.alto
                rect=self.canvas.create_rectangle(x,y,x+self.ancho,y+self.alto,fill='#ffffff',outline='#a5b4cc')
                etiqueta='i / j' if i==j==-1 else str(nodos[j]) if i==-1 else str(nodos[i]) if j==-1 else ''
                texto=self.canvas.create_text(x+self.ancho/2,y+self.alto/2,text=etiqueta,
                                             fill='#192747',font=('DejaVu Sans',fuente,'bold' if i==-1 or j==-1 else 'normal'))
                self.celdas[i,j]=(rect,texto)
        self.canvas.configure(scrollregion=(0,0,(n+1)*self.ancho,(n+1)*self.alto))
        self.ultima_matriz=None

    def actualizar(self, matriz, indices=()):
        n=len(self.nodos)
        paleta={'normal':'#ffffff','diagonal':'#e8edf6','intermediario':'#c6eedb',
                'fila':'#f9e6bf','columna':'#d5e9ff','actual':'#b45309','cambio':'#c6eedb'}
        for i in range(-1,n):
            for j in range(-1,n):
                rol=estilo_celda(i,j,indices) if i>=0 and j>=0 else 'normal'
                if indices and ((i == -1 and j == indices[0]) or (j == -1 and i == indices[0])):
                    rol='intermediario'
                if len(indices)==3 and ((i==indices[1] and j==-1) or (i==-1 and j==indices[2])):
                    rol='actual'
                rect,texto=self.celdas[i,j]
                if self.colores.get((i,j))!=rol:
                    self.canvas.itemconfigure(rect,fill=paleta[rol])
                    self.canvas.itemconfigure(texto,fill='#f3f5fc' if rol=='actual' else '#192747')
                    self.colores[i,j]=rol
                if i>=0 and j>=0 and matriz is not self.ultima_matriz:
                    v=matriz[i][j]
                    t='∞' if v==float('inf') else '−∞' if v==-float('inf') else str(v)
                    if self.valores.get((i,j))!=t:
                        self.canvas.itemconfigure(texto,text=t)
                        self.valores[i,j]=t
        self.ultima_matriz=matriz
        if len(indices)==3:
            _,i,j=indices
            self.mostrar(i,j)

    def mostrar(self,i,j):
        totalx,totaly=(len(self.nodos)+1)*self.ancho,(len(self.nodos)+1)*self.alto
        for inicio,fin,total,vista,mover in [((j+1)*self.ancho,(j+2)*self.ancho,totalx,self.canvas.xview,self.canvas.xview_moveto),
                                           ((i+1)*self.alto,(i+2)*self.alto,totaly,self.canvas.yview,self.canvas.yview_moveto)]:
            a,b=vista()
            if inicio<a*total or fin>b*total:
                mover(max(0,min(1-(b-a),(inicio-56)/total)))
