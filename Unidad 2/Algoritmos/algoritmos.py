"""Cuatro algoritmos propios; igraph sólo almacena vértices, aristas y pesos."""
from dataclasses import dataclass
from math import inf, hypot, isfinite
import json
from pathlib import Path
import igraph as ig

NOMBRES = ('Dijkstra', 'Floyd–Warshall', 'Bellman–Ford', 'A*')


class Modelo:
    def __init__(self, archivo=None, *, nodos=None, aristas=None,
                 dirigido=False, pesos_negativos=False):
        if archivo is not None:
            datos = json.loads(Path(archivo).read_text(encoding='utf-8'))
            nodos, aristas = datos['nodos'], datos['aristas']
            dirigido = datos.get('dirigido', False)
            aristas = [list(e) for e in aristas]
            if pesos_negativos:
                for a, b, peso in datos.get('pesos_bellman_ford', []):
                    indices = [i for i, (u, v, _) in enumerate(aristas)
                               if ((u, v) == (a, b) if dirigido else {u, v} == {a, b})]
                    if len(indices) != 1:
                        raise ValueError(f'El cambio de peso {a}–{b} debe identificar una sola arista.')
                    aristas[indices[0]][2] = peso
        self.nodos = [int(n) for n in nodos]
        self.posiciones = {int(n): tuple(p) for n, p in nodos.items()}
        self.indice = {n: i for i, n in enumerate(self.nodos)}
        self.dirigido = dirigido
        self.grafo = ig.Graph(n=len(self.nodos), directed=dirigido)
        self.grafo.vs['name'] = [str(n) for n in self.nodos]
        self.grafo.add_edges([(self.indice[a], self.indice[b]) for a, b, _ in aristas])
        self.grafo.es['weight'] = [w for _, _, w in aristas]
        self.aristas, self.arcos = [], []
        self.vecinos = {n: [] for n in self.nodos}
        for e in self.grafo.es:
            a, b = (self.nodos[i] for i in e.tuple)
            w = e['weight']
            if not isfinite(w):
                raise ValueError('Los pesos deben ser números finitos.')
            self.aristas.append((a, b, w))
            self.vecinos[a].append((b, w, e.index))
            self.arcos.append((a, b, w, e.index))
            if not dirigido:
                self.vecinos[b].append((a, w, e.index))
                self.arcos.append((b, a, w, e.index))


@dataclass(frozen=True)
class Recorrido:
    nodos: tuple
    aristas: tuple
    costo: float
    estado: str

    def extender(self, nodo, arista, peso, estado):
        return Recorrido(self.nodos + (nodo,), self.aristas + (arista,), self.costo + peso, estado)


@dataclass(frozen=True)
class Paso:
    texto: str
    distancias: tuple
    visitados: frozenset = frozenset()
    actual: int | None = None
    arista: int | None = None
    ruta: tuple = ()
    aristas_ruta: tuple = ()
    terminado: bool = False
    matriz: tuple | None = None
    candidatos: tuple = ()
    heuristica: tuple = ()
    estimados: tuple = ()
    abiertos: frozenset = frozenset()
    afectados: frozenset = frozenset()
    ciclo_nodos: tuple = ()
    ciclo_aristas: tuple = ()
    recorridos: tuple = ()
    matriz_recorridos: tuple | None = None
    indices_floyd: tuple = ()
    calculo_floyd: tuple = ()
    fase: str = ''
    predecesores: tuple = ()
    ronda: int = 0
    arco_bellman: int | None = None
    comparacion_bellman: tuple = ()


def ejecutar(modelo, nombre, origen, destino):
    if origen not in modelo.indice or destino not in modelo.indice:
        raise ValueError('Selecciona nodos que existan en el grafo.')
    if nombre not in NOMBRES:
        raise ValueError('Algoritmo desconocido.')
    if nombre != 'Bellman–Ford' and any(w < 0 for _, _, w in modelo.aristas):
        raise ValueError(f'{nombre} usa el escenario de pesos no negativos de esta aplicación.')
    funciones = {'Dijkstra': dijkstra, 'Floyd–Warshall': floyd_warshall,
                 'Bellman–Ford': bellman_ford, 'A*': a_estrella}
    return funciones[nombre](modelo, origen, destino)


