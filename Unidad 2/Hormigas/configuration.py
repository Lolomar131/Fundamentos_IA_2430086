"""Configuración explícita: la clave no se guarda desde la interfaz."""
import os
from pathlib import Path


def load_environment():
    env_path = Path(__file__).with_name('.env')
    if env_path.exists():
        from dotenv import load_dotenv
        load_dotenv(env_path, override=False)


def validate_llm():
    load_environment()
    if not os.getenv('OPENAI_API_KEY', '').strip():
        raise ValueError('Falta tu clave de API. Abre «Configurar LLM» e introduce una clave válida, o utiliza el motor local.')
    model = os.getenv('CREWAI_MODEL', 'openai/gpt-4o-mini').strip()
    if not model.startswith('openai/'):
        raise ValueError('Esta interfaz utiliza OpenAI. Escribe el modelo como openai/nombre-del-modelo.')
    return model


def friendly_error(exc):
    message = str(exc)
    low = message.lower()
    if 'api_key is required' in low or 'falta tu clave' in low:
        return 'Falta tu clave de API. Abre «Configurar LLM» o utiliza el motor local.'
    if '401' in low or 'incorrect api key' in low or 'authentication' in low:
        return 'La clave fue rechazada. Revisa tu clave de API en «Configurar LLM».'
    if 'insufficient_quota' in low or 'billing' in low:
        return 'La cuenta de API no tiene saldo o cuota disponible. Revisa la facturación del proveedor o usa el motor local.'
    if '429' in low or 'rate limit' in low:
        return 'Se alcanzó el límite de consultas. Espera un momento y vuelve a intentar.'
    if 'connection' in low or 'timeout' in low:
        return 'No se pudo conectar con el modelo. Revisa tu conexión e inténtalo de nuevo.'
    key = os.getenv('OPENAI_API_KEY', '')
    if key: message = message.replace(key, '[clave oculta]')
    return message[:700]
