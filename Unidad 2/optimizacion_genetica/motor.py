"""Algoritmo genético binario; sólo biblioteca estándar de Python."""
from bisect import bisect_left
from dataclasses import dataclass, asdict
import math
import random
import csv
import json
from pathlib import Path


@dataclass(frozen=True)
class Funcion:
    nombre: str
    modo: str
    intervalo: tuple
    dimensiones: int  # 0: número de variables configurable
    formula: str
    calcular: object


FUNCIONES = {
    "max_ackley": Funcion("Máximo: exponenciales (apéndice)", "max", (0, 32), 1,
        "20 + e − 20 exp(−0.2 |x|) − exp(cos(2πx))",
        lambda v: 20 + math.e - 20*math.exp(-.2*abs(v[0])) - math.exp(math.cos(2*math.pi*v[0]))),
    "max_seno": Funcion("Máximo: seno amortiguado", "max", (0, 1), 1,
        "sin⁶(5πx) exp(−2 ln(2) ((x−0.1)/0.8)²)",
        lambda v: math.sin(5*math.pi*v[0])**6 * math.exp(-2*math.log(2)*((v[0]-.1)/.8)**2)),
    "max_lineal": Funcion("Máximo: x + |sin(32πx)|", "max", (0, 1), 1,
        "x + |sin(32πx)|", lambda v: v[0]+abs(math.sin(32*math.pi*v[0]))),
    "max_schaffer1": Funcion("Máximo: seno racional", "max", (0, 10), 1,
        "0.5 − (sin²(x)−0.5)/(1+0.001x⁴)",
        lambda v: .5-(math.sin(v[0])**2-.5)/(1+.001*v[0]**4)),
    "min_coseno": Funcion("Mínimo: coseno racional", "min", (0, 50), 1,
        "1 + cos(x)/(1+0.01x²)", lambda v: 1+math.cos(v[0])/(1+.01*v[0]**2)),
    "min_abs": Funcion("Mínimo: −|x sin(√|x|)| (apéndice)", "min", (-250, 250), 1,
        "−|x sin(√|x|)|", lambda v: -abs(v[0]*math.sin(math.sqrt(abs(v[0]))))),
    "min_racional": Funcion("Mínimo: seno racional", "min", (0, 25), 1,
        "sin(x)/(1+√x+cos(x)/(1+x))",
        lambda v: math.sin(v[0])/(1+math.sqrt(v[0])+math.cos(v[0])/(1+v[0]))),
    "min_exp_literal": Funcion("Mínimo: exponenciales (fórmula dudosa)", "min", (0, 25), 1,
        "5 + exp(0.5πx²) − exp(0.1x cos(πx)); revisar imagen",
        lambda v: 5+math.exp(.5*math.pi*v[0]**2)-math.exp(.1*v[0]*math.cos(math.pi*v[0]))),
    "max_schaffer2": Funcion("Máximo: dos variables", "max", (-40, 40), 2,
        "0.5 − (sin²(√(x₁²+x₂²))−0.5)/(1+0.001(x₁²+x₂²)²)",
        lambda v: .5-(math.sin(math.sqrt(sum(x*x for x in v)))**2-.5)/(1+.001*sum(x*x for x in v)**2)),
    "min_rastrigin": Funcion("Mínimo: Rastrigin (n variables)", "min", (-5.12, 5.12), 0,
        "10n + Σ[xᵢ²−10 cos(2πxᵢ)]", lambda v: 10*len(v)+sum(x*x-10*math.cos(2*math.pi*x) for x in v)),
    "min_michalewicz": Funcion("Mínimo: seno multivariable (literal)", "min", (0, math.pi), 0,
        "−Σ sin(xᵢ) sin²⁰((i+1)xᵢ²/π), i=1,…,n",
        lambda v: -sum(math.sin(x)*math.sin((i+1)*x*x/math.pi)**20 for i,x in enumerate(v,1))),
    "min_multi": Funcion("Mínimo: multivariable (apéndice)", "min", (0, 100), 0,
        "−Σ xᵢ sin(√|xᵢ|)", lambda v: -sum(x*math.sin(math.sqrt(abs(x))) for x in v)),
}


