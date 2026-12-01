"""Gráficas y animación con Tkinter Canvas, sin Matplotlib ni NumPy."""
import math
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from motor import FUNCIONES, Parametros, AlgoritmoGenetico


class Aplicacion:
    def __init__(self, root):
        self.root = root
        root.tk.call("tk", "scaling", 1.333333)
        root.title("Laboratorio evolutivo | 2430086")
        root.geometry("1360x920")
        root.minsize(1120, 790)
        root.configure(background="#eff3fb")
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", font=("DejaVu Sans", 10), background="#eff3fb", foreground="#202d4b")
        style.configure("TButton", padding=(10, 8), background="#e0e7ff")
        style.map("TButton", background=[("active", "#c7d2fe")])
        style.configure("Accent.TButton", background="#4338ca", foreground="white")
        style.map("Accent.TButton", background=[("active", "#3730a3")])
        style.configure("TEntry", fieldbackground="white")
        style.configure("TCombobox", fieldbackground="white")
        style.configure("Treeview", background="white", fieldbackground="white", rowheight=27)
        style.configure("Treeview.Heading", background="#e0e7ff", padding=6)
        style.configure("TLabelframe.Label", foreground="#4338ca", font=("DejaVu Sans", 10, "bold"))
        ttk.Label(root, text="LABORATORIO EVOLUTIVO  /  2430086", font=("DejaVu Sans", 20, "bold")).pack(anchor="w", padx=22, pady=(18, 4))
        ttk.Label(root, text="Jose Oswaldo Tienda Mendoza · Configura, ejecuta y compara generaciones", foreground="#566783").pack(anchor="w", padx=22, pady=(0, 12))
        self.motor = None
        self.calculando = self.reproduciendo = False
        self.numero = 0
        self.trabajo = self.reloj = None
        self.campos = {}
        cuerpo = ttk.Frame(root)
        cuerpo.pack(fill="both", expand=True, padx=18, pady=(0, 12))
        controles = ttk.LabelFrame(cuerpo, text="01  Configuración", padding=12)
        controles.pack(side="left", fill="y", padx=(0, 14))
        self.claves = list(FUNCIONES)
        self.funcion = ttk.Combobox(controles, values=[f.nombre for f in FUNCIONES.values()], state="readonly", width=29)
        self.funcion.grid(row=0, column=0, columnspan=2, pady=(4, 12), sticky="ew")
        self.funcion.current(0)
        self.funcion.bind("<<ComboboxSelected>>", self.cambiar_funcion)
        campos = [("Inferior", "0"), ("Superior", "32"), ("Variables", "1"), ("Tolerancia", "0.0001"),
                  ("Población", "80"), ("Generaciones", "120"), ("Cruce", "0.4"), ("Mutación / bit", "0.001"),
                  ("Elitismo", "0.02"), ("Semilla", "42")]
        for j, (nombre, valor) in enumerate(campos, 1):
            ttk.Label(controles, text=nombre).grid(row=j, column=0, sticky="w", pady=5)
            var = tk.StringVar(value=valor)
            ttk.Entry(controles, textvariable=var, width=12).grid(row=j, column=1, sticky="e", padx=(8, 0), pady=5)
            self.campos[nombre] = var
        ttk.Button(controles, text="Ejecutar experimento", command=self.calcular, style="Accent.TButton").grid(row=11, column=0, columnspan=2, sticky="ew", pady=(18, 6))
        ttk.Button(controles, text="Detener cálculo", command=self.detener).grid(row=12, column=0, columnspan=2, sticky="ew", pady=4)
        ttk.Button(controles, text="Exportar JSON + CSV", command=self.exportar).grid(row=13, column=0, columnspan=2, sticky="ew", pady=4)
        self.formula = ttk.Label(controles, text=FUNCIONES[self.claves[0]].formula, wraplength=260, foreground="#4338ca")
        self.formula.grid(row=14, column=0, columnspan=2, sticky="w", pady=16)
        area = ttk.Frame(cuerpo)
        area.pack(side="left", fill="both", expand=True)
        self.estado = tk.StringVar(value="Pulsa Ejecutar experimento para generar una población inicial.")
        ttk.Label(area, textvariable=self.estado, wraplength=900).pack(fill="x", pady=(0, 10))
        nav = ttk.Frame(area)
        nav.pack(fill="x", pady=4)
        for nombre, cmd in [("Inicio", lambda:self.ir(0)), ("◀", lambda:self.ir(self.numero-1)),
                            ("▶ / Pausa", self.reproducir), ("▶", lambda:self.ir(self.numero+1)),
                            ("Fin", lambda:self.ir(len(self.motor.historial)-1) if self.motor else None)]:
            ttk.Button(nav, text=nombre, command=cmd, width=8).pack(side="left", padx=2)
        self.slider = ttk.Scale(nav, from_=0, to=1, command=self.deslizar)
        self.slider.pack(side="left", fill="x", expand=True, padx=8)
        ttk.Label(nav, text="ms:").pack(side="left")
        self.velocidad = tk.StringVar(value="250")
        ttk.Entry(nav, textvariable=self.velocidad, width=5).pack(side="left")
        vista = ttk.Frame(area)
        vista.pack(fill="x", pady=6)
        self.vinculos = tk.BooleanVar(value=False)
        ttk.Checkbutton(vista, text="Mostrar padres → hijos", variable=self.vinculos, command=self.dibujar).pack(side="left")
        ttk.Label(vista, text="   Proyección: ").pack(side="left")
        self.ejes = []
        for valor in ("x1", "x2"):
            combo = ttk.Combobox(vista, values=["x1", "x2"], state="readonly", width=6)
            combo.set(valor)
            combo.pack(side="left", padx=3)
            combo.bind("<<ComboboxSelected>>", lambda e:self.dibujar())
            self.ejes.append(combo)
        self.graficas = ttk.Panedwindow(area, orient="horizontal")
        self.graficas.pack(fill="both", expand=True, pady=5)
        self.canvas = tk.Canvas(self.graficas, background="white", height=320, highlightthickness=0)
        self.stats = tk.Canvas(self.graficas, background="white", width=360, highlightthickness=0)
        self.graficas.add(self.canvas, weight=3)
        self.graficas.add(self.stats, weight=2)
        self.canvas.bind("<Configure>", lambda e:self.dibujar())
        self.stats.bind("<Configure>", lambda e:self.dibujar())
        ttk.Label(area, text="Azul: individuos · naranja: mejor actual · vínculos: descendencia.\nEn varias variables: proyección de individuos y corte por el mejor actual.", wraplength=900).pack(anchor="w", pady=6)
        tabla_marco = ttk.LabelFrame(area, text="02  Población de la generación", padding=6)
        tabla_marco.pack(fill="x", pady=5)
        columnas = ("id", "x", "f", "padres", "origen")
        self.tabla = ttk.Treeview(tabla_marco, columns=columnas, show="headings", height=5)
        for c, t, w in zip(columnas, ("ID", "Variables", "Valor objetivo", "Padres", "Origen"), (50, 190, 140, 100, 150)):
            self.tabla.heading(c, text=t)
            self.tabla.column(c, width=w, minwidth=40)
        scroll = ttk.Scrollbar(tabla_marco, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=scroll.set)
        self.tabla.pack(side="left", fill="x", expand=True)
        scroll.pack(side="right", fill="y")
        self.detalle = tk.StringVar(value="Selecciona un individuo para consultar sus cromosomas.")
        ttk.Label(area, textvariable=self.detalle, wraplength=900).pack(fill="x", pady=4)
        self.tabla.bind("<<TreeviewSelect>>", self.ver_genes)
        root.bind("<Left>", lambda e:self.ir(self.numero-1))
        root.bind("<Right>", lambda e:self.ir(self.numero+1))

    def cambiar_funcion(self,event=None):
        f = FUNCIONES[self.claves[self.funcion.current()]]
        self.campos["Inferior"].set(str(f.intervalo[0]))
        self.campos["Superior"].set(str(f.intervalo[1]))
        self.campos["Variables"].set(str(f.dimensiones or 2))
        self.formula.configure(text=f.formula)

    def detener(self):
        self.calculando = False
        self.reproduciendo = False
        for atributo in ("trabajo","reloj"):
            token = getattr(self,atributo)
            if token is not None:
                self.root.after_cancel(token)
                setattr(self,atributo,None)

    def calcular(self):
        self.detener()
        try:
            c = {k:v.get() for k,v in self.campos.items()}
            f = FUNCIONES[self.claves[self.funcion.current()]]
            n = int(c["Variables"])
            if n<1 or (f.dimensiones and n != f.dimensiones):
                raise ValueError(f"Esta función requiere {f.dimensiones or 'una o más'} variables.")
            limites = (float(c["Inferior"]),float(c["Superior"]))
            p = Parametros(tuple(limites for _ in range(n)),float(c["Tolerancia"]),int(c["Población"]),
                int(c["Generaciones"]),float(c["Cruce"]),float(c["Mutación / bit"]),float(c["Elitismo"]),int(c["Semilla"]),f.modo)
            motor = AlgoritmoGenetico(f.calcular,p,nombre=f.nombre,formula=f.formula)
            motor.iniciar()
        except (ValueError,OverflowError) as exc:
            messagebox.showerror("Revisar parámetros",str(exc))
            return
        self.motor = motor
        self.formula.configure(text=f.formula+f" · {f.modo}")
        self.ejes[0].configure(values=[f"x{i+1}" for i in range(n)])
        self.ejes[1].configure(values=[f"x{i+1}" for i in range(n)])
        self.ejes[0].set("x1")
        self.ejes[1].set("x2" if n>1 else "x1")
        self.numero = 0
        self.calculando = True
        self.ir(0)
        self.trabajo = self.root.after(1,self.calcular_paso)

    def calcular_paso(self):
        self.trabajo = None
        if not self.calculando:
            return
        try:
            self.motor.paso()
        except ValueError as exc:
            self.detener()
            messagebox.showerror("Error de evaluación",str(exc))
            return
        self.slider.configure(to=max(1,len(self.motor.historial)-1))
        self.ir(len(self.motor.historial)-1)
        if self.numero >= self.motor.parametros.generaciones:
            self.calculando = False
        else:
            self.trabajo = self.root.after(1,self.calcular_paso)

    def deslizar(self,valor):
        if self.motor:
            self.numero = min(len(self.motor.historial)-1,max(0,round(float(valor))))
            self.dibujar()

    def ir(self,numero):
        if self.motor:
            self.numero = min(len(self.motor.historial)-1,max(0,numero))
            self.slider.set(self.numero)
            self.dibujar()

    def reproducir(self):
        if not self.motor or self.calculando:
            return
        self.reproduciendo = not self.reproduciendo
        if self.reproduciendo:
            if self.numero == len(self.motor.historial)-1:
                self.ir(0)
            self.animar()
        elif self.reloj is not None:
            self.root.after_cancel(self.reloj)
            self.reloj = None

    def animar(self):
        self.reloj = None
        if not self.reproduciendo:
            return
        if self.numero >= len(self.motor.historial)-1:
            self.reproduciendo = False
            return
        self.ir(self.numero+1)
        try:
            demora = max(20,int(self.velocidad.get()))
        except ValueError:
            demora = 250
        self.reloj = self.root.after(demora,self.animar)

    @staticmethod
    def marco(canvas,titulo,xnombre,ynombre,xlim,ylim):
        w,h = max(250,canvas.winfo_width()),max(200,canvas.winfo_height())
        l,t,r,b = 72,40,w-30,h-55
        canvas.create_text(w/2,17,text=titulo,font=("TkDefaultFont",11,"bold"))
        canvas.create_rectangle(l,t,r,b,outline="#94a3b8")
        for j in range(5):
            z = j/4
            x = l+(r-l)*z
            y = b-(b-t)*z
            canvas.create_text(x,b+15,text=f"{xlim[0]+z*(xlim[1]-xlim[0]):.4g}",font=("TkDefaultFont",9))
            canvas.create_text(l-6,y,text=f"{ylim[0]+z*(ylim[1]-ylim[0]):.4g}",anchor="e",font=("TkDefaultFont",9))
        canvas.create_text((l+r)/2,h-12,text=xnombre)
        canvas.create_text(15,(t+b)/2,text=ynombre,angle=90)
        return lambda x,y:(l+(x-xlim[0])/(xlim[1]-xlim[0])*(r-l), b-(y-ylim[0])/(ylim[1]-ylim[0])*(b-t))

    def dibujar(self):
        if not self.motor:
            return
        g = self.motor.historial[self.numero]
        mejor = next(i for i in g.individuos if i.id==g.mejor_id)
        self.estado.set(f"Generación {g.numero}/{self.motor.parametros.generaciones} · Mejor = {g.mejor:.9g} · "
            f"x = {', '.join(f'{x:.7g}' for x in mejor.x)} · Media = {g.media:.7g} · "
            f"Diversidad = {g.diversidad:.1%} · Bits por variable = {self.motor.lcrom}")
        for c in (self.canvas,self.stats):
            c.delete("all")
        n = len(mejor.x)
        a = int(self.ejes[0].get()[1:])-1
        b = int(self.ejes[1].get()[1:])-1
        if n>1 and a==b:
            self.canvas.create_text(200,60,text="Elige dos ejes diferentes para la proyección.")
        elif n==1:
            inferior,superior = self.motor.parametros.intervalos[0]
            puntos = []
            for j in range(701):
                x = inferior+(superior-inferior)*j/700
                try:
                    y = self.motor.funcion((x,))
                    if math.isfinite(y):
                        puntos.append((x,y))
                except (ValueError,OverflowError,ZeroDivisionError):
                    pass
            valores = [y for _,y in puntos]+[i.aptitud_bruta for i in g.individuos]
            y0,y1 = min(valores),max(valores)
            margen = (y1-y0)*.08 or max(1,abs(y0)*.08)
            pos = self.marco(self.canvas,"Función y población","x","f(x)",(inferior,superior),(y0-margen,y1+margen))
            if len(puntos)>1:
                self.canvas.create_line(*[z for x,y in puntos for z in pos(x,y)],fill="#475569",width=2)
            self.dibujar_individuos(g,pos,lambda i:(i.x[0],i.aptitud_bruta))
        else:
            limites_a,limites_b = self.motor.parametros.intervalos[a],self.motor.parametros.intervalos[b]
            pos = self.marco(self.canvas,"Proyección de la población + corte de f",f"x{a+1}",f"x{b+1}",limites_a,limites_b)
            muestras = []
            k = 24
            for row in range(k):
                for col in range(k):
                    x = limites_a[0]+(limites_a[1]-limites_a[0])*(col+.5)/k
                    y = limites_b[0]+(limites_b[1]-limites_b[0])*(row+.5)/k
                    v = list(mejor.x)
                    v[a],v[b] = x,y
                    try:
                        valor = self.motor.funcion(v)
                    except (ValueError,OverflowError,ZeroDivisionError):
                        continue
                    if math.isfinite(valor):
                        muestras.append((col,row,valor))
            if muestras:
                minimo,maximo = min(v for _,_,v in muestras),max(v for _,_,v in muestras)
                for col,row,v in muestras:
                    z = (v-minimo)/(maximo-minimo or 1)
                    if self.motor.parametros.modo=="min":
                        z = 1-z
                    tono = int(247-70*z)
                    p1 = pos(limites_a[0]+(limites_a[1]-limites_a[0])*col/k,limites_b[0]+(limites_b[1]-limites_b[0])*row/k)
                    p2 = pos(limites_a[0]+(limites_a[1]-limites_a[0])*(col+1)/k,limites_b[0]+(limites_b[1]-limites_b[0])*(row+1)/k)
                    self.canvas.create_rectangle(*p1,*p2,fill=f"#{tono:02x}{min(255,tono+6):02x}ff",outline="")
                self.canvas.create_text(85,49,text="Más oscuro: mejor valor del corte",anchor="w",font=("TkDefaultFont",9))
            self.dibujar_individuos(g,pos,lambda i:(i.x[a],i.x[b]))
        self.dibujar_estadisticas()
        self.tabla.delete(*self.tabla.get_children())
        anteriores = {i.id for i in self.motor.historial[self.numero-1].individuos} if self.numero else set()
        for i in g.individuos:
            self.tabla.insert("","end",iid=str(i.id),values=(i.id,", ".join(f"{x:.7g}" for x in i.x),
                f"{i.aptitud_bruta:.9g}",", ".join(map(str,i.padres)) or "—", "élite conservada" if i.id in anteriores else i.origen))
        self.detalle.set("Selecciona una fila para ver sus cromosomas (bit menos significativo primero).")

    def dibujar_individuos(self,g,pos,coord):
        if self.vinculos.get() and self.numero:
            anteriores = {i.id:i for i in self.motor.historial[self.numero-1].individuos}
            for i in g.individuos:
                for padre in i.padres:
                    if padre in anteriores:
                        self.canvas.create_line(*pos(*coord(anteriores[padre])),*pos(*coord(i)),fill="#b8c9db",arrow="last")
        for i in sorted(g.individuos,key=lambda i:i.id==g.mejor_id):
            x,y = pos(*coord(i))
            r = 6 if i.id==g.mejor_id else 3
            self.canvas.create_oval(x-r,y-r,x+r,y+r,fill="#f97316" if r==6 else "#2563eb",outline="white")

    def dibujar_estadisticas(self):
        historia = self.motor.historial
        vals = [v for g in historia for v in (g.mejor,g.media,g.peor)]
        lo,hi = min(vals),max(vals)
        margen = (hi-lo)*.08 or 1
        pos = self.marco(self.stats,"Mejor · media · peor (objetivo original)","Generación","f",
                         (0,max(1,len(historia)-1)),(lo-margen,hi+margen))
        for campo,color in (("mejor","#f97316"),("media","#2563eb"),("peor","#94a3b8")):
            puntos = [z for g in historia for z in pos(g.numero,getattr(g,campo))]
            if len(puntos)>=4:
                self.stats.create_line(*puntos,fill=color,width=2)
            else:
                x,y = puntos
                self.stats.create_oval(x-3,y-3,x+3,y+3,fill=color)
        x,y = pos(self.numero,lo-margen)
        _,top = pos(self.numero,hi+margen)
        self.stats.create_line(x,y,x,top,dash=(4,3),fill="#0f172a")

    def ver_genes(self,event=None):
        filas = self.tabla.selection()
        if filas and self.motor:
            i = next(i for i in self.motor.historial[self.numero].individuos if i.id==int(filas[0]))
            genes = " | ".join("".join(map(str,g)) for g in i.genes)
            self.detalle.set(f"ID {i.id} · {i.origen} · cromosomas: {genes}")

    def exportar(self):
        if self.motor:
            carpeta = filedialog.askdirectory(title="Carpeta para historial y estadísticas")
            if carpeta:
                try:
                    self.motor.exportar(carpeta)
                except OSError as exc:
                    messagebox.showerror("No se pudo exportar",str(exc))
                else:
                    messagebox.showinfo("Exportación terminada","Se guardaron historial.json, individuos.csv y estadisticas.csv.")


def abrir():
    root = tk.Tk()
    Aplicacion(root)
    root.mainloop()
