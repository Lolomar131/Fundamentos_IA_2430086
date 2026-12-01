"""Métricas de error, CSV y mejora local del árbol (solo biblioteca estándar)."""
from dataclasses import dataclass
import csv
import math
from expression import Node, compile_tree, sample, parse, serialize, walk, replace, validate, is_number

@dataclass(frozen=True)
class Row:
    x: float
    y: float
    estimated: float
    error: float
    squared: float
    status: str

@dataclass(frozen=True)
class Comparison:
    rows: tuple
    metrics: dict


def safe_sum(values):
    try:
        return math.fsum(values)
    except (OverflowError, ValueError):
        return math.inf


def compare_data(data, candidate):
    predict = compile_tree(candidate)
    rows = []
    for x, y in data:
        estimate = predict(x)
        error = y - estimate
        squared = error * error
        status = ('objetivo_no_finito' if not math.isfinite(y) else
                  'estimacion_no_finita' if not math.isfinite(estimate) else
                  'desbordamiento' if not math.isfinite(squared) else 'valido')
        rows.append(Row(x, y, estimate, error, squared, status))
    valid = [row for row in rows if row.status == 'valido']
    n = len(valid)
    sse = safe_sum(row.squared for row in valid)
    energy = safe_sum(row.y * row.y for row in valid)
    constant = n and all(row.y == valid[0].y for row in valid)
    mean = valid[0].y if constant else safe_sum(row.y / n for row in valid) if n else None
    sst = 0.0 if constant else safe_sum((row.y - mean) * (row.y - mean) for row in valid) if n else None
    mse = sse / n if n and math.isfinite(sse) else None
    return Comparison(tuple(rows), {
        'total': len(rows), 'valid': n, 'invalid': len(rows) - n,
        'complete': n == len(rows) and mse is not None,
        'mse': mse, 'rmse': math.sqrt(mse) if mse is not None else None,
        'nmse': sse / energy if n and energy > 0 and math.isfinite(energy) and math.isfinite(sse) else None,
        'r2': 1 - sse / sst if n >= 2 and sst > 0 and math.isfinite(sst) and math.isfinite(sse) else None,
        'sse': sse, 'energy': energy, 'sst': sst, 'mean': mean,
    })


def compare(reference, candidate, start, end, step):
    return compare_data(sample(reference, start, end, step), candidate)


def write_csv(path, comparison, kind='comparison'):
    """UTF-8 con BOM, coma delimitadora, punto decimal; no se omiten filas."""
    number = lambda x: (0.0 if x == 0 else x) if math.isfinite(x) else ''
    with open(path, 'w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['x', 'y'] if kind == 'reference' else
                        ['x', 'y', 'y_estimado', 'error', 'error_absoluto', 'error_cuadrado', 'estado'])
        for row in comparison.rows:
            if kind == 'reference':
                writer.writerow([number(row.x), number(row.y)])
            else:
                valid = row.status == 'valido'
                writer.writerow([number(row.x), number(row.y), number(row.estimated),
                                 number(row.error) if valid else '', number(abs(row.error)) if valid else '',
                                 number(row.squared) if valid else '', row.status])


def simplify(tree):
    children = tuple(simplify(child) for child in tree.children)
    node = Node(tree.value, children)
    if not children:
        return node
    if all(not child.children and is_number(child.value) for child in children):
        value = compile_tree(node)(0)
        if math.isfinite(value):
            return Node(repr(value))
    a = children[0]
    b = children[1] if len(children) > 1 else None
    numeric = lambda child, value: child is not None and not child.children and is_number(child.value) and float(child.value) == value
    if tree.value in ('+', '-') and numeric(b, 0):
        return a
    if tree.value in ('*', '/', '^') and numeric(b, 1):
        return a
    if tree.value == '+' and numeric(a, 0) or tree.value == '*' and numeric(a, 1):
        return b
    return node


class Cancelled(Exception):
    pass


def improve(initial, data, max_height=6, progress=None, cancelled=None):
    """Búsqueda local: constantes y simplificación, validada en TODAS las muestras.

    No utiliza la expresión objetivo: recibe únicamente una lista de pares x,y.
    """
    if not data or any(not math.isfinite(y) for _, y in data):
        raise ValueError('El objetivo debe ser finito en todas las muestras para mejorar el árbol.')
    cancelled = cancelled or (lambda: False)
    progress = progress or (lambda *_: None)
    def loss(tree):
        function = compile_tree(tree)
        squares = []
        for x, y in data:
            error = y - function(x)
            value = error * error
            if not math.isfinite(value):
                return math.inf
            squares.append(value / len(data))
        return safe_sum(squares)
    best = validate(initial, max_height)
    score = loss(best)
    before = score
    count = 0
    def consider(proposal):
        nonlocal best, score, count
        if cancelled():
            raise Cancelled('Búsqueda cancelada; se conserva el árbol anterior.')
        try:
            validate(proposal, max_height)
            if len(serialize(proposal)) > 2000:
                return
            current = loss(proposal)
            if current < score or current == score and proposal.size < best.size:
                best, score = proposal, current
        except ValueError:
            pass
        count += 1
        if count % 8 == 0:
            progress(count, score)
    consider(simplify(best))
    if not math.isfinite(score):
        mean = safe_sum(y / len(data) for _, y in data)
        for text in ('x', format(mean, '.15g'), '0'):
            try:
                consider(parse(text, max_height))
            except ValueError:
                pass
    for scale in (1, .1, .01, .001):
        for _ in range(3):
            previous = score
            paths = [path for path, node in walk(best) if not node.children and is_number(node.value)][:12]
            for path in paths:
                current = best
                for index in path:
                    current = current.children[index]
                center = float(current.value)
                for direction in (-1, 1):
                    value = format(center + direction * scale, '.12g')
                    consider(replace(best, path, Node(value)))
            if score == previous:
                break
    consider(simplify(best))
    if cancelled():
        raise Cancelled('Búsqueda cancelada; se conserva el árbol anterior.')
    return {'tree': best, 'before': before, 'after': score, 'evaluations': count,
            'improved': score < before or score == before and best.size < initial.size}