@dataclass(frozen=True)
class Parametros:
    intervalos: tuple = ((0., 32.),)
    tolerancia: float = .0001
    poblacion: int = 80
    generaciones: int = 120
    cruce: float = .4
    mutacion: float = .001
    elitismo: float = .02
    semilla: int = 42
    modo: str = "max"

    def validar(self):
        if self.modo not in ("min", "max"):
            raise ValueError("El modo debe ser min o max.")
        if not self.intervalos or any(not (math.isfinite(a) and math.isfinite(b) and a < b and math.isfinite(b-a)) for a,b in self.intervalos):
            raise ValueError("Cada intervalo requiere límites finitos e inferior < superior.")
        if not math.isfinite(self.tolerancia) or self.tolerancia <= 0:
            raise ValueError("La tolerancia debe ser positiva y finita.")
        if not isinstance(self.poblacion, int) or self.poblacion < 2:
            raise ValueError("La población debe ser un entero ≥ 2.")
        if not isinstance(self.generaciones, int) or self.generaciones < 0:
            raise ValueError("Las generaciones deben ser un entero ≥ 0.")
        if any(not math.isfinite(p) or not 0 <= p <= 1 for p in (self.cruce,self.mutacion,self.elitismo)):
            raise ValueError("Cruce, mutación y elitismo deben estar entre 0 y 1.")


@dataclass(frozen=True)
class Individuo:
    id: int
    genes: tuple
    x: tuple
    aptitud_bruta: float
    padres: tuple = ()
    origen: str = "inicial"


@dataclass(frozen=True)
class Generacion:
    numero: int
    individuos: tuple
    mejor: float
    media: float
    peor: float
    mejor_id: int
    diversidad: float


def bin_dec(genes):
    """El primer bit es el menos significativo, igual que en el libro."""
    return sum(bit << i for i, bit in enumerate(genes))


def decod(genes, inferior, superior):
    return inferior + (superior-inferior)*bin_dec(genes)/((1 << len(genes))-1)


