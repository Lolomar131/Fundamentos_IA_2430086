"""Exportación completa de los cuatro historiales, uno por carpeta."""
from datetime import datetime
import json
from pathlib import Path
from PIL import Image
from algoritmos import Modelo, ejecutar, indexar_recorridos
from captura_imagen import CapturaPaso

SECCIONES = (('Dijkstra','01_dijkstra'), ('Bellman–Ford','02_bellman_ford'),
             ('Floyd–Warshall','03_floyd_warshall'), ('A*','04_a_estrella'))


class ExportacionCancelada(Exception):
    pass


def comprobar_cancelacion(cancelar):
    if cancelar is not None and cancelar.is_set():
        raise ExportacionCancelada('Exportación cancelada.')


def guardar_manifiesto(carpeta, datos):
    tmp = carpeta/'capturas.json.tmp'
    tmp.write_text(json.dumps(datos,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    tmp.replace(carpeta/'capturas.json')


def preparar_historiales(base, origen, destino):
    historiales=[]
    for nombre,subcarpeta in SECCIONES:
        archivo='grafo_bellman.json' if nombre=='Bellman–Ford' else 'grafo.json'
        m=Modelo(Path(base)/archivo)
        a,b=origen,destino
        equivalencias={66:666,666:66}
        if a not in m.indice: a=equivalencias.get(a,a)
        if b not in m.indice: b=equivalencias.get(b,b)
        pasos=ejecutar(m,nombre,a,b)
        historiales.append((nombre,subcarpeta,m,a,b,pasos))
    return historiales


def exportar_capturas(base, carpeta_padre, origen, destino, progreso=None, cancelar=None,
                     *, historiales=None):
    """Una PNG por paso. Las matrices de Floyd se incluyen completas en la PNG.

    El argumento historiales permite verificar la misma exportación con grafos
    pequeños. La interfaz siempre usa los cuatro historiales completos reales.
    """
    carpeta=Path(carpeta_padre)/('capturas_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
    carpeta.mkdir(parents=True,exist_ok=False)
    datos={'version':1,'creado':datetime.now().isoformat(timespec='seconds'),
           'origen':origen,'destino':destino,'completo':False,'secciones':[]}
    guardar_manifiesto(carpeta,datos)
    try:
        comprobar_cancelacion(cancelar)
        if progreso: progreso({'texto':'Calculando los cuatro historiales…','carpeta':str(carpeta),'actual':0,'total':0})
        if historiales is None: historiales=preparar_historiales(base,origen,destino)
        total=sum(len(pasos) for *_,pasos in historiales)
        guardadas=0
        for nombre,subcarpeta,m,a,b,pasos in historiales:
            comprobar_cancelacion(cancelar)
            destino_algo=carpeta/subcarpeta
            destino_algo.mkdir()
            seccion={'nombre':nombre,'carpeta':subcarpeta,'origen':a,'destino':b,
                     'total_pasos':len(pasos),'guardadas':0,'completo':False,
                     'incluye_matrices':nombre=='Floyd–Warshall'}
            datos['secciones'].append(seccion)
            guardar_manifiesto(carpeta,datos)
            _,cantidades,mejoras=indexar_recorridos(pasos)
            vista=CapturaPaso(m,nombre,a,b)
            with (destino_algo/'pasos.jsonl').open('w',encoding='utf-8') as registro:
                for i,p in enumerate(pasos):
                    comprobar_cancelacion(cancelar)
                    archivo=destino_algo/f'paso_{i+1:05d}.png'
                    tmp=archivo.with_suffix('.tmp')
                    try:
                        imagen=vista.crear(p,i,len(pasos),cantidades[i],mejoras[i])
                        # Una paleta compacta conserva la lectura y reduce el
                        # tamaño de los miles de fotogramas y del PowerPoint.
                        imagen=imagen.quantize(colors=256,method=Image.Quantize.FASTOCTREE,
                                               dither=Image.Dither.NONE)
                        imagen.save(tmp,format='PNG',compress_level=6)
                        tmp.replace(archivo)
                    finally:
                        if tmp.exists(): tmp.unlink()
                    registro.write(json.dumps({'paso':i+1,'imagen':archivo.name,'texto':p.texto,
                                                'indices_floyd':p.indices_floyd,'ronda':p.ronda,
                                                'arco_bellman':p.arco_bellman},ensure_ascii=False)+'\n')
                    registro.flush()
                    guardadas+=1;seccion['guardadas']+=1
                    if i%50==0: guardar_manifiesto(carpeta,datos)
                    if progreso: progreso({'texto':f'{nombre}: paso {i+1} de {len(pasos)}',
                                           'actual':guardadas,'total':total,'carpeta':str(carpeta)})
            seccion['completo']=True
            guardar_manifiesto(carpeta,datos)
        datos['completo']=True
        guardar_manifiesto(carpeta,datos)
        return carpeta
    except ExportacionCancelada:
        datos['cancelado']=True
        guardar_manifiesto(carpeta,datos)
        return carpeta
    except Exception as error:
        datos['error']=str(error)
        guardar_manifiesto(carpeta,datos)
        raise


def leer_capturas(carpeta):
    """Sólo imágenes del lote elegido y en orden numérico, sin mezclar carpetas."""
    carpeta=Path(carpeta)
    datos=json.loads((carpeta/'capturas.json').read_text(encoding='utf-8'))
    secciones=[]
    for nombre,subcarpeta in SECCIONES:
        metadatos=next((s for s in datos['secciones'] if s['nombre']==nombre and s['carpeta']==subcarpeta),None)
        if metadatos is None: continue
        ruta=carpeta/subcarpeta
        if ruta.resolve().parent!=carpeta.resolve():
            raise ValueError('La carpeta del algoritmo está fuera del lote de capturas.')
        imagenes=[p for p in ruta.glob('paso_*.png') if p.stem[5:].isdigit()]
        imagenes.sort(key=lambda p:int(p.stem[5:]))
        for p in imagenes:
            if p.resolve().parent!=ruta.resolve():
                raise ValueError('Una imagen está fuera de la carpeta del algoritmo.')
        if imagenes: secciones.append((metadatos,imagenes))
    if not secciones: raise ValueError('Esta carpeta no contiene capturas de pasos. Elige el lote creado por Tomar capturas.')
    return datos,secciones
