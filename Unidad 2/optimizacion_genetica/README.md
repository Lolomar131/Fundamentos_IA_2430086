# Optimización de funciones con algoritmos genéticos

Conversión a Python del proyecto y del apéndice B de las imágenes proporcionadas.
El original es **C++**, aunque la petición lo llama C. El motor, la interfaz y las
exportaciones utilizan exclusivamente la biblioteca estándar. No ejecutar `pip install`.
El código está en esta carpeta, separado de la aplicación anterior de grafos.

## Ejecutar y ver las generaciones

Desde la carpeta principal del proyecto:

```bash
python3 optimizacion_genetica/main.py
```

1. Selecciona una función. Se cargan su dominio y número de variables.
2. Ajusta población, generaciones, tolerancia, cruce, mutación, elitismo y semilla.
   Las probabilidades son fracciones entre 0 y 1: `0.4` significa 40 %.
3. Pulsa **Calcular / reiniciar**. Se muestra la evolución mientras se calcula.
4. Al terminar, usa Inicio, Anterior, Siguiente, Fin, la barra o **▶ / Pausa**.
   Puedes detener el cálculo y revisar el historial parcial.
5. Activa **Mostrar padres → hijos** para ver la descendencia entre generaciones.
   La tabla muestra cada individuo, coordenadas, objetivo, padres y origen;
   selecciona una fila para consultar sus bits.
6. **Exportar JSON + CSV** guarda todas las generaciones calculadas, incluyendo
   la población inicial (generación 0), sin depender de la generación visible.

En una variable, la gráfica muestra `f(x)` y los individuos sobre la curva.
En dos variables muestra puntos `(x₁,x₂)` sobre un mapa del valor objetivo.
Con más variables permite elegir dos ejes: los puntos son una **proyección** y el
fondo es un **corte**, fijando las otras coordenadas en el mejor individuo actual.
El fondo más oscuro representa valores mejores dentro de ese corte. No representa
todos los valores posibles de las coordenadas ocultas.

La gráfica de estadísticas muestra mejor, media y peor **objetivo original**.
En minimización, un valor mejor es más bajo. La diversidad es la fracción de
cromosomas distintos en la población; no mide distancia entre individuos.

La interfaz necesita Tkinter y una sesión gráfica. Tkinter está disponible en
este equipo. Algunos sistemas distribuyen Python sin ese componente; el modo
de consola permite ejecutar el motor en ellos sin instalar paquetes, pero no
muestra la interfaz gráfica.

## Análisis de las páginas

Las páginas 152–156 definen un algoritmo genético clásico:

- **Genotipo:** una cadena binaria por variable.
- **Fenotipo:** valores reales obtenidos al decodificar cada cadena.
- **Evaluación:** valor de la función en el fenotipo.
- **Selección:** ruleta proporcional a una aptitud no negativa.
- **Cruce:** intercambio de segmentos a partir de un punto por variable.
- **Mutación:** inversión independiente de cada bit.
- **Elitismo:** preservación de los mejores individuos entre generaciones.

La población inicial se genera al azar. Después se repiten selección, cruce,
mutación y evaluación hasta alcanzar el número de generaciones. No es un método
que garantice el óptimo global: distintos parámetros y semillas pueden producir
resultados distintos. La tolerancia especifica la **resolución del cromosoma**,
no una garantía sobre el error del óptimo encontrado.

Para un intervalo `[a,b]` y tolerancia `ε`:

```text
L = ceil(log₂(1 + (b−a)/ε)), con un mínimo de un bit
entero = Σ bit[i] × 2ⁱ
x = a + (b−a) × entero / (2ᴸ−1)
```

Esto incluye ambos extremos del intervalo. El primer bit es el menos
significativo, como en `bin_dec` del libro. En varias variables cada una tiene
su propio cromosoma y longitud. La interfaz aplica un intervalo común a todas;
el motor acepta intervalos distintos por variable.

El apéndice implementa tres casos concretos: maximizar la función exponencial
en `[0,32]`, minimizar `−|x sin(√|x|)|` en `[-250,250]` y minimizar
`−Σ xᵢ sin(√|xᵢ|)` en `[0,100]`. Esta traducción unifica las tres variantes en
un motor parametrizado e incluye además las funciones de las páginas teóricas.
Se usan radianes para todas las funciones trigonométricas.

## Correspondencia con C++

| Original | Python |
|---|---|
| `TGenes`, `Tvec_genes` | Tuplas de bits, una por variable |
| `TIndividuo` | `Individuo`, registro inmutable |
| `TPoblacion` | Tupla de individuos |
| Parámetros de `main` | `Parametros` y controles / argumentos |
| `poblacion_inicial`, `genera_indiv` | Métodos con los mismos nombres |
| `adaptacion`, `decod`, `bin_dec` | Evaluación y decodificación |
| `revisar_adap_mini` | `revisar_adaptacion`, válido para min y max |
| `seleccion` | Ruleta y elección de padres |
| `reproduccion`, `cruce`, `mutacion` | Métodos del motor |
| `evaluacion` | Estadísticas e instantánea de la generación |
| `rand`, `srand` | `random.Random(semilla)` independiente por ejecución |
| `new[]`, `delete[]`, referencias | Colecciones y retorno de valores de Python |

## Correcciones respecto al código impreso

