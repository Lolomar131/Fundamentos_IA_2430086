# Atlas de rutas

Aplicación de escritorio en Python con **exactamente cuatro algoritmos**:
Dijkstra, Floyd–Warshall, Bellman–Ford y A*. Usa **igraph** para almacenar el
grafo y **Tkinter Canvas** para dibujarlo. Los algoritmos están implementados en
`algoritmos.py`, sin funciones de caminos mínimos o búsquedas de igraph.

## Ejecutar

Requiere Python 3.10 o posterior, Tkinter, igraph y Pillow. En este equipo ya existe
el entorno virtual `.venv` en ambas carpetas del proyecto. Ejecuta:

```bash
source .venv/bin/activate
python app.py
```

Para instalarlo en otro equipo:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Si Linux no incluye Tkinter, instala `python3-tk` con su gestor de paquetes.

## Controles y colores

- Selecciona nodo A (origen), nodo B (destino) y algoritmo. Cambiar una selección recalcula el historial.
- Usa **Reproducir / Pausar**, **Anterior**, **Siguiente**, **Inicio** y **Fin**.
- El indicador muestra el número de paso. La barra permite saltar a un paso al soltar el cursor.
- El intervalo en milisegundos controla la velocidad: un número menor acelera la animación.
- Atajos: flechas izquierda/derecha para cambiar de paso, espacio para reproducir/pausar.
- Azul: pendiente; verde: visitado/cerrado; amarillo: actual y arista examinada; violeta: ruta final.
- Las aristas negativas aparecen en rosa. Al terminar Bellman–Ford, el ciclo detectado aparece en rojo y los nodos sin mínimo en rosa.
- Los aros blancos identifican origen y destino. En Floyd, los aros amarillos identifican el par actualizado.
- El grafo ocupa el lado izquierdo. A la derecha, la tabla de estado está arriba y las matrices de Floyd o las tablas de Bellman aparecen automáticamente debajo.
- **Ver matriz completa** abre una ventana ampliada; **Exportar matrices a Excel** guarda el libro desde la pantalla principal.
- **Ver tablas completas** amplía las tablas de Bellman–Ford; no es necesario pulsarlo para ver el detalle en la pantalla principal.

Cada paso es una instantánea inmutable. Retroceder restaura costos, matriz,
conjuntos de visitados/abiertos, h y f, y la arista activa del instante anterior.

## Capturas de todos los pasos y presentación

Los botones **Tomar capturas** y **Crear presentación** están en la pantalla
principal, junto a **Ver caminos / recorridos**.

1. Selecciona A y B y pulsa **Tomar capturas**. Elige la carpeta donde guardar
   el lote. Se calculan y exportan **los cuatro algoritmos completos**, desde
   el primer paso hasta el resultado, aunque la animación esté a la mitad.
2. Espera a que termine la ventana de progreso. Cada algoritmo tiene su propia
   carpeta y las imágenes llevan el número de paso:

   ```text
   capturas_20261009_123000_123456/
     01_dijkstra/paso_00001.png ...
     02_bellman_ford/paso_00001.png ...
     03_floyd_warshall/paso_00001.png ...
     04_a_estrella/paso_00001.png ...
     capturas.json
   ```

3. Pulsa **Crear presentación** y elige dónde guardar el `.pptx`. Usa el último
   lote capturado. Si acabas de abrir la aplicación, elige la carpeta del lote
   que contiene `capturas.json`.

La presentación incluye **todas las PNG guardadas**, en orden numérico, y una
diapositiva con el título del algoritmo antes de sus imágenes. El orden es
Dijkstra, Bellman–Ford, Floyd–Warshall y A*. Cada captura ocupa una diapositiva
completa, conservando sus proporciones. Los títulos de las secciones se pueden
editar en PowerPoint o LibreOffice Impress.

Las imágenes PNG de 1920 × 1080 representan los datos del paso sin depender
del tamaño de la ventana ni de sus barras de desplazamiento:

- Todos los algoritmos incluyen el grafo, los pesos, los colores del recorrido,
  la explicación, el número de paso y la tabla de estado de todos los nodos.
- Floyd–Warshall incluye **las dos matrices completas**, de distancias y de
  recorridos, con k, fila i, columna j y celda actual resaltados. También se
  exportan las comparaciones que no cambian valores.
- Bellman–Ford conserva el grafo dirigido con sus negativos, muestra los
  predecesores y la comparación del arco actual.
- A* muestra g, h y f en la tabla de estado.

Cada pulsación de **Tomar capturas** crea un lote nuevo. Los archivos
`pasos.jsonl` dentro de cada carpeta conservan las explicaciones y los índices
de las matrices para identificar las imágenes. No se mezclan lotes anteriores.

Con A=29 y B=70 son **27 615 imágenes**, de las cuales **27 062** corresponden
a Floyd–Warshall. La presentación completa tiene **27 619 diapositivas**,
contando los cuatro títulos. Por eso la exportación puede tardar y ocupar varios
GB. La aplicación muestra el progreso y sigue respondiendo.

**Cancelar exportación** conserva las capturas terminadas. Si después creas
la presentación de ese lote parcial, sólo incluirá las imágenes que alcanzó
a guardar. Al cancelar la creación de un PowerPoint se elimina el archivo
temporal y se conserva cualquier presentación anterior con el mismo nombre.

La exportación a PowerPoint funciona directamente en Python. Requiere conservar
el recurso `assets/plantilla_presentacion.pptx` junto al programa, sin necesidad
de instalar PowerPoint, Node.js ni bibliotecas adicionales para presentaciones.

## Caminos y recorridos registrados

La pantalla principal muestra **Caminos registrados**, **Mejoras** y, en A*,
la cantidad de nodos **Abiertos**. El botón **Ver caminos / recorridos** abre una
ventana específica para el algoritmo elegido con:

- Una lista numerada con paso, extremos, costo y resultado de cada evaluación.
- Un grafo que resalta el recorrido seleccionado en celeste, también en la pantalla principal.
- **Recorrido anterior / siguiente** para inspeccionar los registros uno por uno.
- **Ir a su paso** para llevar la animación al momento en que se evaluó ese recorrido.
- El orden completo de los nodos, identificadores de las aristas, pesos y costo acumulado de cada movimiento.
- **Volver a la animación** para quitar el resaltado de inspección.

Abrir la ventana o seleccionar un registro pausa la reproducción. Al avanzar o
retroceder la animación, los contadores y la lista se ajustan al paso actual:
no se muestran recorridos registrados en pasos futuros. Cambiar de algoritmo
reinicia la lista. Durante una evaluación, el grafo principal resalta en amarillo
el recorrido candidato completo.

El contador representa **registros de evaluación**, no el número de caminos
simples posibles del grafo ni búsquedas simultáneas. Una misma secuencia puede
aparecer varias veces si se vuelve a evaluar; cada registro conserva su costo
original. Las aristas paralelas se distinguen por identificador.

- **Dijkstra y A***: registran candidatos al examinar cada vecino, tanto mejoras como descartes.
- **Bellman–Ford**: registra los candidatos de cada ronda y las mejoras de la comprobación de ciclos. Un recorrido puede repetir nodos y aristas; **×N** en una arista indica cuántas veces se recorre. Los detalles conservan cada movimiento en orden.
- **Floyd–Warshall**: la lista de caminos registra las conexiones directas iniciales en ambos sentidos y las rutas que mejoran entre todos los pares. La animación y las matrices sí muestran todas las comparaciones, incluso aquellas sin cambio; una comparación sin cambio no agrega un camino a esa lista.

## Algoritmos y escenarios

