"""Vista exportable de una instantánea, sin depender del tamaño de la ventana.

Conserva el grafo, el estado y las matrices completas aunque tengan scroll en
la interfaz. Sólo representa los datos ya calculados por algoritmos.py.
"""
from collections import Counter
from functools import lru_cache
from math import hypot, inf
from PIL import Image, ImageDraw, ImageFont
from exportacion_excel import estilo_celda

BG, PANEL, TEXT, MUTED = '#f3f5fc', '#ffffff', '#192747', '#526580'
BLUE, GREEN, GOLD, PURPLE = '#2563eb', '#047857', '#b45309', '#7c3aed'
RED, ROSE = '#be123c', '#9d174d'


def numero(v):
    if v == inf: return '∞'
    if v == -inf: return '−∞'
    return f'{v:.3f}'.rstrip('0').rstrip('.') if isinstance(v, float) else str(v)


@lru_cache(maxsize=24)
def fuente(tamano, negrita=False):
    nombre = 'DejaVuSans-Bold.ttf' if negrita else 'DejaVuSans.ttf'
    for ruta in (nombre, '/usr/share/fonts/truetype/dejavu/'+nombre):
        try: return ImageFont.truetype(ruta, tamano)
        except OSError: pass
    return ImageFont.load_default(size=tamano)


def lineas(texto, ancho, font):
    salida, actual = [], ''
    for palabra in texto.split():
        nueva = (actual+' '+palabra).strip()
        if actual and font.getlength(nueva) > ancho:
            salida.append(actual); actual = palabra
        else: actual = nueva
    return salida+[actual]


class MatrizExportable:
    def __init__(self, nodos):
        self.nodos, self.w, self.h = nodos, 28, 13
        self.anterior = None
        n = len(nodos)+1
        self.textos = Image.new('RGBA', (n*self.w, n*self.h))

    def imagen(self, matriz, indices):
        n, w, h = len(self.nodos), self.w, self.h
        fondo = Image.new('RGB', ((n+1)*w, (n+1)*h), PANEL)
        d, letras = ImageDraw.Draw(fondo), ImageDraw.Draw(self.textos)
        colores = {'normal':PANEL, 'diagonal':'#e8edf6', 'intermediario':'#c6eedb',
                   'fila':'#f9e6bf', 'columna':'#d5e9ff', 'actual':GOLD}
        for i in range(-1, n):
            for j in range(-1, n):
                x, y = (j+1)*w, (i+1)*h
                rol = estilo_celda(i,j,indices) if i>=0 and j>=0 else 'normal'
                if indices and ((i==-1 and j==indices[0]) or (j==-1 and i==indices[0])): rol='intermediario'
                if len(indices)==3 and ((i==-1 and j==indices[2]) or (j==-1 and i==indices[1])): rol='actual'
                d.rectangle((x,y,x+w-1,y+h-1), fill=colores[rol], outline='#a5b4cc')
                if i<0 or j<0:
                    valor = 'i/j' if i==j==-1 else str(self.nodos[j] if i==-1 else self.nodos[i])
                    d.text((x+w/2,y+h/2), valor, font=fuente(10,True), anchor='mm', fill=BG if rol=='actual' else TEXT)
                else:
                    if self.anterior is None or matriz[i][j] != self.anterior[i][j]:
                        letras.rectangle((x,y,x+w-1,y+h-1), fill=(0,0,0,0))
                        letras.text((x+w/2,y+h/2), numero(matriz[i][j]), font=fuente(10), anchor='mm', fill=TEXT)
        fondo.paste(self.textos, mask=self.textos)
        if len(indices)==3:
            _,i,j=indices
            d.text(((j+1.5)*w,(i+1.5)*h), numero(matriz[i][j]), font=fuente(10), anchor='mm', fill=BG)
        self.anterior = matriz
        return fondo


