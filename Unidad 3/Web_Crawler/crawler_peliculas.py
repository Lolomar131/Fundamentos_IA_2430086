"""Crawler educativo de SensaCine. Python 3.10+; requests y beautifulsoup4."""
import argparse
import csv
import json
import logging
import re
import time
from collections import deque
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit, parse_qs, urlencode
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

BASE = 'https://www.sensacine.com'
SEMILLA = BASE + '/peliculas/pelicula-39187/'
AGENTE = 'ProyectoPeliculasCrawler/1.0'
FICHA = re.compile(r'^/peliculas/pelicula-\d+/$')
SIMILARES = re.compile(r'^/peliculas/pelicula-\d+/similares/$')
LISTADO = re.compile(r'^/peliculas/(?:todas-peliculas|mejores-peliculas)/(?:genero-\d+/)?$')


def limpiar(texto):
    return ' '.join(BeautifulSoup(str(texto), 'html.parser').get_text(' ', strip=True).split())


def normalizar(enlace, base):
    """Limita el recorrido a fichas, similares y listados del mismo sitio."""
    u = urlsplit(urljoin(base, enlace))
    if u.scheme not in ('http', 'https') or u.hostname != 'www.sensacine.com':
        return None
    ruta = u.path.rstrip('/') + '/'
    if not any(p.fullmatch(ruta) for p in (FICHA, SIMILARES, LISTADO)):
        return None
    query = ''
    pagina = parse_qs(u.query).get('page', [''])[0]
    if LISTADO.fullmatch(ruta) and pagina.isdigit() and int(pagina) > 1:
        query = urlencode({'page': int(pagina)})
    return urlunsplit(('https', 'www.sensacine.com', ruta, query, ''))


def objetos_json(valor):
    if isinstance(valor, dict):
        yield valor
        for hijo in valor.values():
            yield from objetos_json(hijo)
    elif isinstance(valor, list):
        for hijo in valor:
            yield from objetos_json(hijo)


def extraer(html, url):
    soup = BeautifulSoup(html, 'html.parser')
    enlaces = list(dict.fromkeys(
        u for a in soup.select('a[href]')
        if (u := normalizar(a['href'], url)) and u != url
    ))
    if not FICHA.fullmatch(urlsplit(url).path):
        return None, enlaces
    pelicula = None
    for script in soup.select('script[type="application/ld+json"]'):
        try:
            datos = json.loads(script.get_text())
        except (ValueError, TypeError):
            continue
        for objeto in objetos_json(datos):
            tipo = objeto.get('@type', [])
            if tipo == 'Movie' or (isinstance(tipo, list) and 'Movie' in tipo):
                pelicula = objeto
                break
        if pelicula:
            break
    # Exigir Movie impide confundir una página de error o una serie con una película.
    if not pelicula:
        return None, enlaces
    titulo = limpiar(pelicula.get('name', ''))
    bloque = soup.select_one('#synopsis-details .content-txt')
    resumen = limpiar(bloque.get_text(' ', strip=True) if bloque else pelicula.get('description', ''))
    generos = pelicula.get('genre', [])
    if isinstance(generos, str):
        generos = [generos]
    generos = list(dict.fromkeys(limpiar(g) for g in generos if limpiar(g)))
    if not (titulo and resumen and generos):
        return None, enlaces
    return {'titulo': titulo, 'resumen': resumen, 'generos': ' | '.join(generos)}, enlaces


class Descargador:
    def __init__(self, pausa):
        self.sesion = requests.Session()
        self.sesion.headers['User-Agent'] = AGENTE
        self.pausa = pausa
        self.ultima = 0
        self.robot = RobotFileParser()
        # Si robots no se puede comprobar, se detiene el recorrido.
        r = self.sesion.get(BASE + '/robots.txt', timeout=30, allow_redirects=False)
        if r.status_code == 404:
            self.robot.parse([])
            self.robot.allow_all = True
        else:
            r.raise_for_status()
            if r.status_code != 200:
                raise RuntimeError('No se pudo verificar robots.txt')
            self.robot.parse(r.text.splitlines())
        self.pausa = max(pausa, self.robot.crawl_delay(AGENTE) or 0)

    def obtener(self, url):
        if not self.robot.can_fetch(AGENTE, url):
            logging.warning('robots.txt no permite %s', url)
            return None
        for intento in range(3):
            time.sleep(max(0, self.pausa - (time.monotonic() - self.ultima)))
            try:
                self.ultima = time.monotonic()
                r = self.sesion.get(url, timeout=30, allow_redirects=False)
            except requests.RequestException:
                if intento == 2:
                    raise
                time.sleep(2 ** (intento + 1))
                continue
            if r.status_code in (403, 429):
                raise RuntimeError(f'El sitio respondió {r.status_code}; se detiene sin evadir el bloqueo.')
            if r.status_code >= 500 and intento < 2:
                time.sleep(2 ** (intento + 1))
                continue
            if 300 <= r.status_code < 400:
                logging.warning('Redirección omitida: %s', url)
                return None
            r.raise_for_status()
            if 'text/html' not in r.headers.get('Content-Type', ''):
                return None
            return r.text


