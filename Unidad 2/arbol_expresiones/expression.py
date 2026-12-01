"""Árboles inmutables, analizador seguro, evaluación y generación aleatoria."""
from dataclasses import dataclass
import math
import random
import re
from symbols import BY_TOKEN, BINARY, UNARY, TERMINALS, safe_apply

MAX_NODES = 150
MAX_POINTS = 100001
DEFAULT_REFERENCE = '6.87+11*cos(7.23*x^3)'
DEFAULT_CANDIDATE = '6+10*cos(7.23*x^3)'

@dataclass(frozen=True)
class Node:
    value: str
    children: tuple = ()

    @property
    def height(self):
        return 0 if not self.children else 1 + max(c.height for c in self.children)

    @property
    def size(self):
        return 1 + sum(c.size for c in self.children)

    @property
    def label(self):
        return BY_TOKEN[self.value].label if self.value in BY_TOKEN else {'pi': 'π'}.get(self.value, self.value)


def decimal(text):
    text = str(text).strip()
    if not re.fullmatch(r'[+-]?(?:\d+(?:[.,]\d*)?|[.,]\d+)(?:e[+-]?\d+)?', text, re.I):
        raise ValueError('Escribe un número: se admite 0.001 o 0,001, sin separadores de miles.')
    value = float(text.replace(',', '.'))
    if not math.isfinite(value):
        raise ValueError('El número debe ser finito.')
    return value


def validate_height(height):
    if isinstance(height, bool) or not isinstance(height, int) or not 0 <= height <= 12:
        raise ValueError('La altura máxima debe ser un entero entre 0 y 12.')
    return height


def is_number(value):
    try:
        return math.isfinite(float(value))
    except (ValueError, TypeError, OverflowError):
        return False


def validate(tree, max_height=6):
    validate_height(max_height)
    if tree.size > MAX_NODES:
        raise ValueError(f'El árbol supera {MAX_NODES} nodos.')
    if tree.height > max_height:
        raise ValueError(f'El árbol tiene altura {tree.height}; el máximo es {max_height}.')
    for _, node in walk(tree):
        symbol = BY_TOKEN.get(node.value)
        if symbol:
            if len(node.children) != symbol.arity:
                raise ValueError('El número de hijos no corresponde al operador.')
        elif node.children or (node.value not in ('x', 'pi', 'e') and not is_number(node.value)):
            raise ValueError(f'Hoja inválida: {node.value}')
    return tree


def parse(source, max_height=6):
    validate_height(max_height)
    if len(source) > 2000:
        raise ValueError('Usa hasta 2000 caracteres.')
    tokens, index = [], 0
    while index < len(source):
        char = source[index]
        if char.isspace():
            index += 1
            continue
        match = re.match(r'(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?|[a-z]+', source[index:], re.I)
        if match:
            token = match.group().lower()
            tokens.append(BY_TOKEN[token].token if token in BY_TOKEN else token)
            index += len(match.group())
        elif char in '+-*/%^()':
            tokens.append(char)
            index += 1
        else:
            raise ValueError(f'Símbolo no reconocido: {char}. Usa punto decimal dentro de las expresiones.')
    if not tokens:
        raise ValueError('Escribe una expresión.')
    cursor = 0
    def peek():
        return tokens[cursor] if cursor < len(tokens) else None
    def take():
        nonlocal cursor
        value = peek()
        cursor += 1
        return value
    def atom():
        token = take()
        if token is None:
            raise ValueError('Falta un número, x o una función.')
        if token == '(':
            child = expr()
            if take() != ')':
                raise ValueError('Falta cerrar un paréntesis ).')
            return child
        if token in ('x', 'pi', 'e') or is_number(token):
            return Node(token)
        symbol = BY_TOKEN.get(token)
        if symbol and symbol.arity == 1 and not symbol.internal:
            if take() != '(':
                raise ValueError(f'Escribe {token}(expresión).')
            child = expr()
            if take() != ')':
                raise ValueError(f'Falta cerrar {token} con ).')
            return Node(token, (child,))
        raise ValueError(f'Elemento inesperado: {token}')
    def unary():
        if peek() in ('+', '-'):
            sign = take()
            child = expr(3)
            if sign == '+':
                return child
            # Los números negativos son valores hoja válidos.
            if not child.children and is_number(child.value):
                return Node(repr(-float(child.value)))
            return Node('neg', (child,))
        return atom()
    def expr(minimum=1):
        left = unary()
        while True:
            symbol = BY_TOKEN.get(peek())
            if not symbol or symbol.arity != 2 or symbol.precedence < minimum:
                return left
            take()
            right = expr(symbol.precedence if symbol.token == '^' else symbol.precedence + 1)
            left = Node(symbol.token, (left, right))
    try:
        tree = expr()
        if cursor != len(tokens):
            raise ValueError(f'Elemento inesperado: {peek()}. Usa * para multiplicar.')
        return validate(tree, max_height)
    except RecursionError:
        raise ValueError('La expresión contiene demasiados niveles de agrupación.') from None