| Algoritmo | Pesos usados en la interfaz | Animación |
|---|---|---|
| Dijkstra | Positivos, imagen revisada | Selecciona la menor distancia pendiente y relaja vecinos |
| Floyd–Warshall | Positivos, imagen revisada | Mejora todos los pares con cada intermediario |
| Bellman–Ford | Grafo dirigido de la nueva imagen; ocho negativos conservados | Hasta V−1 rondas y comprobación de ciclos negativos |
| A* | Positivos, imagen revisada | Selecciona el menor f=g+h del conjunto abierto |

BFS y DFS se retiraron para cumplir con el total de cuatro algoritmos.
La interfaz carga automáticamente el escenario correspondiente al algoritmo;
los cambios de signo de Bellman–Ford no afectan a los otros tres.

Dijkstra sigue hasta procesar todos los nodos alcanzables. Floyd recorre todas
las columnas j de cada fila i y luego continúa con el siguiente intermediario k.
Su tabla principal muestra los costos desde A; la ventana de matrices muestra
todos los pares de nodos.
En Bellman–Ford, «visitado» significa procesado en una relajación, no costo fijado.

### Floyd–Warshall: matrices y Excel

La pantalla principal muestra automáticamente la matriz al seleccionar Floyd,
en el panel derecho, debajo de la tabla de estado. Sus pestañas **Distancias**
y **Recorridos** se actualizan al avanzar, retroceder o reproducir. El grafo
conserva toda la altura del lado izquierdo. Puede arrastrarse la separación
horizontal entre el grafo y el panel, o la separación vertical entre el estado
y el detalle; cambiar la altura de las matrices no reduce la altura del grafo.
El botón **Siguiente fila** y el selector **k** también están en ese panel.

**Ver matriz completa** abre una vista ampliada con dos pestañas:
**Matriz de distancias** y **Matriz de recorridos**.
Cada paso muestra k, i y j, la operación `D[i,j] = min(D[i,j], D[i,k] + D[k,j])`
y si se actualizó el valor. Con 30 nodos se muestran las **27 000 comparaciones**,
además del inicio y cierre de cada iteración. Las instantáneas sin cambios
comparten sus datos para reducir el uso de memoria.

- Verde: fila y columna del intermediario k.
- Amarillo: fila i; azul: columna j; dorado: celda actual (i,j).
- **Anterior / Siguiente** y **Reproducir / Pausar** controlan la misma animación principal.
- **Siguiente fila** lleva a la primera comparación de la próxima fila.
- El selector **k** permite saltar al inicio de la iteración de cualquier nodo.
- Las barras de desplazamiento siguen la celda activa para mostrar su posición.

El botón **Exportar matrices a Excel** de la pantalla principal permite elegir
el nombre y la carpeta y guarda un `.xlsx` sin instalar otras bibliotecas.
Funciona sin abrir la vista ampliada y también después de cerrarla:

- **Paso actual**: las dos matrices en el instante seleccionado, con sus colores.
- **Iteraciones**: matriz inicial y las 30 iteraciones completas, con distancias
  y recorridos una al lado de otra. Los valores que cambian entre iteraciones
  aparecen en verde. Se exporta el cálculo completo, aunque la animación esté
  en un paso intermedio.

El formato sigue la disposición de `warshall_floyd.xlsx`: etiquetas en filas
y columnas, matrices en paralelo y bloques por intermediario. La diagonal
`null` representa costo cero y `∞` indica que no existe una ruta. Los costos
finitos son celdas numéricas. El libro guarda resultados calculados en Python,
sin fórmulas que ejecuten el algoritmo en Excel.

La matriz de recorridos guarda inicialmente el destino j y, cuando mejora una
ruta, el intermediario k, como en el ejemplo. La reconstrucción del camino
del grafo utiliza además una tabla interna de siguientes nodos y conserva los
identificadores de las aristas paralelas. El ejemplo exportado está en
`outputs/floyd_matrices.xlsx`.

### A*: g, h y f

La tabla de A* muestra:

- **g(n)**: costo de la mejor ruta descubierta desde A.
- **h(n)**: estimación del costo restante hasta B.
- **f(n)=g(n)+h(n)**: prioridad para elegir el próximo nodo.

