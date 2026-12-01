# Raíz · Árboles de expresión y programación genética en Python

Aplicación de escritorio escrita completamente en Python: interfaz Tkinter, gráfica y árboles con Canvas, evaluación, mutaciones, búsqueda y CSV. No necesita navegador, JavaScript, servidor, conexión a Internet ni paquetes de pip.

## Ejecutar desde VS Code

1. Abre esta carpeta en VS Code.
2. Selecciona un intérprete Python 3.10 o posterior.
3. Abre una terminal en esta carpeta y ejecuta:

```bash
python3 app.py
```

En Windows también puedes usar `python app.py`. Con la extensión Python/depurador de VS Code puedes ejecutar `app.py` con F5; se incluye la configuración. No es necesario instalar extensiones para ejecutarlo desde la terminal.

Tkinter viene con muchas instalaciones de Python. Si aparece `No module named tkinter` en Ubuntu/Debian, instala el componente del sistema `python3-tk` (`sudo apt install python3-tk`). En Windows, el instalador oficial de Python incluye la opción Tcl/Tk. En Linux comprueba con `python3 -m tkinter`. Se necesita una sesión gráfica; una terminal SSH sin pantalla no puede abrir esta interfaz.

## Laboratorio: funciones conservadas

- Expresión estimada ŷ y función objetivo y editables. El ejemplo de la foto se mantiene: `6.87+11*cos(7.23*x^3)`; la estimación inicial es `6+10*cos(7.23*x^3)`.
- Analizador seguro sin `eval`: números, x, pi, e; +, −, *, /, %, ^; raiz/sqrt, ln, sen/sin, cos, tan, log, abs, exp. Multiplicación explícita y ángulos en radianes. `%` es resto con signo del dividendo, como la versión anterior.
- Números negativos literales son hojas. La negación de una expresión es un nodo unario: `-x^2` significa `-(x^2)`.
- Árbol seleccionable, zoom, ajuste y desplazamiento con barras. Haz clic en un nodo para seleccionarlo y llevar su recorrido a ese paso.
- Inorden, preorden y postorden; avance paso a paso, reproducción, pausa y reinicio. La secuencia horizontal también permite seleccionar pasos.
- Intervalo, paso y altura configurables. Se admite `0,001` o `0.001` en intervalo/paso; las expresiones usan punto decimal. En [-10,10] el paso 0.001 genera 20001 muestras, incluidos ambos extremos.
- Máximo 100001 puntos, 150 nodos, 2000 caracteres en la expresión escrita y altura entre 0 y 12. La altura se mide en aristas: una hoja tiene altura 0. La última separación del muestreo puede ser menor que el paso para incluir el extremo final.
- Gráfica conjunta: verde = estimación, naranja = objetivo, consulta de valores al mover el cursor. Para representar muchos puntos en pantalla se conservan extremos por píxel; cálculos y CSV usan todas las muestras.
- CSV del objetivo (x,y) y CSV con estimación, error, error absoluto, error cuadrado y estado. Se elige dónde guardar. UTF-8 con BOM, coma delimitadora y punto decimal; conserva filas inválidas con valores vacíos y estado explícito en la comparación.
- RMSE, MSE, NMSE por energía y R². Si hay muestras inválidas, no se presenta un resultado parcial como global. NMSE no se define con objetivo nulo; R² no se define para objetivo constante.
- **Mejorar árbol**: búsqueda local de constantes y simplificaciones. Trabaja en segundo plano, muestra progreso y permite cancelar. Solo acepta una mejora global (o el mismo error con menos nodos), validada en todas las muestras. No garantiza descubrir cualquier estructura ni demuestra generalización fuera del conjunto. Si se editan las entradas durante la búsqueda, su resultado no se aplica.

## Las cuatro mutaciones

Abre la pestaña **Las 4 mutaciones**. El árbol actual aparece en **Antes** y la propuesta en **Después**. Naranja identifica lo afectado antes del cambio; azul identifica lo afectado después. Se comparan RMSE, MSE, NMSE, R² y cobertura.

1. **Mutación de hojas.** Elige una hoja y sustituye solo su valor por otro terminal válido (número finito, x, pi o e). El resto de la estructura permanece. Ejemplo: `(x-2)` → `(x-5)`.
2. **Mutación de operadores internos.** Sustituye una operación por otra del mismo número de hijos: binario por binario o unario por unario. Las ramas permanecen. Ejemplo: `(x-2)` → `(x*2)`; `sen(x)` → `cos(x)`. No se admite cambiar `+` por `sen` porque tienen distinta aridad.
3. **Switching.** Intercambia los subárboles completos izquierdo y derecho de un nodo binario; conserva el operador. Ejemplo: `(x-2)` → `(2-x)`. También se puede aplicar al nodo raíz. En `+` y `*`, o con ramas idénticas, puede conservar el mismo resultado; se informa esta situación. No es un intercambio de etiquetas sueltas.
4. **Rama aleatoria.** Sustituye un subárbol por uno nuevo al azar. **La raíz también se puede elegir**: en ese caso se genera un árbol completamente nuevo. La altura disponible para la rama es `altura_máxima - profundidad_del_nodo`. El presupuesto es `150 - nodos_que_permanecen_fuera_de_la_rama`. La generación aleatoria usa como máximo altura 6 por rama para mantener legibilidad, siempre respetando un límite elegido menor.

