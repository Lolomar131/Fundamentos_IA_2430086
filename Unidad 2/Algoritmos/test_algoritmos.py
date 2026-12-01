"""Validación de rutas y estados con unittest; no usa algoritmos de igraph."""
import unittest
from math import inf
from pathlib import Path
from algoritmos import Modelo, ejecutar, NOMBRES, heuristica_geometrica, indexar_recorridos


class Pruebas(unittest.TestCase):
    def modelo(self, nodos, aristas):
        return Modelo(nodos={str(n): (i * 100, 0) for i, n in enumerate(nodos)}, aristas=aristas)

    def comprobar_ruta(self, m, resultado, origen, destino):
        self.assertEqual(resultado.ruta[0], origen)
        self.assertEqual(resultado.ruta[-1], destino)
        self.assertEqual(len(resultado.aristas_ruta), len(resultado.ruta) - 1)
        costo = 0
        for a, b, eid in zip(resultado.ruta, resultado.ruta[1:], resultado.aristas_ruta):
            u, v, w = m.aristas[eid]
            self.assertEqual({a, b}, {u, v})
            if m.dirigido:
                self.assertEqual((a, b), (u, v))
            costo += w
        self.assertEqual(costo, resultado.distancias[m.indice[destino]])

    def test_paralelas_y_ruta_optima(self):
        m = self.modelo([0, 1, 2, 3], [(0, 1, 10), (0, 1, 2), (1, 2, 3), (0, 2, 9), (2, 3, 1)])
        for alg in NOMBRES:
            with self.subTest(alg=alg):
                pasos = ejecutar(m, alg, 0, 3)
                self.assertEqual(pasos[-1].distancias[m.indice[3]], 6)
                self.assertEqual(pasos[-1].ruta, (0, 1, 2, 3))
                self.assertIn(1, pasos[-1].aristas_ruta)
                self.comprobar_ruta(m, pasos[-1], 0, 3)
                self.assertEqual(pasos[0].distancias[m.indice[3]], inf)

    def test_mismo_origen_y_desconectado(self):
        m = self.modelo([1, 2, 3], [(1, 2, 4)])
        for alg in NOMBRES:
            self.assertEqual(ejecutar(m, alg, 1, 1)[-1].ruta, (1,))
            p = ejecutar(m, alg, 1, 3)[-1]
            self.assertEqual(p.distancias[m.indice[3]], inf)
            self.assertEqual(p.ruta, ())

    def test_pesos_cero(self):
        m = self.modelo([0, 1, 2], [(0, 1, 0), (1, 2, 0), (0, 2, 1)])
        for alg in NOMBRES:
            p = ejecutar(m, alg, 0, 2)[-1]
            self.assertEqual(p.distancias[2], 0)
            self.comprobar_ruta(m, p, 0, 2)

    def test_imagen_todos_los_origenes(self):
        m = Modelo(Path(__file__).parent / 'grafo.json')
        self.assertEqual(m.grafo.vcount(), 30)
        self.assertEqual(m.grafo.ecount(), 63)
        self.assertEqual([w for a, b, w in m.aristas if {a, b} == {12, 16}], [16, 3])
        matriz_floyd = ejecutar(m, 'Floyd–Warshall', 29, 70)[-1].matriz
        for origen in m.nodos:
            dijkstra = ejecutar(m, 'Dijkstra', origen, 70)[-1]
            bellman = ejecutar(m, 'Bellman–Ford', origen, 70)[-1]
            self.assertEqual(dijkstra.distancias, bellman.distancias)
            self.assertEqual(dijkstra.distancias, matriz_floyd[m.indice[origen]])
            for p in (dijkstra, bellman):
                self.comprobar_ruta(m, p, origen, 70)

    def test_rutas_segun_imagen_corregida(self):
        m = Modelo(Path(__file__).parent / 'grafo.json')
        for alg in NOMBRES:
            p = ejecutar(m, alg, 29, 70)[-1]
            self.assertEqual(p.distancias[m.indice[70]], 31)
            self.assertEqual(p.ruta, (29, 21, 11, 10, 1, 2, 17, 70))
            self.comprobar_ruta(m, p, 29, 70)
            # La ruta directa 69–70 de peso 8 es mejor que 69–17–70 (10).
            self.assertEqual(ejecutar(m, alg, 69, 70)[-1].distancias[m.indice[70]], 8)
            # La arista 10–27 (9) empata con 10–4–27 (6+3).
            self.assertEqual(ejecutar(m, alg, 10, 27)[-1].distancias[m.indice[27]], 9)
            self.assertEqual(ejecutar(m, alg, 3, 2)[-1].distancias[m.indice[2]], 9)

    def test_a_estrella_todos_los_pares_y_heuristica(self):
        m = Modelo(Path(__file__).parent / 'grafo.json')
        for destino in m.nodos:
            h = heuristica_geometrica(m, destino)
            self.assertEqual(h[destino], 0)
            exactas = ejecutar(m, 'Dijkstra', destino, destino)[-1].distancias
            for n in m.nodos:
                self.assertGreaterEqual(h[n], 0)
                self.assertLessEqual(h[n], exactas[m.indice[n]] + 1e-9)
            for u, v, w, _ in m.arcos:
                self.assertLessEqual(h[u], w+h[v]+1e-9)
            for origen in m.nodos:
                pasos = ejecutar(m, 'A*', origen, destino)
                p = pasos[-1]
                self.assertEqual(p.distancias[m.indice[destino]], exactas[m.indice[origen]])
                self.comprobar_ruta(m, p, origen, destino)
                self.assertEqual(pasos[0].distancias[m.indice[origen]], 0)
                self.assertEqual(pasos[0].abiertos, frozenset({origen}))
                self.assertEqual(len(p.heuristica), 30)

    def test_bellman_peso_negativo_dirigido_sin_ciclo(self):
        m = Modelo(nodos={'0': (0, 0), '1': (1, 0), '2': (2, 0)},
                   aristas=[(0, 1, 3), (1, 2, -5), (0, 2, 9)], dirigido=True)
        p = ejecutar(m, 'Bellman–Ford', 0, 2)[-1]
        self.assertEqual(p.distancias[2], -2)
        self.assertEqual(p.ruta, (0, 1, 2))
        self.assertFalse(p.afectados)
        self.comprobar_ruta(m, p, 0, 2)

    def test_bellman_ciclo_alcanzable_y_testigo(self):
        m = self.modelo([0, 1, 2], [(0, 1, 3), (1, 2, -5)])
        for destino in m.nodos:
            p = ejecutar(m, 'Bellman–Ford', 0, destino)[-1]
            self.assertEqual(p.distancias, (-inf, -inf, -inf))
            self.assertEqual(p.ruta, ())
            self.assertEqual(p.afectados, frozenset(m.nodos))
            self.assertEqual(p.ciclo_nodos[0], p.ciclo_nodos[-1])
            self.assertLess(sum(m.aristas[e][2] for e in p.ciclo_aristas), 0)
            for a, b, eid in zip(p.ciclo_nodos, p.ciclo_nodos[1:], p.ciclo_aristas):
                self.assertEqual({a, b}, set(m.aristas[eid][:2]))

    def test_bellman_ciclo_inaccesible(self):
        m = self.modelo([0, 1, 2, 3], [(0, 1, 4), (2, 3, -7)])
        p = ejecutar(m, 'Bellman–Ford', 0, 1)[-1]
        self.assertEqual(p.distancias, (0, 4, inf, inf))
        self.assertFalse(p.afectados)
        self.assertFalse(p.ciclo_nodos)
        self.comprobar_ruta(m, p, 0, 1)

    def test_bellman_ciclo_no_afecta_destino(self):
        m = Modelo(nodos={str(n): (n, 0) for n in range(4)}, dirigido=True,
                   aristas=[(0, 1, 1), (1, 2, -3), (2, 1, 1), (0, 3, 5)])
        p = ejecutar(m, 'Bellman–Ford', 0, 3)[-1]
        self.assertEqual(p.distancias, (0, -inf, -inf, 5))
        self.assertEqual(p.afectados, frozenset({1, 2}))
        self.assertEqual(p.ruta, (0, 3))
        self.assertLess(sum(m.aristas[e][2] for e in p.ciclo_aristas), 0)
        self.comprobar_ruta(m, p, 0, 3)

    def test_escenario_negativo_de_la_imagen(self):
        archivo = Path(__file__).parent / 'grafo.json'
        positivo, negativo = Modelo(archivo), Modelo(archivo, pesos_negativos=True)
        self.assertEqual([(a, b) for a, b, _ in positivo.aristas], [(a, b) for a, b, _ in negativo.aristas])
        esperados = {frozenset((21,11)): -2, frozenset((24,11)): -7,
                     frozenset((6,9)): -7, frozenset((9,10)): -3,
                     frozenset((3,69)): -6, frozenset((5,20)): -2,
                     frozenset((23,16)): -11, frozenset((66,13)): -777}
        self.assertEqual({frozenset((a,b)): w for a,b,w in negativo.aristas if w < 0}, esperados)
        for origen in (29, 70, 66):
            p = ejecutar(negativo, 'Bellman–Ford', origen, 70)[-1]
            self.assertEqual(p.afectados, frozenset(negativo.nodos))
            self.assertTrue(all(d == -inf for d in p.distancias))
            self.assertFalse(p.ruta)
        for alg in ('Dijkstra', 'A*', 'Floyd–Warshall'):
            with self.assertRaises(ValueError):
                ejecutar(negativo, alg, 29, 70)

    def test_bellman_nueva_imagen_dirigida(self):
        m = Modelo(Path(__file__).parent / 'grafo_bellman.json')
        self.assertTrue(m.dirigido)
        self.assertEqual(len(m.nodos), 30)
        self.assertIn(666, m.nodos)
        self.assertNotIn(66, m.nodos)
        self.assertEqual(len(m.aristas), 63)
        self.assertEqual(len(m.arcos), 63)
        historico = Modelo(Path(__file__).parent / 'grafo.json', pesos_negativos=True)
        def sin_direccion(aristas):
            return sorted((tuple(sorted(66 if x == 666 else x for x in (u, v))), w)
                          for u, v, w in aristas)
        self.assertEqual(sin_direccion(m.aristas), sin_direccion(historico.aristas))
        self.assertEqual({(u, v): w for u, v, w in m.aristas if w < 0},
                         {(11,21):-2, (11,24):-7, (6,9):-7, (9,10):-3,
                          (3,69):-6, (5,20):-2, (23,16):-11, (666,13):-777})
        for arco in [(21,29,3), (24,21,2), (6,7,10), (1,7,20), (15,6,3),
                     (0,15,8), (1,0,2), (13,12,9), (17,2,5), (23,2,3),
                     (69,5,3), (70,69,8), (17,69,4)]:
            self.assertIn(arco, m.aristas)
        self.assertEqual([w for a, b, w in m.aristas if (a,b)==(12,16)], [16,3])
        p = ejecutar(m, 'Bellman–Ford', 29, 70)[-1]
        self.assertEqual(p.ruta, (29,7,14,4,18,666,13,16,17,70))
        self.assertEqual(p.distancias[m.indice[70]], -734)
        self.comprobar_ruta(m, p, 29, 70)
        p = ejecutar(m, 'Bellman–Ford', 70, 29)[-1]
        self.assertFalse(p.ruta)
        self.assertEqual(p.distancias[m.indice[29]], inf)
        self.assertFalse(p.afectados)

    def test_bellman_dirigido_todos_los_origenes_sin_ciclos_negativos(self):
        m = Modelo(Path(__file__).parent / 'grafo_bellman.json')
        # Oráculo independiente de distancias: recurrencia matricial,
        # sin llamar a funciones de búsqueda de igraph.
        n = len(m.nodos)
        dist = [[0 if i == j else inf for j in range(n)] for i in range(n)]
        for u, v, w in m.aristas:
            i, j = m.indice[u], m.indice[v]
            dist[i][j] = min(dist[i][j], w)
        for k in range(n):
            for i in range(n):
                for j in range(n):
                    dist[i][j] = min(dist[i][j], dist[i][k]+dist[k][j])
        self.assertTrue(all(dist[i][i] == 0 for i in range(n)))
        for origen in m.nodos:
            p = ejecutar(m, 'Bellman–Ford', origen, 70)[-1]
            self.assertEqual(p.distancias, tuple(dist[m.indice[origen]]))
            self.assertFalse(p.afectados)
            self.assertFalse(p.ciclo_nodos)
            self.assertNotIn(-inf, p.distancias)
            if p.ruta:
                self.comprobar_ruta(m, p, origen, 70)

    def test_recorridos_costos_aristas_y_prefijos(self):
        archivo = Path(__file__).parent / 'grafo.json'
        for nombre in NOMBRES:
            m = Modelo(archivo.with_name('grafo_bellman.json') if nombre == 'Bellman–Ford' else archivo)
            pasos = ejecutar(m, nombre, 29, 70)
            historial, cantidades, mejoras = indexar_recorridos(pasos)
            self.assertEqual(len(cantidades), len(pasos))
            self.assertEqual(cantidades[-1], len(historial))
            self.assertEqual(cantidades, sorted(cantidades))
            self.assertEqual(mejoras, sorted(mejoras))
            for paso, r in historial:
                self.assertEqual(len(r.nodos), len(r.aristas)+1)
                self.assertEqual(sum(m.aristas[e][2] for e in r.aristas), r.costo)
                for a, b, eid in zip(r.nodos, r.nodos[1:], r.aristas):
                    self.assertEqual({a, b}, set(m.aristas[eid][:2]))
                    if m.dirigido:
                        self.assertEqual((a, b), m.aristas[eid][:2])
                if nombre != 'Floyd–Warshall':
                    self.assertEqual(r.nodos[0], 29)
                    if r.estado in ('Mejora', 'Ciclo negativo'):
                        self.assertEqual(r.costo, pasos[paso].distancias[m.indice[r.nodos[-1]]])
            for indice in (0, len(pasos)//2, len(pasos)-1):
                visibles = historial[:cantidades[indice]]
                self.assertTrue(all(paso <= indice for paso, _ in visibles))
                self.assertTrue(all(paso > indice for paso, _ in historial[cantidades[indice]:]))
                self.assertEqual(mejoras[indice], sum(r.estado == 'Mejora' for _,r in visibles))

    def test_recorridos_paralelos_se_distinguen(self):
        m = self.modelo([0, 1, 2], [(0, 1, 10), (0, 1, 2), (1, 2, 3)])
        for nombre in NOMBRES:
            h, _, _ = indexar_recorridos(ejecutar(m, nombre, 0, 2))
            entre_cero_y_uno = [r for _,r in h if r.nodos == (0, 1)]
            self.assertTrue(any(r.aristas == (0,) and r.costo == 10 for r in entre_cero_y_uno))
            self.assertTrue(any(r.aristas == (1,) and r.costo == 2 for r in entre_cero_y_uno))

    def test_recorridos_con_arcos_dirigidos(self):
        m = Modelo(nodos={str(n): (n, 0) for n in range(3)}, dirigido=True,
                   aristas=[(0, 1, 3), (1, 2, 4), (0, 2, 9)])
        for nombre in NOMBRES:
            h, _, _ = indexar_recorridos(ejecutar(m, nombre, 0, 2))
            for _,r in h:
                for a,b,eid in zip(r.nodos,r.nodos[1:],r.aristas):
                    self.assertEqual((a,b), m.aristas[eid][:2])

    def test_floyd_recorrido_completo_y_matrices(self):
        m = self.modelo([0, 1, 2], [(0, 1, 2), (1, 2, 3)])
        pasos = ejecutar(m, 'Floyd–Warshall', 0, 2)
        comparaciones = [p for p in pasos if p.fase == 'comparacion']
        self.assertEqual([p.indices_floyd for p in comparaciones],
                         [(k,i,j) for k in range(3) for i in range(3) for j in range(3)])
        self.assertEqual(len([p for p in pasos if p.fase == 'fin_iteracion']), 3)
        anterior = pasos[0]
        for p in pasos[1:]:
            if p.fase == 'comparacion':
                k,i,j=p.indices_floyd
                antes,izq,der,candidato,mejora=p.calculo_floyd
                self.assertEqual(antes,anterior.matriz[i][j])
                self.assertEqual(izq,anterior.matriz[i][k])
                self.assertEqual(der,anterior.matriz[k][j])
                self.assertEqual(p.matriz[i][j],min(antes,izq+der))
                self.assertEqual(p.matriz_recorridos[i][j],m.nodos[k] if mejora else anterior.matriz_recorridos[i][j])
                if not mejora:
                    self.assertIs(p.matriz,anterior.matriz)
            anterior=p
        self.assertEqual(pasos[0].matriz[0][2],inf)
        self.assertEqual(pasos[-1].matriz[0][2],5)
        self.assertEqual(pasos[-1].matriz_recorridos[0][2],1)

    def test_bellman_ejemplo_pdf_y_predecesores(self):
        m=Modelo(nodos={str(n):(n,0) for n in range(5)},dirigido=True,
                 aristas=[(0,1,5),(0,2,8),(0,3,-4),(1,0,-2),(2,1,-3),
                          (2,3,9),(3,1,7),(3,4,2),(4,0,6),(4,2,7)])
        pasos=ejecutar(m,'Bellman–Ford',4,3)
        self.assertEqual(pasos[-1].distancias,(2,4,7,-2,0))
        self.assertEqual(pasos[-1].predecesores,(1,2,4,0,None))
        ronda1=[p for p in pasos if p.ronda==1 and p.arco_bellman is not None]
        self.assertEqual([p.arco_bellman for p in ronda1],list(range(10)))
        self.assertTrue(all(p.distancias[0]==inf for p in ronda1[:8]))
        self.assertEqual(ronda1[8].predecesores[0],4)

    def test_exportacion_matrices_xlsx(self):
        from tempfile import TemporaryDirectory
        from zipfile import ZipFile
        from xml.etree import ElementTree as ET
        from exportacion_excel import exportar_floyd, columna
        m=self.modelo([0,1,2],[(0,1,2),(1,2,3)])
        pasos=ejecutar(m,'Floyd–Warshall',0,2)
        ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
        with TemporaryDirectory() as tmp:
            archivo=Path(tmp)/'prueba.xlsx'
            exportar_floyd(archivo,m,pasos,len(pasos)-1,0,2)
            with ZipFile(archivo) as z:
                wb=ET.fromstring(z.read('xl/workbook.xml'))
                self.assertEqual([x.attrib['name'] for x in wb.findall('s:sheets/s:sheet',ns)],['Paso actual','Iteraciones'])
                raiz=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
                celdas={c.attrib['r']:c for c in raiz.findall('s:sheetData/s:row/s:c',ns)}
                self.assertEqual(celdas['D10'].find('s:v',ns).text,'5')
                self.assertEqual(celdas['B10'].find('s:is/s:t',ns).text,'null')
                self.assertEqual(celdas['I10'].find('s:v',ns).text,'1')
            self.assertEqual(columna(63),'BK')

    def test_rechaza_seleccion_invalida(self):
        m = self.modelo([1, 2], [(1, 2, 3)])
        with self.assertRaises(ValueError):
            ejecutar(m, 'Dijkstra', 99, 2)
        for nombre in ('Desconocido', 'BFS', 'DFS'):
            with self.assertRaises(ValueError):
                ejecutar(m, nombre, 1, 2)


if __name__ == '__main__':
    unittest.main()