Esta es una traducción funcional corregida, no una reproducción literal de sus
errores. La secuencia de números aleatorios tampoco coincide con `rand()` de C++.

1. **Minimización y ruleta.** Las páginas teóricas proponen
   `1.05*cmax − g(x)`, mientras el apéndice utiliza un incremento del 1 %.
   Si `cmax` es negativo, multiplicarlo puede producir pesos negativos.
   Además, el listado compara a veces `aptitud` con un máximo de
   `aptitud_bruta`. Aquí se calcula `max(g) − g` en cada generación, con un
   margen positivo del 1 % del rango. Para maximizar valores negativos se
   desplazan los valores respecto al mínimo. Si todos son iguales, la ruleta
   es uniforme. Se normalizan previamente para reducir desbordamientos.
2. **Elitismo.** El listado intenta mantener una lista de élite sin desplazar
   correctamente sus elementos. Aquí se ordena la población y se conservan
   los `floor(N × proporción)` mejores, al menos uno si la proporción es
   positiva. `0` desactiva el elitismo. Las copias seleccionadas para reproducirse
   no heredan protección; sólo se protegen los supervivientes reservados.
3. **Cruce.** La expresión impresa puede elegir `L+1`, fuera del cromosoma, y
   reutiliza un punto para varias parejas. Aquí cada pareja y variable toma
   un punto entre `1` y `L−1`; con un bit se conservan las cadenas.
4. **Reemplazo.** En maximización aparece una comparación `<` que favorece
   hijos peores para padres de élite; en minimización se mezclan magnitudes
   originales y transformadas. Aquí la élite se copia intacta y los restantes
   puestos se cubren con descendientes, sin esas comparaciones inconsistentes.
5. **Mejor individuo.** Inicializar el mejor valor en cero falla si todos los
   objetivos son negativos. Aquí se usa `min` o `max` sobre la población real.
6. **Ruleta acumulada.** El listado consulta el vector antes de comprobar el
   límite. Aquí se usa búsqueda binaria y el último acumulado se fija en 1.
7. **Validación.** Se revisan intervalos, probabilidades, tamaños y resultados
   finitos; los errores numéricos muestran un mensaje en lugar de valores falsos.

## Fórmulas que requieren atención

La cuarta función de minimización de la imagen parece escrita como
`5 + exp(0.5πx²) − exp(0.1x cos(πx))`. Esa lectura **no concuerda** con el
mínimo `−5.39204` en `23.9901` indicado debajo: la primera exponencial crece
enormemente y desborda el `float` de Python cerca del extremo del intervalo.
Se incluye como **fórmula dudosa**, con la transcripción literal, y se rechazan
evaluaciones que desbordan. No se inventa un coseno u otro término para forzar
el resultado publicado; hace falta una imagen más clara o una corrección de
la fórmula para usarla en todo `[0,25]`.

La función multivariable con `sin²⁰` conserva el índice `(i+1)` impreso, con
`i=1,…,n`; no se cambia por otra variante. La función escalar del apéndice
`−|x sin(√|x|)|` tiene simetría: pueden aparecer soluciones tanto positivas
como negativas. La multivariable utiliza **otro signo**, `−Σxᵢsin(√|xᵢ|)`,
sin valor absoluto alrededor de cada producto.

## Ejemplos en consola

```bash
python3 optimizacion_genetica/main.py --sin-gui --funcion max_ackley --poblacion 120 --generaciones 160 --mutacion 0.01 --salida optimizacion_genetica/resultados_max
python3 optimizacion_genetica/main.py --sin-gui --funcion min_abs --poblacion 120 --generaciones 160 --mutacion 0.01 --salida optimizacion_genetica/resultados_min
python3 optimizacion_genetica/main.py --sin-gui --funcion min_multi --variables 3 --poblacion 120 --generaciones 160 --mutacion 0.01 --salida optimizacion_genetica/resultados_multi
```

Para repetir una ejecución, conserva todos los parámetros y la misma semilla.
Para estudiar un parámetro, mantén los demás y compara varias semillas con
elitismo activado y desactivado. Un único ensayo no basta para atribuir la
mejora a un parámetro.

## Generalizar a tu propia función

```python
from motor import AlgoritmoGenetico, Parametros

def objetivo(x):
    return (x[0] - 2)**2 + (x[1] + 1)**2

p = Parametros(intervalos=((-5, 5), (-3, 3)), modo="min",
               poblacion=100, generaciones=150, semilla=42)
motor = AlgoritmoGenetico(objetivo, p)
motor.ejecutar()
motor.exportar("mi_experimento")
```

Ejecuta este ejemplo desde esta carpeta. Para añadir una función al selector,
crea una entrada en `FUNCIONES` con nombre, modo, dominio, dimensiones,
fórmula y función evaluadora. No se ejecutan fórmulas con `eval`.

## Pruebas

Desde la carpeta principal:

```bash
python3 -m unittest discover -s optimizacion_genetica -p test_motor.py -v
```

Comprueban decodificación y resolución, ruleta con objetivos negativos o iguales,
elitismo, historial inmutable, parentesco, poblaciones impares, cromosomas de un
bit, reproducción por semilla, exportación y las tres variantes del apéndice.
El historial completo reside en memoria: población y generaciones muy grandes
aumentan el tiempo y el espacio requeridos.