### Elegir el nodo y aplicar

- Marca **Nodo aleatorio entre los compatibles** para elegir automáticamente un nodo adecuado.
- Para elegirlo tú, selecciónalo en la lista o pulsa el nodo del árbol **Antes**. La selección desmarca el modo aleatorio. **Volver a raíz** selecciona la raíz.
- Opcionalmente escribe un nuevo valor de hoja u operador. Si está vacío, se elige uno aleatorio. Este campo solo se usa en hojas y operadores.
- Pulsa uno de los cuatro botones para **previsualizar**. El árbol actual no cambia todavía.
- **Aplicar esta mutación** la convierte en el nuevo individuo y actualiza laboratorio, gráfica y recorridos. **Descartar** conserva el original. **Deshacer último cambio** recupera el individuo anterior.
- Una mutación no se filtra por error: puede mejorar, empeorar o conservar el ajuste. Los dominios inválidos se indican en cobertura; no se ocultan. No se puede aplicar una vista previa si las entradas cambiaron; hay que generarla de nuevo.
- Las funciones son nodos de un solo hijo izquierdo. Switching requiere dos hijos. Las mutaciones rechazan selecciones incompatibles y operadores de distinta aridad.

## Métricas de la foto

MSE = Σ(y−ŷ)²/n; RMSE = √MSE; NMSE = Σ(y−ŷ)²/Σy².

R² = 1−Σ(y−ŷ)²/Σ(y−ȳ)², con ȳ = Σy/n. Esta NMSE usa energía del objetivo, no varianza; no equivale a 1−R². R² puede ser negativo. Se usa aritmética de doble precisión.

Para el ejemplo inicial, RMSE ≈ 1.158556 y R² ≈ 0.978429. El ajuste de los coeficientes puede alcanzar los de la referencia, con error cero en las muestras. No es una garantía para cualquier árbol.

## Estructura

- `app.py`: aplicación de escritorio y controles.
- `widgets.py`: dibujo nativo de árboles y gráfica.
- `expression.py`: nodos inmutables, analizador, recorridos, evaluación y generación.
- `symbols.py`: biblioteca central de símbolos, alias, aridad y operaciones.
- `mutations.py`: las cuatro mutaciones, selección de nodo y registro antes/después.
- `analysis.py`: métricas, CSV y mejora local.
- `tests/`: pruebas del núcleo y pruebas opcionales de interfaz.
- `datos/`: CSV de ejemplo conservados de la versión previa.
- `ejemplos_mutaciones.json`: ejemplos reproducibles de las cuatro mutaciones.

## Pruebas

Desde esta carpeta:

```bash
python3 -m unittest discover -s tests -v
```

Las pruebas de interfaz se omiten normalmente. En Linux con Xvfb instalado, pueden ejecutarse en una pantalla virtual aislada:

```bash
xvfb-run -a env ARBOL_GUI_TEST=1 python3 -m unittest discover -s tests -v
```

Se prueban precedencia, potencias, dominios, recorridos, coma decimal, 20001 muestras, fórmulas, CSV, mejora y cancelación; además, hojas, aridad, switching completo, reemplazo de raíz y límites en secuencias de mutaciones. La interfaz verifica previsualizar/aplicar/descartar/deshacer y que editar datos invalide una propuesta pendiente.


## CSV y comportamiento de la pantalla de mutaciones

El botón **CSV objetivo (x,y)** genera exactamente dos columnas: x son las muestras del intervalo y paso; y es la función objetivo evaluada en cada x. **CSV con errores** añade la estimación del árbol y sus errores. Las mutaciones cambian la estimación, no la función objetivo ni los datos x,y de referencia.

Al previsualizar o aplicar una mutación se permanece en **Las 4 mutaciones**. Después de aplicar, los árboles original y mutado y su tabla comparativa permanecen visibles con el indicador **APLICADA**. La propuesta ya no puede aplicarse otra vez sin preparar una nueva. Los errores de entrada se informan en esa misma pestaña, sin enviarte automáticamente al laboratorio.

La aplicación usa solo módulos de la biblioteca estándar de Python y los archivos .py del proyecto. Tkinter es la interfaz estándar de Python y utiliza el componente Tcl/Tk del sistema; no se usan NumPy, pandas, matplotlib, frameworks web ni paquetes de pip. Los algoritmos de árboles, mutaciones y métricas están implementados en el proyecto.


## Evolución en vivo: las cuatro mutaciones trabajando

Abre **Evolución en vivo** y pulsa **Iniciar evolución**. El objetivo y las muestras x,y se fijan al comenzar; no se reescribe la fórmula objetivo. La expresión actual del laboratorio es el individuo inicial.

