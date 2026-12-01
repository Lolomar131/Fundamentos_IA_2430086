# Clasificación KNN con datos artificiales

La imagen describe k vecinos más cercanos (KNN): para una observación nueva se calcula la distancia euclidiana a cada dato de entrenamiento, se ordenan las distancias, se eligen los k vecinos más cercanos y se predice por voto mayoritario.

Aunque arriba aparecen otros nombres de modelos, el diagrama y los cuatro pasos corresponden a KNN. Los símbolos representan tres clases y los ejes representan dos características.

## Diseño del ejemplo

- 300 observaciones artificiales creadas con `sklearn.datasets.make_blobs`.
- Dos variables numéricas (`x1`, `x2`) y tres clases (`0`, `1`, `2`).
- 210 observaciones de entrenamiento y 90 de prueba, con división estratificada.
- `k=5`, distancia euclidiana y voto uniforme.
- Semilla 42 para repetir los resultados.
- El conjunto de prueba se reserva para evaluar: no se utiliza para entrenar ni elegir k.
- Las coordenadas se generan para ilustrar la foto; no se recuperan de ella.

Para un punto x y un dato de entrenamiento xi:

`d(x, xi) = sqrt((x1 - xi1)**2 + (x2 - xi2)**2)`

Se usa la distancia directa porque ambas variables se generan en la misma escala. Con características reales de unidades distintas, conviene ajustar un escalador únicamente con los datos de entrenamiento.

## Ejecutar

```bash
pip install scikit-learn matplotlib
python ejemplo_knn.py
```

## Archivos generados

- `entrenamiento.csv`: identificador, dos variables y clase.
- `prueba.csv`: identificador, dos variables, clase real y predicción.
- `vecinos_consulta.csv`: los cinco vecinos del primer punto de prueba, ordenados por distancia.
- `resultados.json`: exactitud, matriz de confusión, métricas por clase y votos del ejemplo.
- `grafica_knn.png`: regiones de clasificación, conjunto de prueba y vecinos de una consulta.

La exactitud mide la fracción de aciertos. En la matriz de confusión, las filas son las clases reales y las columnas las clases predichas. Los resultados de este ejercicio sintético no demuestran rendimiento con datos reales.

Documentación: [make_blobs](https://scikit-learn.org/stable/modules/generated/sklearn.datasets.make_blobs.html) y [KNeighborsClassifier](https://scikit-learn.org/stable/modules/generated/sklearn.neighbors.KNeighborsClassifier.html).