def reconstruir(padres, origen, destino):
    ruta, ids, vistos = [destino], [], set()
    u = destino
    while u != origen:
        if u in vistos or u not in padres:
            raise RuntimeError('La cadena de predecesores no describe una ruta finita.')
        vistos.add(u)
        u, eid = padres[u]
        ruta.append(u)
        ids.append(eid)
    return tuple(reversed(ruta)), tuple(reversed(ids))


def resultado(m, origen, destino, dist, padres, vistos, **extras):
    ruta, ids = (), ()
    if dist[destino] == -inf:
        texto = (f'Ciclo negativo alcanzable desde {origen} que afecta a {destino}. '
                 'No existe un costo mínimo finito: repetir el ciclo reduce el costo sin límite (−∞).')
    elif dist[destino] == inf:
        texto = f'No existe una ruta de {origen} a {destino}.'
    else:
        ruta, ids = reconstruir(padres, origen, destino)
        texto = 'Ruta de costo mínimo: ' + ' → '.join(map(str, ruta)) + f'. Costo total: {dist[destino]}.'
    if extras.get('ciclo_nodos'):
        texto += ' Ciclo detectado: ' + ' → '.join(map(str, extras['ciclo_nodos'])) + '.'
        if dist[destino] != -inf:
            texto += ' Este ciclo no afecta al destino seleccionado.'
    return Paso(texto, tuple(dist[n] for n in m.nodos), frozenset(vistos), destino if ruta else None,
                ruta=ruta, aristas_ruta=ids, terminado=True, **extras)


def dijkstra(m, origen, destino):
    dist = {n: inf for n in m.nodos}
    dist[origen] = 0
    padres, vistos, pasos = {}, set(), []
    trazas = {origen: Recorrido((origen,), (), 0, "Inicio")}

    def guardar(texto, actual=None, arista=None, recorridos=()):
        pasos.append(Paso(texto, tuple(dist[n] for n in m.nodos), frozenset(vistos), actual, arista, recorridos=recorridos))

    guardar(f'Inicio: d({origen}) = 0; las demás distancias son ∞.', origen)
    pendientes = set(m.nodos)
    while pendientes:
        u = min(pendientes, key=lambda n: (dist[n], n))
        if dist[u] == inf:
            break
        pendientes.remove(u)
        vistos.add(u)
        guardar(f'Fijar nodo {u}: distancia mínima {dist[u]}.', u)
        for v, w, eid in m.vecinos[u]:
            if v not in pendientes:
                continue
            anterior, propuesta = dist[v], dist[u] + w
            candidato = trazas[u].extender(v, eid, w, "Mejora" if propuesta < anterior else "Descartado")
            if propuesta < anterior:
                trazas[v] = candidato
                dist[v], padres[v] = propuesta, (u, eid)
            guardar(f'Examinar {u} → {v}: {dist[u]} + {w} = {propuesta}. '
                    + (f'Mejora: {anterior} → {dist[v]}.' if propuesta < anterior else 'Sin mejora.'), u, eid, (candidato,))
    pasos.append(resultado(m, origen, destino, dist, padres, vistos))
    return pasos


def heuristica_geometrica(m, destino):
    """h(n)=c·distancia(n,B), c=min(peso/longitud) para todas las aristas.

    Cada peso >= c·longitud; la desigualdad triangular demuestra que h es
    admisible y consistente. No usa caminos mínimos precalculados.
    Una arista de peso cero puede reducir c a cero: A* sigue siendo correcto.
    """
    razones = []
    for a, b, w in m.aristas:
        xa, ya = m.posiciones[a]
        xb, yb = m.posiciones[b]
        longitud = hypot(xa-xb, ya-yb)
        if longitud > 0:
            razones.append(w / longitud)
    escala = min(razones, default=0)
    xb, yb = m.posiciones[destino]
    return {n: escala * hypot(x-xb, y-yb) for n, (x, y) in m.posiciones.items()}


