import json
import math
from pathlib import Path
import tempfile
import unittest
from motor import AlgoritmoGenetico, Parametros, FUNCIONES, bin_dec, decod


class PruebasMotor(unittest.TestCase):
    def test_decodificacion_extremos_y_precision(self):
        self.assertEqual(bin_dec((1,0,1)),5)
        self.assertEqual(decod((0,0,0),-3,7),-3)
        self.assertEqual(decod((1,1,1),-3,7),7)
        for intervalo,tol in [((0,32),.0001),((-250,250),.01),((0,1),3)]:
            m = AlgoritmoGenetico(lambda x:x[0],Parametros((intervalo,),tol))
            self.assertLessEqual((intervalo[1]-intervalo[0])/((1<<m.lcrom[0])-1),tol)

    def test_ruleta_con_negativos_cero_e_iguales(self):
        for modo in ("min","max"):
            for funcion in (lambda x:0,lambda x:-5,lambda x:x[0]-2):
                m = AlgoritmoGenetico(funcion,Parametros(((0,1),),poblacion=12,generaciones=5,modo=modo))
                m.ejecutar()
                pesos = m.revisar_adaptacion(m.historial[0].individuos)
                self.assertTrue(all(p>0 for p in pesos))
                mejores = [g.mejor for g in m.historial]
                for a,b in zip(mejores,mejores[1:]):
                    self.assertTrue(b<=a if modo=="min" else b>=a)

    def test_historial_inmutable_y_parentesco(self):
        m = AlgoritmoGenetico(lambda x:sum(x),Parametros(((0,1),(0,2)),poblacion=13,generaciones=8,mutacion=1))
        inicial = m.iniciar()
        genes = [i.genes for i in inicial.individuos]
        m.ejecutar()
        self.assertEqual(genes,[i.genes for i in inicial.individuos])
        for anterior,actual in zip(m.historial,m.historial[1:]):
            self.assertEqual(len(actual.individuos),13)
            ids = {i.id for i in anterior.individuos}
            self.assertIn(anterior.mejor_id,{i.id for i in actual.individuos})
            for i in actual.individuos:
                if i.id not in ids:
                    self.assertTrue(set(i.padres)<=ids)
                for x,(a,b) in zip(i.x,m.parametros.intervalos):
                    self.assertTrue(a<=x<=b)

    def test_sin_elite_y_cromosoma_un_bit(self):
        m = AlgoritmoGenetico(lambda x:x[0],Parametros(((0,1),),tolerancia=2,poblacion=7,generaciones=4,
                                                       cruce=1,mutacion=1,elitismo=0))
        m.ejecutar()
        self.assertEqual(m.lcrom,[1])
        for a,b in zip(m.historial,m.historial[1:]):
            self.assertFalse({i.id for i in a.individuos}&{i.id for i in b.individuos})

    def test_semilla_reproducible(self):
        p = Parametros(generaciones=10)
        f = FUNCIONES["max_ackley"].calcular
        self.assertEqual(AlgoritmoGenetico(f,p).ejecutar(),AlgoritmoGenetico(f,p).ejecutar())

    def test_referencias_apendice(self):
        self.assertAlmostEqual(FUNCIONES["max_ackley"].calcular((31.5005,)),22.3136,delta=.0001)
        self.assertAlmostEqual(FUNCIONES["min_abs"].calcular((203.814,)),-201.843,places=3)
        self.assertAlmostEqual(FUNCIONES["min_multi"].calcular((65.54785,)*3),-3*63.63498,places=4)
        self.assertEqual(FUNCIONES["max_schaffer2"].calcular((0,0)),1)
        self.assertEqual(FUNCIONES["min_rastrigin"].calcular((0,0,0)),0)

    def test_convergencia_tres_variantes(self):
        for clave,n,umbral in [("max_ackley",1,22.25),("min_abs",1,-201.7),("min_multi",3,-190.5)]:
            f = FUNCIONES[clave]
            p = Parametros((f.intervalo,)*n,poblacion=120,generaciones=160,mutacion=.01,modo=f.modo)
            fin = AlgoritmoGenetico(f.calcular,p).ejecutar()[-1]
            self.assertTrue(fin.mejor>=umbral if f.modo=="max" else fin.mejor<=umbral,(clave,fin.mejor))

    def test_exportacion(self):
        m = AlgoritmoGenetico(lambda x:x[0],Parametros(generaciones=2,poblacion=5))
        m.ejecutar()
        with tempfile.TemporaryDirectory() as carpeta:
            m.exportar(carpeta)
            d = json.loads((Path(carpeta)/"historial.json").read_text())
            self.assertEqual(len(d["generaciones"]),3)
            self.assertEqual(len((Path(carpeta)/"individuos.csv").read_text().splitlines()),16)

    def test_parametros_y_dominios_invalidos(self):
        for p in (Parametros(tolerancia=0),Parametros(poblacion=1),Parametros(cruce=2),
                  Parametros(intervalos=((1,0),)),Parametros(mutacion=math.nan)):
            with self.assertRaises(ValueError):
                AlgoritmoGenetico(lambda x:x[0],p)
        with self.assertRaises(ValueError):
            AlgoritmoGenetico(lambda x:math.inf,Parametros()).iniciar()


if __name__ == "__main__":
    unittest.main()
