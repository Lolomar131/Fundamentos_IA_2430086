"""Exportación portátil XLSX de instantáneas; sólo usa la biblioteca estándar.

El algoritmo sigue en Python. Excel recibe sus resultados y el estado activo;
no ejecuta ni sustituye el algoritmo. No requiere Excel instalado.
"""
from math import inf
from pathlib import Path
from tempfile import NamedTemporaryFile
import os
from zipfile import ZipFile, ZIP_DEFLATED
from xml.etree.ElementTree import Element, SubElement, tostring

NS = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
REL = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'


def columna(n):
    texto = ''
    while n:
        n, r = divmod(n-1, 26)
        texto = chr(65+r)+texto
    return texto


def estilo_celda(i, j, indices=(), cambio=False):
    # Los mismos roles se usan para la animación y el Excel.
    if len(indices) == 3 and (i,j) == indices[1:]:
        return 'actual'
    if indices and (i == indices[0] or j == indices[0]):
        return 'intermediario'
    if len(indices) == 3 and i == indices[1]:
        return 'fila'
    if len(indices) == 3 and j == indices[2]:
        return 'columna'
    if cambio:
        return 'cambio'
    if i == j:
        return 'diagonal'
    return 'normal'


def exportar_floyd(archivo, modelo, pasos, indice_actual, origen, destino, diagonal_null=True):
    if not pasos or not all(p.matriz is not None and p.matriz_recorridos is not None for p in pasos):
        raise ValueError('La exportación requiere un historial completo de Floyd–Warshall.')
    if not 0 <= indice_actual < len(pasos):
        raise ValueError('Paso actual fuera del historial.')
    n = len(modelo.nodos)
    roles = ['normal','titulo','cabecera','diagonal','intermediario','fila','columna','actual','cambio','nota']
    estilos = {r:i for i,r in enumerate(roles)}

    def celda(padre, fila, col, valor, estilo='normal'):
        c = SubElement(padre, 'c', r=f'{columna(col)}{fila}', s=str(estilos[estilo]))
        if valor in (inf, -inf):
            valor = '∞' if valor == inf else '−∞'
        if isinstance(valor,(int,float)):
            SubElement(c,'v').text = str(valor)
        else:
            c.set('t','inlineStr')
            SubElement(SubElement(c,'is'),'t').text = str(valor)

    def hoja(nombre, bloques, actual=False):
        raiz = Element('worksheet', xmlns=NS)
        views = SubElement(raiz,'sheetViews')
        view = SubElement(views,'sheetView',workbookViewId='0',showGridLines='0',zoomScale='80')
        SubElement(view,'pane',xSplit='1',ySplit='7',topLeftCell='B8',activePane='bottomRight',state='frozen')
        SubElement(raiz,'sheetFormatPr',defaultRowHeight='21')
        cols=SubElement(raiz,'cols')
        SubElement(cols,'col',min='1',max=str(2*n+3),width='6.5',customWidth='1')
        SubElement(cols,'col',min=str(n+2),max=str(n+2),width='3',customWidth='1')
        data=SubElement(raiz,'sheetData')
        merges=[]

        def linea(fila, texto, estilo='nota'):
            r=SubElement(data,'row',r=str(fila),ht='24',customHeight='1')
            celda(r,fila,1,texto,estilo)
            merges.append(f'A{fila}:{columna(2*n+3)}{fila}')

        linea(1,'Floyd–Warshall: matrices de distancias y recorridos','titulo')
        linea(2,f'Grafo de {n} nodos. Origen A={origen}; destino B={destino}. Orden: '+', '.join(map(str,modelo.nodos)))
        linea(3,'Diagonal null equivale a 0; ∞ indica ausencia de ruta.' if diagonal_null else 'Diagonal 0; ∞ indica ausencia de ruta.')
        linea(4,'Recorridos: inicialmente destino j; al mejorar se registra el intermediario k, como en el ejemplo de clase.')
        linea(5,'Paso actual: captura de la animación. Iteraciones: matriz inicial y cierre de cada intermediario, incluso sin cambios.')
        fila=7
        anterior=None
        for paso in bloques:
            titulo=('Matriz inicial' if paso.fase=='inicial' else
                    f'Iteración {paso.indices_floyd[0]+1}: k={modelo.nodos[paso.indices_floyd[0]]}'
                    if paso.indices_floyd else 'Matriz final')
            if actual:
                titulo=f'Paso {indice_actual+1}/{len(pasos)}'
                linea(fila,titulo+': '+paso.texto)
                fila+=1
            r=SubElement(data,'row',r=str(fila),ht='24',customHeight='1')
            celda(r,fila,1,titulo+' — Distancias','titulo')
            celda(r,fila,n+3,'Matriz de recorridos','titulo')
            merges.extend([f'A{fila}:{columna(n+1)}{fila}',f'{columna(n+3)}{fila}:{columna(2*n+3)}{fila}'])
            r=SubElement(data,'row',r=str(fila+1))
            for inicio in (1,n+3):
                celda(r,fila+1,inicio,'i / j','cabecera')
                for j,nodo in enumerate(modelo.nodos):
                    celda(r,fila+1,inicio+1+j,nodo,'cabecera')
            indices=paso.indices_floyd if actual else ()
            for i,nodo in enumerate(modelo.nodos):
                rf=fila+2+i
                r=SubElement(data,'row',r=str(rf))
                for inicio, matriz, distancias in ((1,paso.matriz,True),(n+3,paso.matriz_recorridos,False)):
                    celda(r,rf,inicio,nodo,'cabecera')
                    for j,valor in enumerate(matriz[i]):
                        cambiado=anterior is not None and valor != (anterior.matriz if distancias else anterior.matriz_recorridos)[i][j]
                        rol=estilo_celda(i,j,indices,cambiado)
                        celda(r,rf,inicio+1+j,'null' if distancias and diagonal_null and i==j else valor,rol)
            anterior=paso
            fila+=n+5
        m=SubElement(raiz,'mergeCells',count=str(len(merges)))
        for ref in merges:
            SubElement(m,'mergeCell',ref=ref)
        SubElement(raiz,'pageMargins',left='0.25',right='0.25',top='0.5',bottom='0.5',header='0.2',footer='0.2')
        SubElement(raiz,'pageSetup',orientation='landscape',paperSize='9',fitToWidth='1',fitToHeight='0')
        return tostring(raiz,encoding='utf-8',xml_declaration=True)

    style=Element('styleSheet',xmlns=NS)
    fonts=SubElement(style,'fonts',count='3')
    for tam,negrita in ((11,False),(13,True),(11,True)):
        f=SubElement(fonts,'font')
        SubElement(f,'sz',val=str(tam)); SubElement(f,'name',val='Calibri')
        if negrita: SubElement(f,'b')
    fills=SubElement(style,'fills',count='9')
    for patron,color in [('none',None),('gray125',None),('solid','FFE7E6E6'),('solid','FF92D050'),
                         ('solid','FFFFF2CC'),('solid','FFDDEBF7'),('solid','FFFFC000'),('solid','FFC6EFCE'),('solid','FFD9E1F2')]:
        pf=SubElement(SubElement(fills,'fill'),'patternFill',patternType=patron)
        if color: SubElement(pf,'fgColor',rgb=color)
    borders=SubElement(style,'borders',count='2')
    SubElement(borders,'border')
    borde=SubElement(borders,'border')
    for lado in ('left','right','top','bottom'):
        SubElement(SubElement(borde,lado,style='thin'),'color',rgb='FFB7B7B7')
    bases=SubElement(style,'cellStyleXfs',count='1')
    SubElement(bases,'xf',numFmtId='0',fontId='0',fillId='0',borderId='0')
    xfs=SubElement(style,'cellXfs',count=str(len(roles)))
    for rol in roles:
        fill={'diagonal':2,'intermediario':3,'fila':4,'columna':5,'actual':6,'cambio':7,'cabecera':8}.get(rol,0)
        xf=SubElement(xfs,'xf',numFmtId='0',fontId='1' if rol=='titulo' else '2' if rol=='cabecera' else '0',
                      fillId=str(fill),borderId='0' if rol in ('titulo','nota') else '1',xfId='0',applyAlignment='1')
        SubElement(xf,'alignment',horizontal='left' if rol in ('titulo','nota') else 'center',vertical='center')
    cs=SubElement(style,'cellStyles',count='1'); SubElement(cs,'cellStyle',name='Normal',xfId='0',builtinId='0')
    wb=Element('workbook',xmlns=NS,attrib={'xmlns:r':REL})
    sheets=SubElement(wb,'sheets')
    for i,nombre in enumerate(('Paso actual','Iteraciones'),1):
        SubElement(sheets,'sheet',name=nombre,sheetId=str(i),attrib={'r:id':f'rId{i}'})
    rels=Element('Relationships',xmlns='http://schemas.openxmlformats.org/package/2006/relationships')
    for i,target,tipo in [(1,'worksheets/sheet1.xml','worksheet'),(2,'worksheets/sheet2.xml','worksheet'),(3,'styles.xml','styles')]:
        SubElement(rels,'Relationship',Id=f'rId{i}',Type=f'{REL}/{tipo}',Target=target)
    ct=Element('Types',xmlns='http://schemas.openxmlformats.org/package/2006/content-types')
    for ext,tipo in [('rels','application/vnd.openxmlformats-package.relationships+xml'),('xml','application/xml')]:
        SubElement(ct,'Default',Extension=ext,ContentType=tipo)
    for parte,tipo in [('workbook.xml','sheet.main'),('styles.xml','styles'),('worksheets/sheet1.xml','worksheet'),('worksheets/sheet2.xml','worksheet')]:
        SubElement(ct,'Override',PartName='/xl/'+parte,ContentType=f'application/vnd.openxmlformats-officedocument.spreadsheetml.{tipo}+xml')
    rootrels=Element('Relationships',xmlns='http://schemas.openxmlformats.org/package/2006/relationships')
    SubElement(rootrels,'Relationship',Id='rId1',Type=REL+'/officeDocument',Target='xl/workbook.xml')
    cierres=[pasos[0]]+[p for p in pasos if p.fase=='fin_iteracion']
    destino_archivo=Path(archivo)
    # Sustitución atómica: un error no deja un archivo exportado a medias.
    tmp=None
    try:
        with NamedTemporaryFile(dir=destino_archivo.parent,suffix='.xlsx',delete=False) as f:
            tmp=Path(f.name)
        with ZipFile(tmp,'w',ZIP_DEFLATED) as z:
            for nombre,elemento in [('[Content_Types].xml',ct),('_rels/.rels',rootrels),('xl/workbook.xml',wb),('xl/_rels/workbook.xml.rels',rels),('xl/styles.xml',style)]:
                z.writestr(nombre,tostring(elemento,encoding='utf-8',xml_declaration=True))
            z.writestr('xl/worksheets/sheet1.xml',hoja('Paso actual',[pasos[indice_actual]],True))
            z.writestr('xl/worksheets/sheet2.xml',hoja('Iteraciones',cierres))
        os.replace(tmp,destino_archivo)
    finally:
        if tmp and tmp.exists(): tmp.unlink()
    return destino_archivo
