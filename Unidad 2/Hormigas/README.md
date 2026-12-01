# Formica: hormigas, PyQt6 y CrewAI

Práctica en Python: la hormiga primero busca alimento y luego busca la meta. La cuadrícula representa un grafo: cada celda libre es un vértice y sus cuatro vecinos son aristas de costo 1. No hay diagonales.

## Instalación y ejecución (Linux, Python 3.10–3.13)

```bash
cd '/home/jose/Escritorio/Practicas de Said/Hormigas'
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

Si falta venv en Ubuntu, instala el paquete python3-venv desde el administrador de paquetes. PyQt requiere una sesión gráfica. Para probar únicamente el modo local basta instalar PyQt6.

## Uso

1. Selecciona Anchura (BFS) o Profundidad (DFS).
2. Selecciona un motor: Local o CrewAI.
3. Coloca obstáculos, alimento, meta e inicio usando el selector y clics. Otro clic sobre un obstáculo lo quita; clic derecho también lo borra.
4. Arrastra la hormiga y suéltala en una celda libre para cambiar el inicio. Alimento, inicio y meta deben ser distintos.
5. Pulsa Iniciar búsqueda. Azul muestra el orden de exploración; verde muestra el camino reconstruido. La hormiga recorre ese camino, recoge el alimento y repite la búsqueda hacia la meta.
6. Usa Pausar, Paso, Continuar o Reiniciar. El deslizador controla milisegundos entre eventos: menor intervalo significa mayor velocidad.

El tablero se bloquea durante la ejecución. Reiniciar detiene la animación y conserva el diseño. Si el alimento es inaccesible no se intenta ir a la meta. Si la meta es inaccesible se informa después de recoger el alimento. La meta puede explorarse o atravesarse en el primer tramo sin terminar la misión; solo se completa después del alimento.

## Mis propios agentes de CrewAI

`crew_agents.py` crea dos instancias de `Agent` con roles, objetivos e historias propios:

- **Exploradora de alimento:** ejecuta la herramienta `buscar_alimento` con inicio → alimento.
- **Navegante a la meta:** recibe el contexto de la primera tarea y ejecuta `buscar_meta` con alimento → meta. La herramienta impide avanzar si no se encontró alimento.

Dos `Task` y una `Crew` con `Process.sequential` coordinan la misión. Las herramientas llaman al algoritmo real en `search.py`; el LLM coordina las llamadas y no inventa rutas. La interfaz utiliza únicamente los resultados calculados por las herramientas. Si el agente omite una herramienta requerida se muestra un error, sin sustituir silenciosamente CrewAI por el modo local. El trabajo de CrewAI ocurre en un QThread para mantener la ventana receptiva. Los agentes calculan primero y después la interfaz reproduce la exploración y el recorrido.

Para activar CrewAI, abre «Configurar LLM» e introduce tu clave. También puedes configurar las variables en la terminal antes de abrir la aplicación:

```bash
read -rsp 'Clave de API: ' OPENAI_API_KEY; echo
export OPENAI_API_KEY
export CREWAI_MODEL='openai/gpt-4o-mini'
python main.py
```

Selecciona **CrewAI • agentes con LLM**. Necesitas una clave válida, conexión y saldo en el proveedor; las consultas pueden tener costo. La aplicación carga automáticamente el archivo `.env` de esta carpeta, si existe. También puedes introducir la clave en «Configurar LLM» dentro de la ventana; se conserva únicamente durante esa sesión. Las variables ya exportadas tienen prioridad sobre `.env`. No publiques tu clave. Local ejecuta los mismos algoritmos sin LLM y no representa una ejecución de CrewAI.

## Algoritmos y estructura

BFS utiliza una cola FIFO y garantiza un camino con el menor número de movimientos en este grafo sin pesos. DFS utiliza una pila LIFO y puede encontrar una ruta más larga. Ambos registran padres para reconstruir el camino y marcan celdas descubiertas para evitar ciclos. El orden preferido es arriba, derecha, abajo, izquierda; DFS inserta los vecinos en orden inverso para respetarlo. Cada etapa inicia una búsqueda nueva, por lo que puede volver a pasar por celdas del primer tramo.

- `main.py`: interfaz, arrastrar y soltar, hilo y animación con QTimer.
- `search.py`: tablero, BFS, DFS y misión local.
- `crew_agents.py`: agentes, tareas y herramientas de CrewAI.
- `tests/test_search.py`: pruebas de caminos, obstáculos y destinos inaccesibles.

Las estadísticas muestran celdas expandidas y tamaño de la frontera después de cada expansión. Durante la exploración la hormiga permanece en el origen del tramo: las celdas azules representan el algoritmo, no movimientos físicos. Después recorre las aristas del camino encontrado.

## Pruebas

```bash
python3 -m unittest discover -s tests -v
```

Referencias oficiales utilizadas:
- https://docs.crewai.com/en/concepts/agents
- https://docs.crewai.com/en/concepts/tools
- https://docs.crewai.com/en/concepts/processes

## Error OPENAI_API_KEY is required

Indica que no se configuró una clave de API. Ahora, al iniciar con CrewAI sin clave se abre la configuración antes de crear los agentes; cancelar mantiene el tablero listo. La selección del motor por sí sola no hace consultas. Una clave rechazada, saldo insuficiente o problemas de conexión producen mensajes breves en español. No se puede validar una clave contra el proveedor sin realizar una consulta real.

## Diseño

Tema de jardín en tonos crema y verde, hormiga dibujada con QPainter, alimento como zanahoria, rocas, bandera de meta, panel lateral con métricas y dos etapas de misión. El panel tiene desplazamiento en ventanas pequeñas. El contador Pasos acumula movimientos reales de ambos tramos; las exploradas y la frontera corresponden a la etapa actual.