Los estados distinguen nodos **abiertos** y **cerrados**. La búsqueda se detiene
cuando extrae B del conjunto abierto, así que los costos de otros nodos pueden
seguir siendo tentativos.

Se usa una heurística geométrica calculada desde las coordenadas del dibujo:

```text
c = mínimo de peso(u,v) / distancia_euclídea(u,v), para longitudes no nulas
h(n) = c · distancia_euclídea(n,B)
```

Cada arista cuesta al menos c por su longitud. Por la desigualdad triangular,
h nunca supera el costo mínimo real y es consistente. No se usa la distancia
geométrica sin escalar porque los pesos no corresponden a píxeles del dibujo.
Si una arista de longitud no nula tiene peso cero, c=0 y A* conserva su corrección.
Las cifras h/f se redondean sólo para mostrarlas; el cálculo usa toda la precisión.

### Bellman–Ford y los negativos

El panel de detalle aparece automáticamente a la derecha, debajo del estado,
y sigue la presentación del ejemplo de clase: vector de
nodos V, costos d, predecesores Π y lista numerada de arcos (u,v) con sus pesos.
Resalta el arco actual y muestra la comparación
`d[v] > d[u] + w(u,v)`, junto con la decisión de actualizar o conservar d y Π.
Los predecesores también aparecen en la tabla principal de Bellman–Ford.
**Ver tablas completas** ofrece una vista ampliada opcional. Ambas vistas
comparten el mismo estado, la comparación y el arco activo al avanzar o retroceder.

Se muestra cada arco en orden, incluso si su origen aún tiene costo infinito,
y cada comprobación de la ronda adicional que detecta ciclos. Retroceder
restaura los costos y predecesores de ese paso.

El escenario exclusivo de Bellman–Ford se guarda en **`grafo_bellman.json`**,
con `"dirigido": true`. Sus 30 nodos y 63 arcos siguen las flechas de
`codex-clipboard-f61f8b2d-f801-4c89-aec2-85636feff6ba.png`; cada entrada
`[u,v,peso]` permite únicamente **u→v**. Las dos conexiones paralelas
**12→16** conservan sus pesos **16 y 3**. No se agregan los arcos inversos.

La nueva imagen etiqueta **666** al nodo que antes se llamaba **66**. El
selector y las tablas muestran 666 en Bellman–Ford y conservan 66 en los otros
algoritmos. Al cambiar de escenario se convierte automáticamente la selección
entre ambos nombres cuando corresponde.

| Arco dirigido | Peso |
|---|---:|
| 11→21 | −2 |
| 11→24 | −7 |
| 6→9 | −7 |
| 9→10 | −3 |
| 3→69 | −6 |
| 5→20 | −2 |
| 23→16 | −11 |
| 666→13 | −777 |

**Este escenario no tiene ciclos negativos.** Se verificaron las distancias
entre los 900 pares y la comprobación de ciclos desde cada uno de sus 30 nodos.
Los pesos negativos pueden producir costos mínimos negativos, que son válidos.
No fue necesario cambiar ningún peso ni eliminar un arco de la nueva imagen.

`∞` durante la búsqueda significa que aún no se ha encontrado una ruta. Si
permanece al terminar, la tabla muestra **Sin ruta**: el destino es inalcanzable
siguiendo esas flechas. Esto es distinto de `−∞`, que significaría un ciclo
negativo que impide tener un mínimo finito.

El algoritmo conserva su comprobación de ciclos negativos y puede detectarlos
si se modifica el archivo en el futuro. La implementación en Python no cambió;
la corrección está en el escenario dirigido, sus entradas y las vistas.

El escenario no dirigido anterior con negativos se conserva en
`pesos_bellman_ford` de `grafo.json`, para las pruebas históricas, pero ya no se
carga en la interfaz de Bellman–Ford. Dijkstra, Floyd–Warshall y A* siguen
cargando exactamente el mismo `grafo.json` con los mismos pesos positivos.

