import numpy as np
import matplotlib.pyplot as plt

# Presentación visual de la copia 2430086.
plt.rcParams.update({"figure.facecolor": "#eef2ff", "axes.facecolor": "#ffffff",
    "axes.edgecolor": "#a5b4cc", "axes.labelcolor": "#1e293b",
    "text.color": "#1e293b", "xtick.color": "#475569", "ytick.color": "#475569",
    "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "bold",
    "grid.color": "#cbd5e1", "lines.linewidth": 2.2})


# ============================================================
# CONFIGURACIÓN DEL ALGORITMO
# ============================================================

PREC = 0.001          # Separación entre los valores posibles de x.
TAM_POB = 80          # Número de individuos en cada generación.
GENERACIONES = 100   # Número de veces que evoluciona la población.
PROB_MUTACION = 0.15  # Cada hijo tiene 15 % de probabilidad de mutar.

# Representamos cada individuo con un entero entre 0 y 1000.
# Para convertirlo al valor real de x, multiplicamos por PREC:
# individuo = 100  ->  x = 100 * 0.001 = 0.100
LIMITE = round(1.0 / PREC)

# Generador de números aleatorios.
# La semilla 42 permite repetir el mismo experimento.
rng = np.random.default_rng(42)


# ============================================================
# FUNCIÓN QUE QUEREMOS MAXIMIZAR
# ============================================================

def f1(x):
    """Calcula f1(x) para un número o un arreglo de valores."""
    return np.sin(5 * np.pi * x)**6 * np.exp(
        -2 * np.log(2) * ((x - 0.1) / 0.8)
    )


# ============================================================
# 1. INICIAR POBLACIÓN ALEATORIAMENTE
# ============================================================

def iniciar_poblacion():
    """
    Crea TAM_POB soluciones candidatas al azar.

    Cada individuo es un entero entre 0 y LIMITE, ambos incluidos.
    Pueden existir individuos repetidos.
    """
    return rng.integers(0, LIMITE + 1, size=TAM_POB)


# ============================================================
# 2 Y 7. EVALUAR POBLACIÓN
# ============================================================

def evaluar(pob):
    """
    Convierte los individuos a valores de x y calcula su aptitud.

    La aptitud indica qué tan buena es una solución.
    Como buscamos un máximo, una aptitud mayor es mejor.

    El resultado mantiene el orden de la población:
    aptitudes[i] corresponde a pob[i].
    """
    valores_x = pob * PREC
    return f1(valores_x)


# ============================================================
# 4. SELECCIÓN
# ============================================================

def seleccion(pob, aptitudes):
    """
    Selecciona padres mediante torneos de tres candidatos.

    En cada torneo:
    1. Se eligen tres posiciones al azar.
    2. Se comparan sus aptitudes.
    3. Se selecciona al individuo con mayor aptitud.

    Un individuo puede ganar varios torneos y aparecer repetido.
    """
    seleccionados = []

    for _ in range(TAM_POB):
        # Los índices son posiciones dentro del arreglo pob.
        candidatos = rng.integers(0, len(pob), size=3)

        # argmax devuelve la posición de la mayor aptitud
        # dentro de los tres candidatos.
        posicion_ganador = np.argmax(aptitudes[candidatos])

        # Recuperamos su posición en la población original.
        indice_ganador = candidatos[posicion_ganador]

        seleccionados.append(pob[indice_ganador])

    return np.array(seleccionados)


# ============================================================
# 5. REPRODUCCIÓN
# ============================================================

def reproduccion(pob):
    """
    Mezcla los padres y los cruza por parejas.

    El cruce combina sus valores usando un peso aleatorio alpha.
    Por ejemplo:
        padre1 = 100, padre2 = 300, alpha = 0.5
        hijo = 200, que representa x = 0.200

    Se redondea para mantener la representación entera.
    """
    padres = rng.permutation(pob)
    hijos = []

    # Avanzamos de dos en dos para formar parejas.
    for i in range(0, TAM_POB, 2):
        padre1 = padres[i]

        # El módulo permite formar la última pareja si
        # el tamaño de población fuera impar.
        padre2 = padres[(i + 1) % TAM_POB]

        alpha = rng.random()  # Peso entre 0 y 1.

        hijo1 = round(alpha * padre1 + (1 - alpha) * padre2)
        hijo2 = round(alpha * padre2 + (1 - alpha) * padre1)

        hijos.extend([hijo1, hijo2])

    # Conservamos exactamente TAM_POB hijos.
    return np.array(hijos[:TAM_POB], dtype=int)