def a_estrella(m, origen, destino):
    h = heuristica_geometrica(m, destino)
    g = {n: inf for n in m.nodos}
    g[origen] = 0
    abiertos, cerrados, padres, pasos = {origen}, set(), {}, []
    trazas = {origen: Recorrido((origen,), (), 0, "Inicio")}

    def extras():
        return dict(heuristica=tuple(h[n] for n in m.nodos),
                    estimados=tuple(g[n]+h[n] for n in m.nodos), abiertos=frozenset(abiertos))

    def guardar(texto, actual=None, arista=None, recorridos=()):
        pasos.append(Paso(texto, tuple(g[n] for n in m.nodos), frozenset(cerrados),
                          actual, arista, recorridos=recorridos, **extras()))

    guardar(f'A*: g({origen}) = 0. Elegir el abierto con menor f = g + h.', origen)
    while abiertos:
        u = min(abiertos, key=lambda n: (g[n]+h[n], h[n], n))
        abiertos.remove(u)
        cerrados.add(u)
        guardar(f'Expandir {u}: g={g[u]}, h={h[u]:.3f}, f={g[u]+h[u]:.3f}.', u)
        if u == destino:
            guardar('El destino tiene el menor f abierto: su costo es óptimo.', u)
            break
        for v, w, eid in m.vecinos[u]:
            anterior, propuesta = g[v], g[u]+w
            candidato = trazas[u].extender(v, eid, w, "Mejora" if propuesta < anterior else "Descartado")
            if propuesta < anterior:
                trazas[v] = candidato
                g[v], padres[v] = propuesta, (u, eid)
                cerrados.discard(v)
                abiertos.add(v)
            guardar(f'Examinar {u} → {v}: g candidato={g[u]} + {w} = {propuesta}. '
                    + (f'Mejora; h={h[v]:.3f}, f={g[v]+h[v]:.3f}.' if propuesta < anterior else 'Sin mejora.'), u, eid, (candidato,))
    pasos.append(resultado(m, origen, destino, g, padres, cerrados, **extras()))
    return pasos