def complete_parentheses(source):
    balance = 0
    for char in source:
        balance += (char == '(') - (char == ')')
        if balance < 0:
            return source, False
    if 0 < balance <= 8:
        return source + ')' * balance, True
    return source, False


def compile_tree(tree):
    if tree.value == 'x':
        return lambda x: x
    if tree.value in ('pi', 'e'):
        value = getattr(math, tree.value)
        return lambda x: value
    symbol = BY_TOKEN.get(tree.value)
    if not symbol:
        value = float(tree.value)
        return lambda x: value
    left = compile_tree(tree.children[0])
    if symbol.arity == 1:
        return lambda x: safe_apply(symbol, left(x))
    right = compile_tree(tree.children[1])
    return lambda x: safe_apply(symbol, left(x), right(x))


def evaluate(tree, x):
    return compile_tree(tree)(x)


def serialize(tree):
    if not tree.children:
        return tree.value
    if tree.value == 'neg':
        return f'(-({serialize(tree.children[0])}))'
    if len(tree.children) == 1:
        return f'{tree.value}({serialize(tree.children[0])})'
    return f'({serialize(tree.children[0])}{tree.value}{serialize(tree.children[1])})'


def walk(tree, order='pre', path=()):
    if order not in ('pre', 'in', 'post'):
        raise ValueError('Recorrido desconocido.')
    if order == 'pre':
        yield path, tree
    if tree.children:
        yield from walk(tree.children[0], order, path + (0,))
    if order == 'in':
        yield path, tree
    if len(tree.children) == 2:
        yield from walk(tree.children[1], order, path + (1,))
    if order == 'post':
        yield path, tree


def get_node(tree, path):
    try:
        for index in path:
            tree = tree.children[index]
        return tree
    except (IndexError, TypeError):
        raise ValueError('El nodo seleccionado ya no existe.') from None


def replace(tree, path, branch):
    if not path:
        return branch
    index, *rest = path
    if index not in range(len(tree.children)):
        raise ValueError('Ruta de nodo inválida.')
    children = list(tree.children)
    children[index] = replace(children[index], tuple(rest), branch)
    return Node(tree.value, tuple(children))


def sample(tree, start, end, step):
    span = end - start
    if not all(math.isfinite(v) for v in (start, end, span)) or span <= 0:
        raise ValueError('El final del intervalo debe ser mayor que el inicio; ambos deben ser finitos.')
    if not math.isfinite(step) or step <= 0:
        raise ValueError('El paso debe ser mayor que cero.')
    ratio = span / step
    if not math.isfinite(ratio) or ratio > MAX_POINTS:
        raise ValueError(f'Intervalo y paso superan {MAX_POINTS} puntos. Aumenta el paso.')
    segments = max(1, math.ceil(ratio - 16 * math.ulp(1.0) * max(1, ratio)))
    if segments + 1 > MAX_POINTS:
        raise ValueError(f'El máximo es {MAX_POINTS} puntos.')
    function = compile_tree(tree)
    data = [(start, function(start))]
    for i in range(1, segments):
        x = start + i * step
        if not data[-1][0] < x < end:
            raise ValueError('El paso es demasiado pequeño para la precisión de este intervalo.')
        data.append((x, function(x)))
    data.append((end, function(end)))
    return data


def random_tree(max_height=6, max_nodes=150, rng=None, require_x=False):
    validate_height(max_height)
    if max_nodes < 1:
        raise ValueError('Se necesita al menos un nodo disponible.')
    rng = rng or random.Random()
    def build(height, budget, root=False):
        if height == 0 or budget == 1 or (not root and rng.random() < .3):
            return Node(rng.choice(TERMINALS))
        options = list(UNARY) + (list(BINARY) if budget >= 3 else [])
        symbol = rng.choice(options)
        if symbol.arity == 1:
            return Node(symbol.token, (build(height - 1, budget - 1),))
        left_budget = rng.randint(1, budget - 2)
        left = build(height - 1, left_budget)
        right = build(height - 1, budget - 1 - left.size)
        return Node(symbol.token, (left, right))
    tree = build(min(max_height, 6), min(max_nodes, 127), root=True)
    if require_x and not any(node.value == 'x' for _, node in walk(tree)):
        path = next(path for path, node in walk(tree) if not node.children)
        tree = replace(tree, path, Node('x'))
    return validate(tree, max_height)
