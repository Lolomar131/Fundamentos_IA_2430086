# Verificación de la actualización visual y LLM

- Nueve pruebas unitarias aprobadas: BFS/DFS, orden alimento-meta, destinos inaccesibles, configuración ausente, mensajes de autenticación y saldo, y ocultación de claves.
- PyQt6 en modo offscreen: render, revisión visual, recorrido completo, reinicio, arrastre/drop y trabajador local.
- Diálogo LLM: cancelación sin lanzar trabajador y clave guardada solo en variables de la sesión. Ventana mínima 1080 × 800 comprobada.
- CrewAI 1.15.28: construcción real de agentes/tareas y herramientas, con kickoff simulado.
- No se realizó una consulta real al proveedor: requiere clave válida y saldo del usuario.

El error del registro era OPENAI_API_KEY is required. Ahora se valida antes de crear los agentes y se ofrece la configuración en la interfaz.
