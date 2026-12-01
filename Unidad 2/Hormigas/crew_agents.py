"""Dos agentes reales de CrewAI, cada uno con una herramienta determinista."""
import os
from search import search


def run_crew(board, algorithm):
    from configuration import validate_llm
    model = validate_llm()
    # Importación diferida: el modo local no requiere CrewAI.
    from crewai import Agent, Task, Crew, Process, LLM
    from crewai.tools import tool
    results = {}

    @tool('buscar_alimento')
    def food_search() -> str:
        """Ejecuta el algoritmo seleccionado desde el inicio hasta el alimento."""
        result = search(board, board.start, board.food, algorithm)
        results['food'] = result
        return f'Alimento: camino={result.path}; exploradas={len(result.visited)}'

    @tool('buscar_meta')
    def goal_search() -> str:
        """Busca la meta desde el alimento únicamente si se consiguió el alimento."""
        if 'food' not in results:
            raise RuntimeError('Primero debe ejecutarse buscar_alimento')
        if not results['food'].path:
            return 'Alimento inaccesible; no se puede iniciar la segunda etapa.'
        result = search(board, board.food, board.goal, algorithm)
        results['goal'] = result
        return f'Meta: camino={result.path}; exploradas={len(result.visited)}'

    food_search.result_as_answer = True
    goal_search.result_as_answer = True
    llm = LLM(model=model, temperature=0, timeout=45, max_retries=1)
    common = dict(llm=llm, allow_delegation=False, max_iter=4, verbose=True)
    explorer = Agent(role='Exploradora de alimento', goal='Encontrar alimento evitando obstáculos',
                     backstory='Hormiga exploradora que utiliza una herramienta de búsqueda en grafos.',
                     tools=[food_search], **common)
    navigator = Agent(role='Navegante a la meta', goal='Llegar a la meta después de recoger alimento',
                      backstory='Hormiga navegante que continúa desde el alimento encontrado.',
                      tools=[goal_search], **common)
    first = Task(description=f'Ejecuta buscar_alimento obligatoriamente. Algoritmo: {algorithm}.',
                 expected_output='Resultado real de la herramienta buscar_alimento.', agent=explorer)
    second = Task(description='Ejecuta buscar_meta obligatoriamente. Respeta el resultado de la primera etapa.',
                  expected_output='Resultado real de la herramienta buscar_meta.', agent=navigator, context=[first])
    Crew(agents=[explorer, navigator], tasks=[first, second], process=Process.sequential,
         verbose=True, memory=False).kickoff()
    if 'food' not in results or (results['food'].path and 'goal' not in results):
        raise RuntimeError('Los agentes no ejecutaron las herramientas requeridas. Consulta la terminal o usa modo local.')
    return [results[k] for k in ('food', 'goal') if k in results]