class AlgoritmoGenetico:
    def __init__(self, funcion, parametros, nombre="personalizada", formula=""):
        parametros.validar()
        self.funcion, self.parametros = funcion, parametros
        self.nombre, self.formula = nombre, formula
        self.azar = random.Random(parametros.semilla)
        self.lcrom = []
        for a,b in parametros.intervalos:
            # Calcula ceil(log2(1 + rango/tolerancia)) sin desbordar el cociente.
            longitud = max(1, math.ceil(max(0, math.log2(b-a)-math.log2(parametros.tolerancia))))
            while (b-a)/((1 << longitud)-1) > parametros.tolerancia:
                longitud += 1
            self.lcrom.append(longitud)
        self.historial = []
        self._id = 0

    def adaptacion(self, genes):
        x = tuple(decod(g,a,b) for g,(a,b) in zip(genes,self.parametros.intervalos))
        try:
            valor = float(self.funcion(x))
        except (OverflowError, ValueError, ZeroDivisionError) as exc:
            raise ValueError(f"La función no puede evaluarse en {x}. Revise fórmula e intervalo.") from exc
        if not math.isfinite(valor):
            raise ValueError("La función debe producir valores finitos.")
        return x,valor

    def genera_indiv(self, genes=None, padres=(), origen="inicial"):
        if genes is None:
            genes = tuple(tuple(self.azar.randrange(2) for _ in range(n)) for n in self.lcrom)
        x,valor = self.adaptacion(genes)
        self._id += 1
        return Individuo(self._id,genes,x,valor,padres,origen)

    def poblacion_inicial(self):
        return tuple(self.genera_indiv() for _ in range(self.parametros.poblacion))

    def revisar_adaptacion(self, poblacion):
        """Pesos no negativos para ruleta; conserva el orden del objetivo."""
        valores = [i.aptitud_bruta for i in poblacion]
        escala = max(1., max(abs(v) for v in valores))
        normalizados = [v/escala for v in valores]
        if self.parametros.modo == "min":
            extremo = max(normalizados)
            pesos = [extremo-v for v in normalizados]
        elif min(valores) >= 0:
            pesos = normalizados
        else:
            extremo = min(normalizados)
            pesos = [v-extremo for v in normalizados]
        if max(pesos) == 0:
            return [1.]*len(pesos)
        margen = max(pesos)*.01
        return [p+margen for p in pesos]

    def seleccion(self, poblacion, cantidad):
        pesos = self.revisar_adaptacion(poblacion)
        total = math.fsum(pesos)
        acumulados, suma = [], 0.
        for peso in pesos:
            suma += peso/total
            acumulados.append(suma)
        acumulados[-1] = 1.
        return [poblacion[min(len(poblacion)-1,bisect_left(acumulados,self.azar.random()))] for _ in range(cantidad)]

    def cruce(self, padre1, padre2):
        genes1, genes2 = [], []
        for a,b in zip(padre1.genes,padre2.genes):
            corte = self.azar.randrange(1,len(a)) if len(a)>1 else 1
            genes1.append(a[:corte]+b[corte:])
            genes2.append(b[:corte]+a[corte:])
        return tuple(genes1),tuple(genes2)

    def mutacion(self, genes):
        resultado, cambios = [], 0
        for cromosoma in genes:
            nuevo = []
            for bit in cromosoma:
                cambia = self.azar.random() < self.parametros.mutacion
                nuevo.append(1-bit if cambia else bit)
                cambios += cambia
            resultado.append(tuple(nuevo))
        return tuple(resultado),cambios

    def reproduccion(self, poblacion):
        p = self.parametros
        elite_n = max(1,int(p.poblacion*p.elitismo)) if p.elitismo else 0
        elite = sorted(poblacion,key=lambda i:i.aptitud_bruta,reverse=p.modo=="max")[:elite_n]
        nuevos = list(elite)  # Inmutables: protegidos del cruce y la mutación.
        elegidos = self.seleccion(poblacion,p.poblacion-elite_n)
        candidatos = [i for i in range(len(elegidos)) if self.azar.random()<p.cruce]
        self.azar.shuffle(candidatos)
        descendencia = [(i.genes,(i.id,),"copia") for i in elegidos]
        for j in range(0,len(candidatos)-1,2):
            a,b = candidatos[j:j+2]
            g1,g2 = self.cruce(elegidos[a],elegidos[b])
            padres = (elegidos[a].id,elegidos[b].id)
            descendencia[a],descendencia[b] = (g1,padres,"cruce"),(g2,padres,"cruce")
        for genes,padres,origen in descendencia:
            genes,n = self.mutacion(genes)
            nuevos.append(self.genera_indiv(genes,padres,origen+(f" + {n} mutaciones" if n else "")))
        return tuple(nuevos)

    def evaluacion(self, poblacion, numero):
        mejor = (max if self.parametros.modo=="max" else min)(poblacion,key=lambda i:i.aptitud_bruta)
        valores = [i.aptitud_bruta for i in poblacion]
        escala = max(1.,max(abs(v) for v in valores))
        media = math.fsum(v/escala for v in valores)/len(valores)*escala
        peor = (min if self.parametros.modo=="max" else max)(valores)
        return Generacion(numero,poblacion,mejor.aptitud_bruta,media,peor,mejor.id,
                          len({i.genes for i in poblacion})/len(poblacion))

    def iniciar(self):
        if self.historial:
            raise ValueError("Este motor ya se inició; cree otro para reiniciar.")
        self.historial.append(self.evaluacion(self.poblacion_inicial(),0))
        return self.historial[-1]

    def paso(self):
        if not self.historial:
            return self.iniciar()
        if self.historial[-1].numero >= self.parametros.generaciones:
            return self.historial[-1]
        nueva = self.reproduccion(self.historial[-1].individuos)
        self.historial.append(self.evaluacion(nueva,len(self.historial)))
        return self.historial[-1]

    def ejecutar(self):
        if not self.historial:
            self.iniciar()
        while self.historial[-1].numero < self.parametros.generaciones:
            self.paso()
        return self.historial

    def exportar(self, ruta):
        ruta = Path(ruta)
        ruta.mkdir(parents=True,exist_ok=True)
        datos = {"funcion":self.nombre,"formula":self.formula,
                 "parametros":asdict(self.parametros),"longitudes":self.lcrom,
                 "generaciones":[asdict(g) for g in self.historial]}
        (ruta/"historial.json").write_text(json.dumps(datos,ensure_ascii=False,allow_nan=False),encoding="utf-8")
        with (ruta/"individuos.csv").open("w",newline="",encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["generacion","id","padres","origen",*[f"x{i+1}" for i in range(len(self.lcrom))],"objetivo","genes"])
            for g in self.historial:
                for i in g.individuos:
                    w.writerow([g.numero,i.id,";".join(map(str,i.padres)),i.origen,*i.x,i.aptitud_bruta,
                                " | ".join("".join(map(str,c)) for c in i.genes)])
        with (ruta/"estadisticas.csv").open("w",newline="",encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["generacion","mejor","media","peor","diversidad"])
            w.writerows((g.numero,g.mejor,g.media,g.peor,g.diversidad) for g in self.historial)
