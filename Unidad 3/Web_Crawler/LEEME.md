# Crawler de películas en español

Fuente: SensaCine, un portal de terceros sobre cine. La semilla es una ficha de película; el crawler descarga HTML, sigue enlaces de películas similares, listados por género y su paginación. No usa una API de películas ni inventa registros.

## Archivos

- `crawler_peliculas.py`: programa.
- `requirements.txt`: dependencias.
- `peliculas.csv`: resultado con exactamente `titulo`, `resumen`, `generos`.
- `peliculas.recorrido.jsonl`: una línea JSON por página, con su URL, si produjo un registro y los enlaces descubiertos.
- `peliculas.estado.json`: estado para reanudar sin descargar de nuevo las páginas ya recorridas. Debe mantenerse junto al CSV si se desea continuar.

El resumen corresponde a la sinopsis publicada, no a una crítica de usuarios. Los géneros se separan con ` | `. Se conserva la puntuación y los acentos. El CSV usa comas, campos entrecomillados cuando corresponde y UTF-8 con BOM para facilitar su apertura en Excel. Si Excel no separa las columnas automáticamente, importar desde Datos → Desde texto/CSV, con delimitador coma.

## Instalar y ejecutar

Se necesita Python 3.10 o posterior. Ejecutar estos comandos desde la carpeta que contiene el programa:

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 crawler_peliculas.py --limite 500 --salida peliculas.csv
```

En Windows, activar el entorno con `.venv\Scripts\activate` y usar `python` si `python3` no está disponible.

Para obtener 1,000 películas o ampliar la ejecución de 500 a 1,000:

```bash
python3 crawler_peliculas.py --limite 1000 --salida peliculas.csv
```

Para comenzar con otra ficha, usar una salida nueva:

```bash
python3 crawler_peliculas.py --url https://www.sensacine.com/peliculas/pelicula-39187/ --limite 500 --salida otra_coleccion.csv
```

Para partir de un HTML guardado, indicar también su URL original para resolver enlaces relativos:

```bash
python3 crawler_peliculas.py --html pelicula.html --url https://www.sensacine.com/peliculas/pelicula-39187/ --limite 500 --salida desde_html.csv
```

Este modo usa el archivo como primera página y después necesita conexión para seguir los enlaces. El HTML debe corresponder a la ficha completa, incluyendo los datos `Movie` del script JSON-LD.

## Cómo funciona

1. Comprueba `robots.txt` y usa una cola de URLs pendientes.
2. Descarga una página como HTML, con una pausa mínima de un segundo entre solicitudes y un solo proceso de descarga.
3. Si es una ficha con datos estructurados `Movie`, extrae título y géneros del JSON-LD, y el texto de la sección Sinopsis del HTML.
4. Solo añade un registro si están presentes los tres campos. Deduplica las fichas por su URL normalizada; dos películas distintas con el mismo título pueden conservarse.
5. Descubre URLs del mismo dominio para fichas, similares y listados de películas o géneros. Conserva el parámetro de paginación y elimina fragmentos y otros parámetros.
   Cuando ya hay suficientes fichas pendientes para completar el objetivo, prioriza su descarga sobre la exploración de más listados.
6. Guarda el CSV, el recorrido y un punto de reanudación después de cada página.
7. Termina al llegar al límite, agotar los enlaces o alcanzar `--max-paginas` (4,000 por defecto).

El máximo solicitado es un objetivo, no una garantía frente a cambios o bloqueos del sitio. Ante un 403 o 429 se detiene; no elude bloqueos. Si falla la conexión, conserva lo ya obtenido. Repetir el mismo comando reanuda la ejecución; para comenzar de cero, utilizar otra salida o eliminar el estado y el recorrido anteriores.

El programa está adaptado al HTML de SensaCine; usar otro sitio requiere cambiar los patrones de URL y el extractor. Las sinopsis pertenecen a la fuente original; conservar la atribución al compartir el trabajo.
