"""Las cuatro mutaciones de programación genética, con trazabilidad de la rama."""
from dataclasses import dataclass
import random
from expression import Node, walk, get_node, replace, validate, random_tree, is_number, MAX_NODES
from symbols import BY_TOKEN, SYMBOLS, TERMINALS

KINDS = {
    'leaf': '1 · Mutación de hojas',
    'operator': '2 · Operadores internos',
    'switch': '3 · Switching',
    'branch': '4 · Rama aleatoria (incluye raíz)',
}

@dataclass(frozen=True)
class Mutation:
    before: Node
    after: Node
    kind: str
    path: tuple
    affected_before: tuple
    affected_after: tuple
    description: str


def path_name(path):
    return 'raíz' if not path else 'raíz → ' + ' → '.join('izq.' if p == 0 else 'der.' for p in path)


def eligible(tree, kind):
    if kind not in KINDS:
        raise ValueError('Tipo de mutación desconocido.')
    return [(p, n) for p, n in walk(tree) if
            kind == 'branch' or (kind == 'leaf' and not n.children) or
            (kind == 'operator' and n.children) or (kind == 'switch' and len(n.children) == 2)]


def mutate(tree, kind, max_height=6, path=None, rng=None, leaf_value=None, operator=None, branch=None):
    validate(tree, max_height)
    rng = rng or random.Random()
    options = eligible(tree, kind)
    if not options:
        raise ValueError('No hay nodos compatibles con esta mutación en el árbol actual.')
    if path is None:
        path, target = rng.choice(options)
    else:
        path = tuple(path)
        target = get_node(tree, path)
        if path not in {p for p, _ in options}:
            raise ValueError('Selecciona una hoja para hojas, un operador para operadores o un nodo de dos hijos para switching. Cualquier nodo sirve para una rama nueva.')
    before_paths = (path,)
    after_paths = (path,)
    if kind == 'leaf':
        same = lambda a, b: a == b or is_number(a) and is_number(b) and float(a) == float(b)
        choices = [value for value in TERMINALS if not same(value, target.value)]
        value = str(leaf_value) if leaf_value is not None else rng.choice(choices)
        if value not in ('x', 'pi', 'e') and not is_number(value):
            raise ValueError('Una hoja válida es x, pi, e o un número finito.')
        if same(value, target.value):
            raise ValueError('El nuevo valor de la hoja debe ser diferente.')
        new = Node(value)
        description = f'Hoja {target.value} → {value}. Se conserva la estructura.'
    elif kind == 'operator':
        choices = [s.token for s in SYMBOLS if s.arity == len(target.children) and s.token != target.value]
        value = BY_TOKEN.get(operator).token if operator in BY_TOKEN else operator
        value = value if operator is not None else rng.choice(choices)
        if value not in choices:
            raise ValueError('El operador debe ser distinto y conservar el número de hijos (aridad).')
        new = Node(value, target.children)
        description = f'Operador {target.value} → {value}, con {len(target.children)} hijo(s). Se conservan sus ramas.'
    elif kind == 'switch':
        new = Node(target.value, (target.children[1], target.children[0]))
        before_paths = tuple(p for p, _ in walk(tree) if p[:len(path)] == path and len(p) > len(path))
        description = 'Se intercambian los subárboles completos: izquierdo ↔ derecho. El operador permanece.'
        if target.children[0] == target.children[1]:
            description += ' Las ramas son idénticas: el intercambio no cambia el árbol.'
        elif target.value in ('+', '*'):
            description += ' Esta operación es conmutativa: puede conservar el mismo resultado.'
    else:
        remaining_height = max_height - len(path)
        budget = MAX_NODES - tree.size + target.size
        if branch is not None:
            new = validate(branch, remaining_height)
            if new.size > budget:
                raise ValueError('La nueva rama excede el presupuesto de nodos.')
        else:
            for _ in range(30):
                new = random_tree(remaining_height, budget, rng)
                if new != target:
                    break
            else:
                new = Node('0' if target.value != '0' else 'x')
        before_paths = tuple(p for p, _ in walk(tree) if p[:len(path)] == path)
        description = f'Se reemplaza una rama de {target.size} nodo(s) por una nueva de {new.size}; altura disponible {remaining_height}.'
        if not path:
            description += ' La rama elegida es la RAÍZ: se sustituye el árbol completo.'
    result = validate(replace(tree, path, new), max_height)
    if kind in ('switch', 'branch'):
        after_paths = tuple(p for p, _ in walk(result) if p[:len(path)] == path and (kind == 'branch' or len(p) > len(path)))
    return Mutation(tree, result, kind, path, before_paths, after_paths,
                    f'{KINDS[kind]} · {path_name(path)} — {description}')
