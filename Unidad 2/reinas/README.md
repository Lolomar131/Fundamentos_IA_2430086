# N Reinas · Optimización combinatoria

Aplicación educativa en español, sin dependencias ni instalación. Permite visualizar cómo un algoritmo de backtracking coloca y retira reinas en un tablero configurable de 1 × 1 hasta 14 × 14.

## Abrir en Visual Studio Code

1. Descomprime el ZIP si descargaste el proyecto empaquetado.
2. En VS Code selecciona **Archivo → Abrir carpeta** y abre `reinas-vscode`. También puedes abrir `reinas.code-workspace`.
3. Abre `index.html` en tu navegador con doble clic desde el explorador de archivos. Funciona directamente, sin servidor.
4. Opcional: en VS Code pulsa **F5** y selecciona Chrome o Edge, si tienes ese navegador instalado. Otra opción es usar la extensión Live Server y su botón **Go Live**.

Con la terminal y el comando `code` disponible: `code reinas.code-workspace`.

## Controles

- **Tamaño del tablero:** cambia N; inicia una búsqueda nueva.
- **Iniciar / Pausar / Continuar:** reproduce o detiene la animación.
- **Paso:** pausa y muestra un solo evento (intento, colocación, retiro o resultado).
- **Velocidad:** cinco niveles; Máxima procesa hasta 40 eventos por fotograma.
- **Reiniciar:** limpia el tablero y los contadores.
- **Encontrar solución directamente:** completa la búsqueda por bloques sin esperar la animación. Reiniciar o cambiar N cancela esta búsqueda.

Amarillo indica un intento seguro; rojo señala un intento en conflicto y las reinas que lo atacan. El vector refleja únicamente las reinas ya colocadas. El algoritmo busca la primera solución, no enumera todas. Para N = 2 y N = 3 muestra que no hay solución; para N = 1 coloca una reina.

## Modelo: vector con repetición

Representamos un candidato mediante x = (x₁, …, xₙ). El índice i corresponde a la fila y el valor xᵢ a la columna, de 1 a N. El espacio de candidatos permite repetición: contiene Nᴺ vectores. Los vectores válidos satisfacen para toda pareja i ≠ j:

- xᵢ ≠ xⱼ: columnas distintas.
- |xᵢ − xⱼ| ≠ |i − j|: diagonales distintas.

Una reina por componente asegura una reina por fila. Las soluciones no repiten columnas, aunque el espacio original sí permite repetición. Backtracking poda los prefijos que ya violan las restricciones, en lugar de construir los Nᴺ vectores completos. Es un problema de satisfacción de restricciones; no se minimiza aquí una función de costo.

### Pseudocódigo

```text
buscar(fila):
  si fila = N: devolver solución
  para cada columna de 1 a N:
    mostrar intento
    si no ataca a una reina anterior:
      colocar reina y mostrar vector
      si buscar(fila + 1) encuentra solución: terminar
      retirar reina y mostrar retroceso
  devolver fracaso
```

## Archivos

- `index.html`: interfaz, controles y explicación matemática.
- `styles.css`: diseño adaptable a computadora y móvil.
- `solver.js`: generador de eventos del algoritmo, independiente de la interfaz. Internamente usa índices desde 0 y -1 para una fila vacía; la interfaz convierte a índices desde 1.
- `app.js`: animación, vector, contadores y controles.
- `.vscode/launch.json`: configuraciones de ejecución para navegadores.
- `test-solver.cjs`: validación del algoritmo con Node.js, sin paquetes externos.

## Validación opcional

Con Node.js instalado, ejecuta `node test-solver.cjs`. Comprueba soluciones de N = 1 a 14, los casos imposibles, las transiciones y los conflictos reportados.
