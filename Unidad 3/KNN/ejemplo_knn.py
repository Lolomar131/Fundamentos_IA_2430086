"""Ejemplo reproducible del KNN del pizarrón.

Instalar: pip install scikit-learn matplotlib
Ejecutar: python ejemplo_knn.py
Los resultados se guardan junto a este archivo.
"""
from pathlib import Path
import csv
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Presentación visual de la copia 2430086.
plt.rcParams.update({"figure.facecolor": "#eef2ff", "axes.facecolor": "#ffffff",
    "axes.edgecolor": "#a5b4cc", "axes.labelcolor": "#1e293b",
    "text.color": "#1e293b", "xtick.color": "#475569", "ytick.color": "#475569",
    "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "bold",
    "grid.color": "#cbd5e1", "lines.linewidth": 2.2})

from matplotlib.colors import ListedColormap
from sklearn.datasets import make_blobs
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, classification_report

OUT = Path(__file__).resolve().parent
K = 5  # Elección ilustrativa; no se ajusta usando el conjunto de prueba.

# Dos variables y tres clases, como los círculos, cuadrados y triángulos.
# Son datos nuevos inspirados en el esquema, no coordenadas extraídas de la foto.
X, y = make_blobs(n_samples=300, n_features=2,
                  centers=[[-2, -1], [2, -1], [0, 3]],
                  cluster_std=1.15, random_state=42)
ids = np.arange(len(y))
X_train, X_test, y_train, y_test, id_train, id_test = train_test_split(
    X, y, ids, test_size=0.30, stratify=y, random_state=42)

# Las dos variables sintéticas tienen la misma escala: distancia euclidiana directa.
modelo = KNeighborsClassifier(n_neighbors=K, metric="euclidean", weights="uniform")
modelo.fit(X_train, y_train)
y_pred = modelo.predict(X_test)

def guardar_csv(nombre, cabecera, filas):
    with (OUT / nombre).open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(cabecera)
        writer.writerows(filas)

guardar_csv("entrenamiento.csv", ["id", "x1", "x2", "clase"],
            ((int(i), *x, int(c)) for i, x, c in zip(id_train, X_train, y_train)))
guardar_csv("prueba.csv", ["id", "x1", "x2", "clase_real", "clase_predicha"],
            ((int(i), *x, int(c), int(p)) for i, x, c, p in zip(id_test, X_test, y_test, y_pred)))

# Reproduce los cuatro pasos del pizarrón para el primer caso de prueba.
consulta = X_test[0]
distancias = np.sqrt(np.sum((X_train - consulta) ** 2, axis=1))
indices = np.argsort(distancias)[:K]
votos = np.bincount(y_train[indices], minlength=3)
prediccion_manual = int(np.argmax(votos))
assert prediccion_manual == int(y_pred[0])
assert set(id_train).isdisjoint(id_test)
guardar_csv("vecinos_consulta.csv", ["orden", "id_entrenamiento", "x1", "x2", "clase", "distancia"],
            ((j, int(id_train[i]), *X_train[i], int(y_train[i]), distancias[i])
             for j, i in enumerate(indices, 1)))

resultados = {"n_total": len(y), "n_entrenamiento": len(y_train),
              "n_prueba": len(y_test), "k": K,
              "exactitud": accuracy_score(y_test, y_pred),
              "matriz_confusion": confusion_matrix(y_test, y_pred).tolist(),
              "consulta": {"id": int(id_test[0]), "x": consulta.tolist(),
                           "clase_real": int(y_test[0]), "prediccion": prediccion_manual,
                           "votos_clases_0_1_2": votos.tolist()},
              "reporte": classification_report(y_test, y_pred, output_dict=True)}
(OUT / "resultados.json").write_text(json.dumps(resultados, indent=2, ensure_ascii=False), encoding="utf-8")

colores = ["#4f46e5", "#d97706", "#0284c7"]
marcas = ["o", "s", "^"]
fig, axes = plt.subplots(2, 1, figsize=(10, 11), constrained_layout=True)
lo, hi = X.min(axis=0) - 1, X.max(axis=0) + 1
xx, yy = np.meshgrid(np.linspace(lo[0], hi[0], 240), np.linspace(lo[1], hi[1], 240))
zz = modelo.predict(np.c_[xx.ravel(), yy.ravel()]).reshape(xx.shape)
axes[0].contourf(xx, yy, zz, levels=[-0.5, 0.5, 1.5, 2.5], cmap=ListedColormap(colores), alpha=0.12)
for c in range(3):
    for ax in axes:
        m = y_train == c
        ax.scatter(X_train[m, 0], X_train[m, 1], c=colores[c], marker=marcas[c],
                   s=26, alpha=0.6, label=f"Clase {c}: entrenamiento")
    m = y_test == c
    axes[0].scatter(X_test[m, 0], X_test[m, 1], c=colores[c], marker=marcas[c],
                    s=52, edgecolors="black", linewidths=0.8, label=f"Clase {c}: prueba")
errores = y_test != y_pred
axes[0].scatter(X_test[errores, 0], X_test[errores, 1], marker="x", c="crimson", s=110, label="Error de clasificación")
for i in indices:
    axes[1].plot([consulta[0], X_train[i, 0]], [consulta[1], X_train[i, 1]], color="crimson", lw=1.2)
axes[1].scatter(X_train[indices, 0], X_train[indices, 1], s=160, facecolors="none", edgecolors="crimson", label="5 vecinos más cercanos")
axes[1].scatter(*consulta, marker="*", s=230, c="black", label=f"Consulta → clase {prediccion_manual}")
axes[0].set_title(f"KNN: k={K} | Exactitud en prueba: {resultados['exactitud']:.1%}")
axes[1].set_title(f"Voto mayoritario: {votos.tolist()} (clases 0, 1, 2)")
for ax in axes:
    ax.set(xlabel="x1", ylabel="x2", xlim=(lo[0], hi[0]), ylim=(lo[1], hi[1]))
    ax.grid(alpha=0.15)
    ax.legend(fontsize=7, loc="upper right")
fig.savefig(OUT / "grafica_knn.png", dpi=160)
plt.close(fig)
print(f"Entrenamiento: {len(y_train)} | Prueba: {len(y_test)}")
print(f"Exactitud: {resultados['exactitud']:.2%}")
print("Matriz de confusión (filas: real, columnas: predicha):")
print(confusion_matrix(y_test, y_pred))
print(f"Consulta: {consulta}; votos: {votos}; predicción: {prediccion_manual}")