class CapturaPaso:
    def __init__(self, modelo, nombre, origen, destino):
        self.m, self.nombre, self.origen, self.destino = modelo, nombre, origen, destino
        self.distancias = MatrizExportable(modelo.nodos)
        self.recorridos = MatrizExportable(modelo.nodos)

    def crear(self, p, indice, total, registrados=0, mejoras=0):
        im = Image.new('RGB', (1920,1080), BG)
        d = ImageDraw.Draw(im)
        d.text((26,18), self.nombre, fill=TEXT, font=fuente(30,True))
        d.text((1890,30), f'Paso {indice+1} de {total}', anchor='ra', fill=GOLD, font=fuente(22,True))
        d.text((26,62), f'Origen A: {self.origen}    Destino B: {self.destino}    '
               f'Grafo {"dirigido" if self.m.dirigido else "no dirigido"}    '
               f'Caminos registrados: {registrados}    Mejoras: {mejoras}', fill=MUTED, font=fuente(16))
        texto = p.texto
        if p.comparacion_bellman:
            u,v,antes,base,w,candidato,cambio=p.comparacion_bellman
            texto += f'  d({v})={numero(antes)}; d({u})+({w})={numero(candidato)}. Predecesor: actualizar.' if cambio else f'  Conservar costo y predecesor de {v}.'
        for r, linea in enumerate(lineas(texto,1860,fuente(17))):
            d.text((26,94+r*22), linea, fill=GOLD, font=fuente(17))
        if p.matriz is not None:
            self.grafo(d,p,(28,172,920,754))
            self.tabla(d,p,(28,796,916,1038), bloques=3)
            for titulo,cache,matriz,y in [('Matriz de distancias',self.distancias,p.matriz,176),
                                        ('Matriz de recorridos',self.recorridos,p.matriz_recorridos,650)]:
                d.text((986,y-26),titulo,fill=TEXT,font=fuente(17,True))
                im.paste(cache.imagen(matriz,p.indices_floyd),(986,y))
            d.text((986,600),'Dorado: celda actual. Verde: k. Marrón: fila i. Azul: columna j.',fill=MUTED,font=fuente(13))
            d.text((986,1063),'Recorridos: destino j al inicio, intermediario k cuando mejora.',fill=MUTED,font=fuente(12))
        else:
            self.grafo(d,p,(28,172,1190,964))
            self.tabla(d,p,(1230,172,1890,964))
        d.text((28,1048),'Azul: pendiente    Verde: visitado    Dorado: actual    Violeta: ruta final    Rosa: peso negativo',
               fill=MUTED,font=fuente(14))
        return im

    def tabla(self,d,p,box,bloques=1):
        x,y,x2,y2=box
        if p.heuristica: cols=[('Nodo',.10),('g',.17),('h',.17),('f',.17),('Estado',.39)]
        elif p.predecesores: cols=[('Nodo',.12),('Costo',.22),('Π',.16),('Estado',.50)]
        else: cols=[('Nodo',.17),('Costo',.25),('Estado',.58)]
        n=len(self.m.nodos)
        filas=(n+bloques-1)//bloques
        alto=min(24,(y2-y)/(filas+1))
        ancho=(x2-x)/bloques
        for bloque in range(bloques):
            xx=x+bloque*ancho
            d.rectangle((xx,y,xx+ancho-8,y+alto),fill='#dbe5f7')
            cur=xx+5
            for nombre,fraccion in cols:
                d.text((cur,y+alto/2),nombre,fill=TEXT,font=fuente(12,True),anchor='lm');cur+=fraccion*(ancho-8)
        for i,nodo in enumerate(self.m.nodos):
            bloque,fila=divmod(i,filas)
            xx,yy=x+bloque*ancho,y+(fila+1)*alto
            valor=p.distancias[i]
            estado=('Sin mínimo' if nodo in p.afectados else 'Ruta' if nodo in p.ruta else
                    'Actual' if nodo==p.actual else 'Abierto' if nodo in p.abiertos else
                    'Cerrado' if p.heuristica and nodo in p.visitados else 'Visitado' if nodo in p.visitados else
                    'Sin ruta' if self.nombre=='Bellman–Ford' and p.terminado and valor==inf else 'Descubierto' if valor!=inf else 'Pendiente')
            valores=[nodo,numero(valor)]
            if p.heuristica: valores += [numero(p.heuristica[i]),numero(p.estimados[i])]
            elif p.predecesores: valores += ['—' if p.predecesores[i] is None else p.predecesores[i]]
            valores += [estado]
            d.rectangle((xx,yy,xx+ancho-8,yy+alto),fill=PANEL,outline='#a5b4cc')
            cur=xx+5
            for (_,fraccion),v in zip(cols,valores):
                d.text((cur,yy+alto/2),str(v),fill=TEXT,font=fuente(12),anchor='lm');cur+=fraccion*(ancho-8)

    def grafo(self,d,p,box):
        x,y,x2,y2=box
        escala=min((x2-x-60)/1430,(y2-y-60)/840)
        ox,oy=x+(x2-x-1430*escala)/2,y+(y2-y-840*escala)/2
        pos={n:(ox+(px-80)*escala,oy+(py-65)*escala) for n,(px,py) in self.m.posiciones.items()}
        radio=max(12,min(22,27*escala))
        font=fuente(max(10,min(15,int(17*escala))))
        evaluado=p.recorridos[0] if len(p.recorridos)==1 else None
        ruta_ids=Counter(evaluado.aristas) if evaluado else Counter()
        ruta_nodos=set(evaluado.nodos) if evaluado else set()
        grupos=Counter(tuple(sorted((u,v))) for u,v,_ in self.m.aristas)
        usados=Counter()
        for eid,(u,v,w) in enumerate(self.m.aristas):
            a,b=pos[u],pos[v]
            clave=tuple(sorted((u,v)))
            desplazamiento=(usados[clave]-(grupos[clave]-1)/2)*68*escala; usados[clave]+=1
            dx,dy=b[0]-a[0],b[1]-a[1]; largo=hypot(dx,dy) or 1
            c=((a[0]+b[0])/2-dy/largo*desplazamiento,(a[1]+b[1])/2+dx/largo*desplazamiento)
            final=(b[0]-dx/largo*radio,b[1]-dy/largo*radio) if self.m.dirigido else b
            pts=[((1-t)**2*a[0]+2*(1-t)*t*c[0]+t*t*final[0],
                  (1-t)**2*a[1]+2*(1-t)*t*c[1]+t*t*final[1]) for t in (i/20 for i in range(21))]
            color=GOLD if eid in ruta_ids else RED if eid in p.ciclo_aristas else PURPLE if eid in p.aristas_ruta else GOLD if eid==p.arista else ROSE if w<0 else '#a5b4cc'
            ancho=4 if eid in ruta_ids or eid in p.aristas_ruta or eid in p.ciclo_aristas or eid==p.arista else 2
            d.line(pts,fill=color,width=ancho)
            if self.m.dirigido:
                dx,dy=pts[-1][0]-pts[-2][0],pts[-1][1]-pts[-2][1]; l=hypot(dx,dy) or 1
                d.polygon([final,(final[0]-dx/l*10-dy/l*4,final[1]-dy/l*10+dx/l*4),
                                 (final[0]-dx/l*10+dy/l*4,final[1]-dy/l*10-dx/l*4)],fill=color)
            mx,my=pts[10]
            texto=str(w)+(f' ×{ruta_ids[eid]}' if ruta_ids[eid]>1 else '')
            tw=font.getlength(texto)+8
            d.rectangle((mx-tw/2,my-9,mx+tw/2,my+9),fill=PANEL,outline=color)
            d.text((mx,my),texto,font=font,anchor='mm',fill=TEXT if color=='#a5b4cc' else color)
        for nodo,(xx,yy) in pos.items():
            color=GOLD if nodo in ruta_nodos else RED if nodo in p.ciclo_nodos else PURPLE if nodo in p.ruta else GOLD if nodo==p.actual else ROSE if nodo in p.afectados else GREEN if nodo in p.visitados else BLUE
            if nodo in (self.origen,self.destino) or nodo in p.candidatos:
                d.ellipse((xx-radio-4,yy-radio-4,xx+radio+4,yy+radio+4),outline=TEXT if nodo in (self.origen,self.destino) else GOLD,width=2)
            d.ellipse((xx-radio,yy-radio,xx+radio,yy+radio),fill=color)
            d.text((xx,yy),str(nodo),font=fuente(13,True),fill=BG,anchor='mm')
            d.text((xx,yy+radio+10),'d='+numero(p.distancias[self.m.indice[nodo]]),font=fuente(11),fill=MUTED,anchor='mm')
