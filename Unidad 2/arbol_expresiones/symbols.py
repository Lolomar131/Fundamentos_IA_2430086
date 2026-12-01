"""Biblioteca central de símbolos. Ángulos en radianes; % es resto."""
from dataclasses import dataclass
import math
import operator

@dataclass(frozen=True)
class Symbol:
    token: str
    label: str
    name: str
    arity: int
    apply: object
    precedence: int = 0
    aliases: tuple = ()
    internal: bool = False

SYMBOLS = (
    Symbol('+', '+', 'Suma', 2, operator.add, 1),
    Symbol('-', '−', 'Resta', 2, operator.sub, 1),
    Symbol('*', '×', 'Multiplicación', 2, operator.mul, 2),
    Symbol('/', '÷', 'División', 2, operator.truediv, 2),
    Symbol('%', '%', 'Resto (signo del dividendo)', 2, math.fmod, 2),
    Symbol('^', '^', 'Potencia', 2, math.pow, 4),
    Symbol('neg', '−', 'Negación', 1, operator.neg, 3, internal=True),
    Symbol('raiz', '√', 'Raíz cuadrada', 1, math.sqrt, aliases=('sqrt',)),
    Symbol('ln', 'ln', 'Logaritmo natural', 1, math.log),
    Symbol('sen', 'sen', 'Seno', 1, math.sin, aliases=('sin',)),
    Symbol('cos', 'cos', 'Coseno', 1, math.cos),
    Symbol('tan', 'tan', 'Tangente', 1, math.tan),
    Symbol('log', 'log', 'Logaritmo base 10', 1, math.log10),
    Symbol('abs', 'abs', 'Valor absoluto', 1, abs),
    Symbol('exp', 'exp', 'Exponencial', 1, math.exp),
)
BY_TOKEN = {key: symbol for symbol in SYMBOLS for key in (symbol.token, *symbol.aliases)}
BINARY = tuple(s for s in SYMBOLS if s.arity == 2)
UNARY = tuple(s for s in SYMBOLS if s.arity == 1)
TERMINALS = ('x', 'pi', 'e', '0', '1', '2', '3', '4', '5', '6', '7', '8', '9', '0.5', '1.5')

def safe_apply(symbol, *args):
    try:
        value = float(symbol.apply(*args))
        return value if math.isfinite(value) else math.nan
    except (ValueError, ZeroDivisionError, OverflowError):
        return math.nan
