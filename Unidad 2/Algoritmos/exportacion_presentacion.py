"""PowerPoint de todas las PNG con una portada por algoritmo.

La plantilla nativa fue creada y validada con Artifact Tool. Se reutiliza en
Python y se escriben las imágenes una a una, sin cargar todo el lote en RAM.
"""
from pathlib import Path
from tempfile import NamedTemporaryFile
import os
import struct
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED
from xml.etree import ElementTree as ET
from exportacion_capturas import leer_capturas, comprobar_cancelacion

P='http://schemas.openxmlformats.org/presentationml/2006/main'
A='http://schemas.openxmlformats.org/drawingml/2006/main'
R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
REL='http://schemas.openxmlformats.org/package/2006/relationships'
CT='http://schemas.openxmlformats.org/package/2006/content-types'
for prefijo,uri in [('p',P),('a',A),('r',R)]: ET.register_namespace(prefijo,uri)


def xml(e):
    # Office exige el espacio de nombres predeterminado en Content_Types.
    # Las relaciones también conservan su serialización habitual, sin prefijos.
    namespace=e.tag.split('}')[0].removeprefix('{')
    if namespace in (REL,CT): ET.register_namespace('',namespace)
    return ET.tostring(e,encoding='utf-8',xml_declaration=True)


def dimensiones_png(archivo):
    with Path(archivo).open('rb') as f: cabecera=f.read(24)
    if len(cabecera)!=24 or cabecera[:8]!=b'\x89PNG\r\n\x1a\n':
        raise ValueError(f'La imagen no es un PNG válido: {archivo}')
    return struct.unpack('>II',cabecera[16:24])


def crear_presentacion(carpeta, archivo, plantilla=None, progreso=None, cancelar=None):
    datos,secciones=leer_capturas(carpeta)
    plantilla=Path(plantilla) if plantilla else Path(__file__).parent/'assets'/'plantilla_presentacion.pptx'
    archivo=Path(archivo)
    total=sum(1+len(imagenes) for _,imagenes in secciones)
    comprobar_cancelacion(cancelar)
    temporal=None
    try:
        with NamedTemporaryFile(dir=archivo.parent,suffix='.pptx',delete=False) as f:
            temporal=Path(f.name)
        with ZipFile(plantilla) as base, ZipFile(temporal,'w',ZIP_DEFLATED,allowZip64=True) as salida:
            presentacion=ET.fromstring(base.read('ppt/presentation.xml'))
            ids=presentacion.find(f'{{{P}}}sldIdLst');ids.clear()
            relaciones=ET.fromstring(base.read('ppt/_rels/presentation.xml.rels'))
            for r in list(relaciones):
                if r.get('Type').endswith('/slide'): relaciones.remove(r)
            tipos=ET.fromstring(base.read('[Content_Types].xml'))
            for tipo in list(tipos):
                if tipo.get('PartName','').startswith(('/ppt/slides/','/ppt/notesSlides/')): tipos.remove(tipo)
            for nombre in base.namelist():
                if (nombre in ('ppt/presentation.xml','ppt/_rels/presentation.xml.rels','[Content_Types].xml') or
                        nombre.startswith(('ppt/slides/','ppt/media/','ppt/notesSlides/'))): continue
                contenido=base.read(nombre)
                if nombre=='docProps/app.xml':
                    app=ET.fromstring(contenido)
                    for e in app.iter():
                        if e.tag.endswith('}Slides'): e.text=str(total)
                    contenido=xml(app)
                salida.writestr(nombre,contenido)
            tam=presentacion.find(f'{{{P}}}sldSz')
            cx,cy=int(tam.get('cx')),int(tam.get('cy'))
            numero_slide=0

            def agregar_slide(numero_plantilla,meta,imagen=None):
                nonlocal numero_slide
                comprobar_cancelacion(cancelar)
                numero_slide+=1
                raiz=ET.fromstring(base.read(f'ppt/slides/slide{numero_plantilla}.xml'))
                rels=ET.fromstring(base.read(f'ppt/slides/_rels/slide{numero_plantilla}.xml.rels'))
                for rel in list(rels):
                    if rel.get('Type').endswith('/notesSlide'): rels.remove(rel)
                    elif rel.get('Type').endswith('/image'):
                        if imagen is None: raise ValueError('La portada de la plantilla no debe incluir imágenes.')
                        rel.set('Target',f'../media/captura_{numero_slide}.png')
                if imagen is None:
                    for t in raiz.iter(f'{{{A}}}t'):
                        if t.text=='ALGORITMO': t.text=meta['nombre']
                        elif t.text=='DATOS':
                            t.text=f'Origen A: {meta["origen"]}. Destino B: {meta["destino"]}. Capturas: {meta["cantidad"]}.'
                else:
                    w,h=dimensiones_png(imagen)
                    if not w or not h: raise ValueError('Dimensiones de imagen inválidas.')
                    factor=min(cx/w,cy/h);ancho,alto=round(w*factor),round(h*factor)
                    xfrm=raiz.find(f'.//{{{P}}}pic/{{{P}}}spPr/{{{A}}}xfrm')
                    if xfrm is None: raise ValueError('La plantilla no contiene el marco de la captura.')
                    xfrm.find(f'{{{A}}}off').attrib.update(x=str((cx-ancho)//2),y=str((cy-alto)//2))
                    xfrm.find(f'{{{A}}}ext').attrib.update(cx=str(ancho),cy=str(alto))
                    for src in raiz.iter(f'{{{A}}}srcRect'): src.attrib.update(l='0',r='0',t='0',b='0')
                    salida.write(imagen,f'ppt/media/captura_{numero_slide}.png',compress_type=ZIP_STORED)
                ruta=f'ppt/slides/slide{numero_slide}.xml'
                salida.writestr(ruta,xml(raiz))
                salida.writestr(f'ppt/slides/_rels/slide{numero_slide}.xml.rels',xml(rels))
                ET.SubElement(tipos,f'{{{CT}}}Override',PartName='/'+ruta,
                              ContentType='application/vnd.openxmlformats-officedocument.presentationml.slide+xml')
                rid=f'rIdCaptura{numero_slide}'
                ET.SubElement(ids,f'{{{P}}}sldId',id=str(255+numero_slide),attrib={f'{{{R}}}id':rid})
                ET.SubElement(relaciones,f'{{{REL}}}Relationship',Id=rid,Type=R+'/slide',Target=f'slides/slide{numero_slide}.xml')
                if progreso: progreso({'texto':f'{meta["nombre"]}: diapositiva {numero_slide} de {total}',
                                       'actual':numero_slide,'total':total,'carpeta':str(archivo)})

            for meta,imagenes in secciones:
                meta=dict(meta,cantidad=len(imagenes))
                agregar_slide(1,meta)
                for imagen in imagenes: agregar_slide(2,meta,imagen)
            salida.writestr('ppt/presentation.xml',xml(presentacion))
            salida.writestr('ppt/_rels/presentation.xml.rels',xml(relaciones))
            salida.writestr('[Content_Types].xml',xml(tipos))
        comprobar_cancelacion(cancelar)
        os.replace(temporal,archivo)
        return archivo
    finally:
        if temporal and temporal.exists(): temporal.unlink()