def bellman_ford(m, origen, destino):
    dist = {n: inf for n in m.nodos}
    dist[origen] = 0
    padres, vistos, pasos = {}, set(), []
    trazas = {origen: Recorrido((origen,), (), 0, "Inicio")}

    def guardar(texto, actual=None, arista=None, **extra):
        pasos.append(Paso(texto, tuple(dist[n] for n in m.nodos), frozenset(vistos),
                          actual, arista, predecesores=tuple(padres.get(n, (None,))[0] for n in m.nodos), **extra))

    guardar(f'Bellman–Ford: d({origen})=0. Hasta |V|−1={len(m.nodos)-1} rondas y comprobación de ciclos.', origen)
    for ronda in range(1, len(m.nodos)):
        cambio = False
        guardar(f'Ronda {ronda} de relajación.', ronda=ronda)
        for indice_arco, (u, v, w, eid) in enumerate(m.arcos):
            if dist[u] == inf:
                guardar(f'Ronda {ronda}: {u} → {v}. ¿d({v}) > d({u}) + ({w})? '
                        'No se actualiza: el origen del arco todavía es inalcanzable.', u, eid,
                        ronda=ronda, arco_bellman=indice_arco,
                        comparacion_bellman=(u, v, dist[v], dist[u], w, inf, False))
                continue
            base = dist[u]
            anterior, propuesta = dist[v], base+w
            candidato = trazas[u].extender(v, eid, w, "Mejora" if propuesta < anterior else "Descartado")
            vistos.add(u)
            if propuesta < anterior:
                dist[v], padres[v], cambio = propuesta, (u, eid), True
                trazas[v] = candidato
            guardar(f'Ronda {ronda}: {u} → {v}, {base} + ({w}) = {propuesta}. '
                    + (f'Mejora: {anterior} → {dist[v]}.' if propuesta < anterior else 'Sin mejora.'), u, eid, recorridos=(candidato,), ronda=ronda, arco_bellman=indice_arco,
                    comparacion_bellman=(u, v, anterior, base, w, propuesta, propuesta < anterior))
        if not cambio:
            guardar('No hubo mejoras: las distancias han convergido.')
            break
    # Una ronda adicional encuentra mejoras imposibles sin un ciclo negativo.
    semillas, ultimo = set(), None
    guardar('Comprobar ciclos negativos: buscar mejoras después de |V|−1 rondas.')
    for indice_arco, (u, v, w, eid) in enumerate(m.arcos):
        anterior, base = dist[v], dist[u]
        propuesta = base + w
        if base != inf and propuesta < anterior:
            candidato = trazas[u].extender(v, eid, w, "Ciclo negativo")
            dist[v], padres[v] = dist[u]+w, (u, eid)
            trazas[v] = candidato
            semillas.add(v)
            ultimo = v
            guardar(f'Todavía mejora {u} → {v}: hay un ciclo negativo alcanzable.', u, eid, recorridos=(candidato,),
                    fase='comprobacion_ciclos', ronda=len(m.nodos), arco_bellman=indice_arco,
                    comparacion_bellman=(u, v, anterior, base, w, propuesta, True))
        else:
            guardar(f'Comprobación final del arco {u} → {v}: no hay mejora.', u, eid,
                    fase='comprobacion_ciclos', ronda=len(m.nodos), arco_bellman=indice_arco,
                    comparacion_bellman=(u, v, anterior, base, w, propuesta, False))
    ciclo, ciclo_ids = (), ()
    if ultimo is not None:
        u = ultimo
        for _ in m.nodos:
            u = padres[u][0]
        inicio, nodos_ciclo, ids_ciclo = u, [u], []
        while True:
            u, eid = padres[u]
            nodos_ciclo.append(u)
            ids_ciclo.append(eid)
            if u == inicio:
                break
        ciclo, ciclo_ids = tuple(reversed(nodos_ciclo)), tuple(reversed(ids_ciclo))
    # Sólo los nodos alcanzables desde un ciclo quedan sin mínimo finito.
    afectados, frontera = set(semillas), list(semillas)
    while frontera:
        u = frontera.pop()
        for v, _, _ in m.vecinos[u]:
            if v not in afectados:
                afectados.add(v)
                frontera.append(v)
    for u in afectados:
        dist[u] = -inf
    pasos.append(resultado(m, origen, destino, dist, padres, vistos,
                          afectados=frozenset(afectados), ciclo_nodos=ciclo, ciclo_aristas=ciclo_ids,
                          predecesores=tuple(padres.get(n, (None,))[0] for n in m.nodos), fase='final'))
    return pasos