- **Gráfica:** verde = mejor individuo encontrado; naranja = objetivo; morado = propuesta del intento actual. Las propuestas rechazadas también se dibujan. La escala sigue al objetivo y al mejor, por lo que una propuesta extrema puede quedar recortada. Su error completo aparece en el historial.
- **Árboles:** muestran el padre seleccionado y la propuesta, con los cambios resaltados.
- **Curva inferior:** RMSE del mejor frente al número de intentos. No aumenta: se conserva el mejor individuo.
- **Historial y contadores:** tipo de mutación, nodo/rama, RMSE propuesto, mejor RMSE y decisión. Puedes revisar las filas con la barra de desplazamiento.
- **Pausar / continuar:** deja terminar y mostrar una evaluación en curso y luego espera. **Un paso** evalúa una sola propuesta y queda en pausa. Si no hay una ejecución activa, inicia una nueva ejecución en modo paso a paso.
- **Detener:** conserva el último mejor árbol mostrado y cancela las evaluaciones pendientes. El mejor se va aplicando automáticamente en el laboratorio: gráfica, recorridos, métricas y CSV de comparación siguen disponibles al detener la evolución. Puedes usar Deshacer para recuperar un mejor individuo anterior.
- **Espera visible:** pausa en milisegundos entre intentos, adicional al tiempo de cálculo. Valor inicial 350 ms. Con 0 se trabaja a la velocidad que permite la evaluación.
- **Intentos:** entre 4 y 2000, valor inicial 200. Se detiene al alcanzar el límite o el RMSE objetivo, después de revisar los cuatro tipos al menos una vez. Un tipo sin nodos compatibles se registra como omitido y no se fuerza una estructura inválida.
- **Semilla:** permite repetir una ejecución con los mismos datos, individuo inicial y parámetros. La configuración de la ejecución queda fijada al iniciarla. Si editas las entradas del laboratorio, la ejecución se detiene sin sobrescribir tus cambios.

### Criterio para usar las mutaciones

Cada bloque revisa hojas, operadores, switching y rama aleatoria. Tras el primer bloque, el orden prioriza la tasa de mejoras observada; en estancamiento se da prioridad a las ramas nuevas.

1. **Hojas:** principalmente recorre constantes numéricas y prueba decrementos/incrementos; continúa en una dirección mientras mejora y reduce el paso (1, 0.1, 0.01, 0.001) tras revisar las constantes. También permite reemplazos aleatorios de terminales. No copia coeficientes de la fórmula objetivo: recibe únicamente sus muestras.
2. **Operadores internos:** cambia la operación por otra de igual aridad, conservando las ramas.
3. **Switching:** prioriza nodos no conmutativos y ramas distintas para evitar intercambios sin efecto; si solo hay nodos conmutativos, se prueba y se registra el resultado.
4. **Ramas nuevas:** favorece cambios locales y, tras estancarse, permite reemplazar la raíz para explorar otra estructura. Respeta altura restante y límite de nodos.

La evaluación utiliza **todas** las muestras. El mejor solo se sustituye si baja el MSE global o mantiene el mismo error con menos nodos. Se mantiene además un archivo de hasta 10 propuestas finitas que permite explorar desde otros padres, sin perder el mejor. Las propuestas con cobertura incompleta o desbordamiento nunca desplazan a un individuo de error global finito. Una mutación no compatible se omite explícitamente.

Esto es una búsqueda evolutiva basada en mutaciones, con conservación del mejor, no una garantía de encontrar el óptimo ni una validación fuera de los datos usados. No se obliga a conservar una mutación mala solo para que cambie la gráfica.

En una verificación con semilla 42, el ejemplo inicial `6+10*cos(7.23*x^3)` frente al objetivo de la foto, intervalo [-10,10], paso 0.001 y límite 200, pasó de RMSE 1.1585559561 a 0 en 105 intentos. Se evaluaron hojas 27 veces y cada uno de los otros tres tipos 26 veces. Solo las hojas aportaron mejoras en este ejemplo; los otros tipos se evaluaron y se rechazaron. No se usó el botón de mejora local para obtener ese resultado.

Archivos nuevos: `evolution.py` (motor independiente) y `evolution_ui.py` (interfaz y controles). Todo utiliza módulos estándar de Python, sin paquetes externos.


## Actualización al cambiar una ecuación

Las ecuaciones y los campos de intervalo, paso y altura actualizan automáticamente el laboratorio y la vista de evolución unos 450 ms después de dejar de escribir. Enter y **Generar / calcular error** siguen disponibles para actualizar inmediatamente. Durante la edición automática no se completan paréntesis ni se modifica lo que estás escribiendo; el completado de paréntesis sigue disponible al generar explícitamente.

Si la ecuación o los parámetros no son válidos, aparece un mensaje que identifica el campo y se retiran las gráficas antiguas. Al corregirlos, las gráficas vuelven a aparecer automáticamente.

Si hay una evolución activa, editar sus entradas la detiene antes de cargar los nuevos datos. La gráfica de evolución muestra entonces la ecuación actual, sin mezclar el historial ni las curvas del experimento anterior. Pulsa **Iniciar evolución** para una nueva búsqueda. Los cambios que el propio motor aplica a su mejor individuo no detienen la evolución ni programan un recálculo adicional.