def guardar(ruta, filas):
    temporal = ruta.with_suffix('.tmp')
    with temporal.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['titulo', 'resumen', 'generos'])
        writer.writeheader()
        writer.writerows(filas)
    temporal.replace(ruta)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--url', default=SEMILLA, help='Ficha o listado inicial de SensaCine')
    p.add_argument('--html', type=Path, help='HTML local; --url indica su URL original')
    p.add_argument('--limite', type=int, default=500)
    p.add_argument('--pausa', type=float, default=1.0)
    p.add_argument('--salida', type=Path, default=Path('peliculas.csv'))
    p.add_argument('--max-paginas', type=int, default=4000)
    args = p.parse_args()
    if not 1 <= args.limite <= 1000 or args.pausa < 1 or args.max_paginas < 1:
        p.error('Usa un límite de 1 a 1000, pausa >= 1 y max-paginas >= 1.')
    inicio = normalizar(args.url, BASE)
    if inicio is None:
        p.error('La URL debe ser una ficha o listado de SensaCine.')
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    estado = args.salida.with_suffix('.estado.json')
    auditoria = args.salida.with_suffix('.recorrido.jsonl')
    filas, visitadas, peliculas = [], set(), set()
    pendientes = deque([inicio])
    if estado.exists():
        d = json.loads(estado.read_text(encoding='utf-8'))
        if d['inicio'] != inicio:
            p.error('El estado pertenece a otra semilla; usa otra ruta --salida.')
        filas, visitadas, peliculas = d['filas'], set(d['visitadas']), set(d['peliculas'])
        pendientes = deque(d['pendientes'])
    conocidas = visitadas | set(pendientes)
    descargador = Descargador(args.pausa) if len(filas) < args.limite else None

    def checkpoint():
        guardar(args.salida, filas[:args.limite])
        temporal = estado.with_suffix('.tmp')
        temporal.write_text(json.dumps(dict(inicio=inicio, filas=filas,
            visitadas=sorted(visitadas), peliculas=sorted(peliculas),
            pendientes=list(pendientes)), ensure_ascii=False), encoding='utf-8')
        temporal.replace(estado)

    try:
        while pendientes and len(filas) < args.limite and len(visitadas) < args.max_paginas:
            # Si ya hay suficientes fichas, priorizarlas evita ampliar innecesariamente
            # los listados. Si faltan datos, se siguen descubriendo enlaces después.
            faltan = args.limite - len(filas)
            fichas = [u for u in pendientes if FICHA.fullmatch(urlsplit(u).path)]
            if len(fichas) >= faltan and not FICHA.fullmatch(urlsplit(pendientes[0]).path):
                siguiente = fichas[0]
                pendientes.remove(siguiente)
                pendientes.appendleft(siguiente)
            url = pendientes[0]
            html = (args.html.read_text(encoding='utf-8')
                    if args.html and url == inicio and not visitadas
                    else descargador.obtener(url))
            fila, enlaces = extraer(html, url) if html else (None, [])
            pendientes.popleft()
            visitadas.add(url)
            if fila and url not in peliculas:
                filas.append(fila)
                peliculas.add(url)
                logging.info('%s/%s: %s', len(filas), args.limite, fila['titulo'])
            for enlace in enlaces:
                if enlace not in conocidas:
                    pendientes.append(enlace)
                    conocidas.add(enlace)
            with auditoria.open('a', encoding='utf-8') as f:
                f.write(json.dumps({'url': url, 'extraida': bool(fila), 'enlaces': enlaces}, ensure_ascii=False) + '\n')
            checkpoint()
    finally:
        checkpoint()
    logging.info('Resultado: %s películas; %s páginas. CSV: %s', len(filas), len(visitadas), args.salida)
    if len(filas) < args.limite:
        logging.warning('No se alcanzó el objetivo. Revisa el recorrido y --max-paginas.')


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    main()