def floyd_warshall(m, origen, destino):
    n = len(m.nodos)
    d = [[inf] * n for _ in range(n)]
    siguiente = [[None] * n for _ in range(n)]
    primera_arista = [[None] * n for _ in range(n)]
    trazas = [[None] * n for _ in range(n)]
    marcadores = [[m.nodos[j] for j in range(n)] for _ in range(n)]
    iniciales = []
    for i in range(n):
        d[i][i] = 0
        trazas[i][i] = Recorrido((m.nodos[i],), (), 0, 'Inicial')
    for a, b, w, eid in m.arcos:
        i, j = m.indice[a], m.indice[b]
        directo = Recorrido((a, b), (eid,), w, 'Inicial')
        iniciales.append(directo)
        if w < d[i][j]:
            trazas[i][j] = directo
            d[i][j], siguiente[i][j], primera_arista[i][j] = w, j, eid
    s, t = m.indice[origen], m.indice[destino]
    pasos, vistos = [], frozenset()
    # Matrices persistentes: sin cambios se comparte la misma instantánea;
    # una mejora sólo copia su fila y el contenedor de filas.
    matriz = tuple(tuple(fila) for fila in d)
    matriz_recorridos = tuple(tuple(fila) for fila in marcadores)

    def guardar(texto, actual=None, candidatos=(), **extra):
        pasos.append(Paso(texto, matriz[s], vistos, actual, matriz=matriz,
                          matriz_recorridos=matriz_recorridos, candidatos=candidatos, **extra))

    guardar('Inicializar distancias y recorridos. Diagonal 0; ∞ significa sin conexión directa.',
            fase='inicial', recorridos=tuple(iniciales))
    for k in range(n):
        guardar(f'Iteración {k+1}: usar {m.nodos[k]} como intermediario k.', m.nodos[k],
                indices_floyd=(k,), fase='intermediario')
        for i in range(n):
            for j in range(n):
                anterior, izquierda, derecha = d[i][j], d[i][k], d[k][j]
                propuesta = izquierda + derecha
                mejora = propuesta < anterior
                registrados = ()
                if mejora:
                    izq, der = trazas[i][k], trazas[k][j]
                    candidato = Recorrido(izq.nodos + der.nodos[1:], izq.aristas + der.aristas, propuesta, 'Mejora')
                    registrados = (candidato,)
                    trazas[i][j] = candidato
                    d[i][j] = propuesta
                    marcadores[i][j] = m.nodos[k]
                    siguiente[i][j] = siguiente[i][k]
                    primera_arista[i][j] = primera_arista[i][k]
                    matriz = matriz[:i] + (tuple(d[i]),) + matriz[i+1:]
                    matriz_recorridos = matriz_recorridos[:i] + (tuple(marcadores[i]),) + matriz_recorridos[i+1:]
                guardar(f'k={m.nodos[k]}, fila={m.nodos[i]}, columna={m.nodos[j]}: '
                        f'min({anterior}, {izquierda} + {derecha}) = {d[i][j]}. '
                        + ('Actualizar distancia y recorrido.' if mejora else 'Conservar el valor.'),
                        m.nodos[k], (m.nodos[i], m.nodos[j]), fase='comparacion',
                        indices_floyd=(k, i, j), calculo_floyd=(anterior, izquierda, derecha, propuesta, mejora),
                        recorridos=registrados)
        vistos = vistos | {m.nodos[k]}
        guardar(f'Iteración {k+1} completada: se revisaron {n*n} celdas con k={m.nodos[k]}.',
                m.nodos[k], indices_floyd=(k,), fase='fin_iteracion')
    ruta, ids = [], []
    if d[s][t] != inf:
        ruta, u = [origen], s
        while u != t:
            ids.append(primera_arista[u][t])
            u = siguiente[u][t]
            ruta.append(m.nodos[u])
    guardar(('Ruta de costo mínimo: ' + ' → '.join(map(str, ruta)) + f'. Costo total: {d[s][t]}.'
             if ruta else 'No existe una ruta entre los nodos seleccionados.'), destino,
            ruta=tuple(ruta), aristas_ruta=tuple(ids), terminado=True, fase='final')
    return pasos


def indexar_recorridos(pasos):
    """Un historial de evaluaciones; los prefijos permiten avanzar/retroceder.

    Cada elemento conserva el paso y su recorrido, incluso si otra ronda
    vuelve a evaluar exactamente el mismo camino.
    """
    historial, cantidades, mejoras = [], [], []
    total_mejoras = 0
    for indice, paso in enumerate(pasos):
        for recorrido in paso.recorridos:
            historial.append((indice, recorrido))
            total_mejoras += recorrido.estado == 'Mejora'
        cantidades.append(len(historial))
        mejoras.append(total_mejoras)
    return historial, cantidades, mejoras