## Datos del grafo

`grafo.json` contiene **30 nodos y 63 aristas**. Los pesos positivos se revisaron
contra `codex-clipboard-9e32c3ff-b289-4536-b463-0390544a5c08.png`:
10–27=9, 3–2=9, 69–70=8 y las dos aristas 12–16 tienen pesos 16 y 3.
Se conserva 66–13=777 en el escenario positivo; el nuevo escenario de Bellman–Ford usa 666→13=−777.
Los cruces de líneas no generan nodos. 7–1 tiene peso 20 y 6–15 tiene peso 3.
Las posiciones conservan la distribución de la reconstrucción inicial.

`aristas_verificadas.csv` conserva las 63 aristas del grafo anterior y sus pesos.
`arcos_bellman_verificados.csv` enumera los 63 arcos del nuevo escenario dirigido,
con origen, destino y peso.
Las aristas paralelas se preservan y se resaltan por su identificador exacto.

Con los pesos positivos, Dijkstra, Floyd–Warshall y A* de 29 a 70 obtienen:

```text
29 → 21 → 11 → 10 → 1 → 2 → 17 → 70
Costo total: 31
```

En el nuevo escenario dirigido, Bellman–Ford de 29 a 70 obtiene:

```text
29 → 7 → 14 → 4 → 18 → 666 → 13 → 16 → 17 → 70
Costo total: −734
```

## Validación

```bash
.venv/bin/python -m unittest -v
```

Las pruebas verifican rutas y aristas paralelas, pesos cero, origen igual a
destino, nodos desconectados y rutas esperadas según la imagen. Comparan A*
con Dijkstra para los **900 pares** de nodos y comprueban que h es admisible y
consistente. Para Bellman–Ford comprueban negativos sin ciclo en un ejemplo
dirigido, ciclos alcanzables, ciclos inaccesibles, ciclos que no afectan B y los
ocho cambios de la fotografía. Las pruebas de los recorridos verifican
conectividad, pesos acumulados, aristas paralelas, orientación y prefijos del
historial al avanzar o retroceder.

Las pruebas incluyen el recorrido completo (k,i,j) de Floyd, sus matrices
inmutables, una exportación XLSX y los costos y predecesores del ejemplo dirigido
de Bellman–Ford del PDF. La exportación del grafo completo también se comprobó
con un lector de Excel independiente: 55 800 celdas de las 31 parejas de matrices.

También se verificó en una pantalla virtual la navegación y reproducción de
los cuatro algoritmos, el avance por celdas y filas de Floyd, sus colores,
exportación, las columnas g/h/f de A*, el detalle de Bellman–Ford, el cambio
automático de escenario, las flechas y el nodo 666 en Bellman–Ford. Las pruebas
históricas conservan los casos de ciclos negativos y su detección correcta.

`test_exportaciones.py` comprueba una PNG por cada paso, las cuatro carpetas,
los títulos y todas las imágenes del PowerPoint, el orden numérico, la
restauración de valores de la matriz, los escenarios originales y la cancelación
sin perder archivos anteriores. La suite completa contiene **27 pruebas**.

Archivos principales: `app.py`, `algoritmos.py`, `grafo.json`, `requirements.txt`,
`test_algoritmos.py`, `aristas_verificadas.csv`, `matriz_gui.py` y
`exportacion_excel.py`, `bellman_gui.py`, `grafo_bellman.json` y
`arcos_bellman_verificados.csv`. Las capturas están en
`vista_previa.png`, `vista_previa_a_estrella.png`, `vista_previa_bellman_ford.png`
y `vista_previa_recorridos.png`; las ventanas nuevas se muestran en
`vista_previa_matriz.png` y `vista_previa_bellman_detalle.png`. La matriz integrada
en el panel derecho aparece en `vista_previa_floyd_principal.png` y el detalle
integrado de Bellman–Ford en `vista_previa_bellman_principal.png`.
Los nuevos botones aparecen en `vista_previa_exportaciones.png`.
