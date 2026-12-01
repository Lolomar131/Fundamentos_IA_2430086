# Guía paso a paso para ejecutar Formica

Simulador de una hormiga que busca alimento y después llega a una meta. Permite visualizar búsqueda por anchura (BFS) y profundidad (DFS), con interfaz PyQt6 y agentes de CrewAI.

## 1. Qué necesitas

- Una computadora con Linux o Windows y escritorio gráfico.
- Python 3.12: es la versión utilizada para verificar esta práctica.
- Conexión a Internet para descargar las dependencias la primera vez.
- Para el motor CrewAI: una clave de API de OpenAI válida, acceso al modelo configurado y saldo disponible. Las consultas pueden tener costo.

**Puedes ejecutar y probar el juego en modo Local sin clave de API.** Una vez instaladas las dependencias, ese modo funciona sin Internet. El modo Local no ejecuta agentes de CrewAI.

## 2. Extrae el proyecto

Descomprime `Hormigas_PyQt_CrewAI.zip` en una carpeta de tu computadora. Entra en la carpeta `Hormigas` que contiene `main.py`, `requirements.txt` e `iniciar.sh`.

No ejecutes el proyecto dentro del archivo ZIP. La ruta puede ser distinta en cada computadora; no necesitas usar la ruta del autor.

## 3. Ejecutar en Linux

### Opción rápida

1. Abre la carpeta `Hormigas` en el explorador de archivos.
2. Abre una terminal dentro de esa carpeta.
3. Ejecuta:

```bash
bash iniciar.sh
```

El lanzador crea un entorno `.venv`, instala las dependencias si faltan y abre la ventana. La primera ejecución puede tardar varios minutos porque CrewAI tiene varias dependencias. Espera hasta que termine la instalación.

Para abrir el programa las siguientes veces, usa el mismo comando.

### Opción manual

Desde la terminal, dentro de la carpeta `Hormigas`:

```bash
python3 --version
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

Si Ubuntu o Debian indican que falta el módulo `venv`, instala los paquetes necesarios y repite los comandos:

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip
```

Comprueba que `python3 --version` muestra la versión de Python que quieres utilizar. No uses `sudo pip install` para instalar las dependencias del proyecto.

## 4. Ejecutar en Windows

1. Instala Python 3.12 y su lanzador `py`, si todavía no están instalados.
2. Abre la carpeta `Hormigas` y una terminal de PowerShell dentro de ella.
3. Ejecuta cada línea por separado:

```powershell
py -3.12 --version
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Para las siguientes ejecuciones basta con abrir PowerShell en esa carpeta y ejecutar:

```powershell
.\.venv\Scripts\python.exe main.py
```

Estos comandos usan directamente el Python del entorno; no necesitas activar scripts de PowerShell. El archivo `iniciar.sh` es para Linux.

## 5. Primera prueba: modo Local

1. Selecciona **Local · sin API** en el motor de búsqueda.
2. Selecciona **Anchura · BFS** o **Profundidad · DFS**.
3. En el selector de terreno, elige rocas, alimento, meta o inicio y haz clic en una celda para colocarlos.
4. Arrastra la hormiga y suéltala en una celda libre para cambiar el inicio. Inicio, alimento y meta deben estar en celdas distintas.
5. Haz clic en **Iniciar exploración**.
6. Observa cómo se exploran las celdas y luego la hormiga recorre el camino hasta el alimento. Después realiza otra búsqueda desde el alimento hasta la meta.
7. Usa **Pausar**, **Paso**, **Continuar**, el control de ritmo o **Reiniciar**.

Un clic sobre una roca la quita; el clic derecho también borra obstáculos. **Limpiar obstáculos** elimina todas las rocas. Si no existe un camino, el programa lo indica.

Las celdas azules representan la exploración del algoritmo y las verdes la ruta encontrada. Durante la exploración la hormiga permanece en el origen del tramo; después recorre la ruta. BFS encuentra el camino con menos movimientos; DFS puede encontrar uno más largo.

## 6. Activar los agentes de CrewAI

### Opción A: desde la ventana

1. Pulsa **Configurar LLM**.
2. Introduce tu clave de API de OpenAI en el campo de contraseña.
3. Mantén el modelo predeterminado `openai/gpt-4o-mini`, o escribe otro modelo de OpenAI al que tenga acceso tu cuenta con formato `openai/nombre-del-modelo`.
4. Pulsa **Usar en esta sesión**.
5. Selecciona **CrewAI · agentes con LLM** como motor.
6. Pulsa **Iniciar exploración** y espera a que terminen las tareas de los agentes. Después se reproducirá la animación.

La clave introducida en la ventana se conserva solo durante esa sesión y no se guarda en un archivo. Configurar una clave no comprueba su validez; la autenticación se comprueba al consultar el proveedor.

### Opción B: mediante un archivo .env

1. Copia `.env.example` dentro de la misma carpeta.
2. Renombra la copia como `.env` (sin `.txt` al final).
3. Ábrela con un editor de texto y escribe:

```dotenv
OPENAI_API_KEY=tu_clave_real
CREWAI_MODEL=openai/gpt-4o-mini
```

4. Guarda el archivo y abre de nuevo el programa.
5. Selecciona el motor CrewAI e inicia la exploración.

El programa carga automáticamente `.env` al abrirse. Las variables ya definidas en la terminal tienen prioridad sobre el archivo. **No compartas el archivo .env con tu clave.** Cada persona debe configurar su propia clave.

CrewAI utiliza dos agentes: uno busca alimento y el otro busca la meta. Cada agente tiene una herramienta que ejecuta el BFS o DFS real; el modelo no inventa las rutas. Para usar este motor necesitas conexión durante la consulta.

## 7. Resolver problemas frecuentes

| Mensaje o problema | Qué hacer |
| --- | --- |
| `OPENAI_API_KEY is required` o falta una clave | Abre **Configurar LLM**, introduce tu clave o elige el modo Local. |
| Clave rechazada / autenticación | Revisa que la clave sea válida y no tenga espacios adicionales. |
| Sin saldo o cuota | Revisa el saldo y los límites de la cuenta del proveedor, o usa Local. |
| Límite de consultas | Espera un momento antes de volver a intentar. |
| Error de conexión o tiempo de espera | Revisa Internet e inténtalo de nuevo. |
| `ModuleNotFoundError` | Instala `requirements.txt` con el Python del entorno y ejecuta con ese mismo Python. |
| No se reconoce `py` o `python3` | Revisa la instalación de Python y abre una terminal nueva. |
| Error de plataforma Qt / no abre la ventana | Ejecuta desde una sesión de escritorio gráfico; revisa el mensaje de terminal para identificar una biblioteca del sistema faltante. |
| No existe camino | Quita obstáculos o mueve el alimento o la meta. No es un error del programa. |

Mientras CrewAI consulta el modelo, espera a que termine antes de cerrar la aplicación. Reiniciar detiene la animación, pero no cancela una consulta al proveedor que ya está en curso.

## 8. Ejecutar las pruebas

Dentro de la carpeta `Hormigas`, en Linux:

```bash
.venv/bin/python -m unittest discover -s tests -v
```

En PowerShell de Windows:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Las nueve pruebas verifican búsquedas y manejo de configuración; no hacen consultas de pago al modelo. La interfaz fue comprobada por separado y las herramientas de CrewAI se verificaron con la consulta al LLM simulada. Una consulta real requiere tu propia clave y saldo.

## 9. Comprimir y compartir

**La forma más sencilla es compartir el ZIP limpio que acompaña esta guía.** Ya contiene el código, las pruebas y las instrucciones.

Si quieres crear un ZIP nuevo después de modificar el proyecto:

1. Crea una carpeta nueva llamada `Hormigas` en otro lugar.
2. Copia únicamente estos archivos y la carpeta `tests` sin su caché:

```text
Hormigas/
├── main.py
├── search.py
├── crew_agents.py
├── configuration.py
├── requirements.txt
├── iniciar.sh
├── README.md
├── GUIA_DE_EJECUCION.md
├── VERIFICACION.md
├── .env.example
├── .gitignore
└── tests/
    ├── test_search.py
    └── test_configuration.py
```

3. No copies `.venv`, `__pycache__`, archivos `.pyc` ni tu `.env` real.
4. Comprime esa carpeta nueva con el explorador de archivos y comparte el ZIP.
5. Indica a quien lo reciba que empiece por **GUIA_DE_EJECUCION.md**.

El entorno `.venv` debe crearse en la computadora de cada persona. No hace falta enviar las bibliotecas instaladas ni tu clave de API.