# ============================================================
# 6. MUTACIÓN
# ============================================================

def mutacion(pob):
    """
    Cambia algunos individuos por valores aleatorios nuevos.

    Cada individuo tiene PROB_MUTACION de probabilidad de cambiar.
    La mutación permite explorar otras regiones del intervalo.
    """
    pob = pob.copy()

    # Arreglo de True/False: True indica que el individuo mutará.
    mutar = rng.random(len(pob)) < PROB_MUTACION

    # Reemplazamos únicamente los individuos elegidos.
    # mutar.sum() cuenta cuántos valores True existen.
    pob[mutar] = rng.integers(
        0, LIMITE + 1, size=mutar.sum()
    )

    return pob


# ============================================================
# ALGORITMO GENÉTICO PRINCIPAL
# ============================================================

def algoritmo_genetico():
    """
    Ejecuta el algoritmo y devuelve:
        pob: población final en representación entera.
        mejor_x: mejor x encontrado durante toda la ejecución.
        mejor_aptitud: f1(mejor_x).
        historial: mejor aptitud acumulada por generación.
    """

    # Begin
    pob = iniciar_poblacion()  # 1. Iniciar población.
    aptitudes = evaluar(pob)   # 2. Evaluar población.
    generacion = 0

    # Registrar la mejor solución de la población inicial.
    indice_mejor = np.argmax(aptitudes)
    mejor = pob[indice_mejor]
    mejor_aptitud = float(aptitudes[indice_mejor])

    # La posición 0 del historial corresponde a la población inicial.
    historial = [mejor_aptitud]

    # 3. Mientras no se cumpla la condición de parada.
    # Aquí paramos cuando llegamos a GENERACIONES.
    while generacion < GENERACIONES:
        pob = seleccion(pob, aptitudes)  # 4. Selección.
        pob = reproduccion(pob)          # 5. Reproducción.
        pob = mutacion(pob)              # 6. Mutación.
        aptitudes = evaluar(pob)         # 7. Evaluación.

        # Revisar si apareció una solución mejor que las anteriores.
        indice_mejor = np.argmax(aptitudes)

        if aptitudes[indice_mejor] > mejor_aptitud:
            mejor = pob[indice_mejor]
            mejor_aptitud = float(aptitudes[indice_mejor])

        historial.append(mejor_aptitud)
        generacion += 1

    # 8. Fin Mientras.
    # 9. Obtener población y resultados.
    return pob, mejor * PREC, mejor_aptitud, historial
    # 10. Fin.


# ============================================================
# EJECUTAR Y MOSTRAR RESULTADOS
# ============================================================

pob, mejor_x, mejor_y, historial = algoritmo_genetico()

print(f"Mejor x encontrado: {mejor_x:.3f}")
print(f"f1(x): {mejor_y:.6f}")

# Convertir la población final a valores reales de x.
poblacion_final_x = pob * PREC


# ============================================================
# GRÁFICAS
# ============================================================

# Estos puntos sirven para dibujar la función.
# El algoritmo genético realiza su búsqueda con su propia población.
xt = np.linspace(0, 1, LIMITE + 1)

fig, ax = plt.subplots(2, 1, figsize=(10, 8), constrained_layout=True)

# Primera gráfica: función y mejor solución encontrada.
ax[0].plot(xt, f1(xt), color="#4f46e5", label="f₁(x)")
ax[0].scatter(
    mejor_x, mejor_y,
    color="red",
    s=70,
    label=f"Mejor x = {mejor_x:.3f}",
    zorder=3
)
ax[0].set_title("Mejor solución encontrada")
ax[0].set_xlabel("x")
ax[0].set_ylabel("f₁(x)")
ax[0].legend()

# Segunda gráfica: mejor resultado acumulado.
ax[1].plot(range(len(historial)), historial, color="#0284c7")
ax[1].set_title("Mejor aptitud encontrada hasta cada generación")
ax[1].set_xlabel("Generación")
ax[1].set_ylabel("f₁(x)")

for eje in ax:
    eje.grid(True, alpha=0.3)

fig.suptitle("Búsqueda evolutiva / 2430086", fontsize=16, fontweight="bold")
plt.show()