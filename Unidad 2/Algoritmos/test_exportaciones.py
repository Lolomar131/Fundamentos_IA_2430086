"""Capturas completas, orden del PowerPoint y cancelación sin archivos rotos."""
import json
from pathlib import Path
import tempfile
import threading
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from PIL import Image
from algoritmos import Modelo, ejecutar
from captura_imagen import MatrizExportable
from exportacion_capturas import SECCIONES, exportar_capturas, leer_capturas, preparar_historiales
from exportacion_presentacion import crear_presentacion, P, A, R, CT
from exportacion_capturas import ExportacionCancelada


class PruebasExportaciones(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporal=tempfile.TemporaryDirectory()
        cls.base=Path(cls.temporal.name)
        m=Modelo(nodos={'1':(180,140),'2':(740,440),'3':(1360,800)},
                 aristas=[(1,2,3),(2,3,2),(1,3,9)])
        cls.historiales=[(nombre,carpeta,m,1,3,ejecutar(m,nombre,1,3))
                         for nombre,carpeta in SECCIONES]
        cls.lote=exportar_capturas('.',cls.base,1,3,historiales=cls.historiales)
        cls.ppt=crear_presentacion(cls.lote,cls.base/'todos.pptx')

    @classmethod
    def tearDownClass(cls):
        cls.temporal.cleanup()

    def test_un_png_por_cada_paso_y_carpeta(self):
        datos,secciones=leer_capturas(self.lote)
        self.assertTrue(datos['completo'])
        self.assertEqual(len(secciones),4)
        for (nombre,carpeta,_,_,_,pasos),(meta,imagenes) in zip(self.historiales,secciones):
            self.assertEqual(meta['nombre'],nombre)
            self.assertEqual(meta['guardadas'],len(pasos))
            self.assertEqual([p.name for p in imagenes],
                             [f'paso_{i+1:05d}.png' for i in range(len(pasos))])
            registros=[json.loads(l) for l in (self.lote/carpeta/'pasos.jsonl').read_text().splitlines()]
            self.assertEqual(len(registros),len(pasos))
            for p,registro in zip(pasos,registros):
                self.assertEqual(registro['texto'],p.texto)
                self.assertEqual(registro['indices_floyd'],list(p.indices_floyd))
            self.assertEqual(meta['incluye_matrices'],nombre=='Floyd–Warshall')
            for archivo in (imagenes[0],imagenes[-1]):
                with Image.open(archivo) as im:
                    self.assertEqual(im.size,(1920,1080))
                    im.verify()
        self.assertFalse(list(self.lote.rglob('*.tmp')))

    def test_presentacion_incluye_todas_las_imagenes_y_portadas(self):
        _,secciones=leer_capturas(self.lote)
        esperadas=sum(len(imgs)+1 for _,imgs in secciones)
        with ZipFile(self.ppt) as ppt:
            self.assertIsNone(ppt.testzip())
            tipos=ppt.read('[Content_Types].xml').decode('utf-8')
            self.assertIn(f'<Types xmlns="{CT}"',tipos)
            self.assertIn('<Override ',tipos)
            principal=ET.fromstring(ppt.read('ppt/presentation.xml'))
            ids=principal.find(f'{{{P}}}sldIdLst')
            self.assertEqual(len(ids),esperadas)
            n=0
            for meta,imagenes in secciones:
                n+=1
                portada=ET.fromstring(ppt.read(f'ppt/slides/slide{n}.xml'))
                textos=[t.text for t in portada.iter(f'{{{A}}}t')]
                self.assertIn(meta['nombre'],textos)
                self.assertNotIn('ALGORITMO',textos)
                self.assertIn(f'Origen A: 1. Destino B: 3. Capturas: {len(imagenes)}.',textos)
                self.assertIsNone(portada.find(f'.//{{{P}}}pic'))
                for imagen in imagenes:
                    n+=1
                    slide=ET.fromstring(ppt.read(f'ppt/slides/slide{n}.xml'))
                    rid=slide.find(f'.//{{{A}}}blip').get(f'{{{R}}}embed')
                    rels=ET.fromstring(ppt.read(f'ppt/slides/_rels/slide{n}.xml.rels'))
                    destino=next(r.get('Target') for r in rels if r.get('Id')==rid)
                    self.assertEqual(ppt.read('ppt/'+destino.removeprefix('../')),imagen.read_bytes())
            self.assertEqual(n,esperadas)
            self.assertEqual(len([p for p in ppt.namelist() if p.startswith('ppt/media/')]),
                             esperadas-len(secciones))

    def test_cancelar_conserva_lote_parcial_utilizable(self):
        evento=threading.Event()
        def progreso(p):
            if p['actual']==2: evento.set()
        lote=exportar_capturas('.',self.base,1,3,progreso,evento,historiales=self.historiales)
        datos,secciones=leer_capturas(lote)
        self.assertFalse(datos['completo'])
        self.assertTrue(datos['cancelado'])
        self.assertEqual(len(secciones),1)
        self.assertEqual(len(secciones[0][1]),2)
        self.assertEqual(datos['secciones'][0]['guardadas'],2)
        self.assertFalse(list(lote.rglob('*.tmp')))
        parcial=crear_presentacion(lote,self.base/'parcial.pptx')
        with ZipFile(parcial) as z:
            self.assertEqual(len(ET.fromstring(z.read('ppt/presentation.xml')).find(f'{{{P}}}sldIdLst')),3)

    def test_cancelar_presentacion_preserva_archivo_anterior(self):
        destino=self.base/'no_reemplazar.pptx'
        destino.write_bytes(b'contenido anterior')
        archivos=set(self.base.iterdir())
        evento=threading.Event()
        def progreso(p):
            if p['actual']==2: evento.set()
        with self.assertRaises(ExportacionCancelada):
            crear_presentacion(self.lote,destino,progreso=progreso,cancelar=evento)
        self.assertEqual(destino.read_bytes(),b'contenido anterior')
        self.assertEqual(set(self.base.iterdir()),archivos)

    def test_orden_numerico_y_rechazo_de_imagen_fuera_de_carpeta(self):
        with tempfile.TemporaryDirectory() as tmp:
            carpeta=Path(tmp)
            nombre,subcarpeta=SECCIONES[0]
            ruta=carpeta/subcarpeta;ruta.mkdir()
            (carpeta/'capturas.json').write_text(json.dumps({'secciones':[{'nombre':nombre,'carpeta':subcarpeta}]}))
            for n in (10,2,100000):
                (ruta/f'paso_{n}.png').write_bytes(b'prueba de orden')
            _,secciones=leer_capturas(carpeta)
            self.assertEqual([p.stem for p in secciones[0][1]],['paso_2','paso_10','paso_100000'])
            (ruta/'paso_1.png').symlink_to(self.lote/SECCIONES[0][1]/'paso_00001.png')
            with self.assertRaises(ValueError): leer_capturas(carpeta)

    def test_matriz_resalta_celda_y_restauracion_de_valores(self):
        cache=MatrizExportable([1,2,3])
        inicial=((0,3,9),(3,0,2),(9,2,0))
        actual=((0,3,5),(3,0,2),(5,2,0))
        a=cache.imagen(inicial,())
        b=cache.imagen(actual,(1,0,2))
        self.assertEqual(b.size,(112,52))
        self.assertEqual(b.getpixel((3*28+2,13+2)),(180,83,9))
        c=cache.imagen(inicial,())
        self.assertEqual(a.tobytes(),c.tobytes())
        self.assertNotEqual(a.tobytes(),b.tobytes())

    def test_escenarios_reales_conservan_negativos_y_todos_los_pasos(self):
        base=Path(__file__).parent
        historiales=preparar_historiales(base,666,70)
        self.assertEqual(len(historiales),4)
        for nombre,_,m,a,_,pasos in historiales:
            if nombre=='Bellman–Ford':
                self.assertEqual(a,666)
                self.assertTrue(m.dirigido)
                self.assertEqual(sum(w<0 for _,_,w in m.aristas),8)
            else:
                self.assertEqual(a,66)
                self.assertFalse(m.dirigido)
                self.assertTrue(all(w>=0 for _,_,w in m.aristas))
            if nombre=='Floyd–Warshall':
                self.assertEqual(sum(len(p.indices_floyd)==3 for p in pasos),30**3)
                self.assertEqual(len(pasos),27062)


if __name__=='__main__':
    unittest.main()
