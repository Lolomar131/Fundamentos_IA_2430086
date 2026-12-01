"""Búsqueda evolutiva por las cuatro mutaciones; solo biblioteca estándar.

El mejor individuo es elitista. Un archivo pequeño de propuestas finitas permite
explorar desde otros padres sin perderlo. Cada propuesta usa todas las muestras.
"""
from dataclasses import dataclass
import math
import random
from analysis import compare_data
from expression import Node, is_number, serialize, validate
from mutations import KINDS, eligible, mutate

ORDER = ('leaf', 'operator', 'switch', 'branch')

@dataclass(frozen=True)
class Step:
    iteration: int
    kind: str
    mutation: object
    trial: object
    best_tree: Node
    best_result: object
    accepted: bool
    reason: str


class Evolution:
    def __init__(self, initial, data, max_height=6, seed=42, max_steps=200, target_rmse=.001):
        validate(initial, max_height)
        if not isinstance(max_steps, int) or not 4 <= max_steps <= 2000:
            raise ValueError('El número de intentos debe estar entre 4 y 2000.')
        if not math.isfinite(target_rmse) or target_rmse < 0:
            raise ValueError('El objetivo RMSE debe ser finito y no negativo.')
        if len(data) < 2 or any(not math.isfinite(x) or not math.isfinite(y) for x, y in data):
            raise ValueError('La evolución requiere al menos dos muestras y un objetivo finito en todo el intervalo.')
        self.data = tuple(data)
        self.max_height = max_height
        self.max_steps = max_steps
        self.target_rmse = target_rmse
        self.rng = random.Random(seed)
        self.best_tree = initial
        self.best_result = compare_data(data, initial)
        self.archive = [(self.score(self.best_result), initial)]
        self.iteration = 0
        self.counts = {kind: 0 for kind in ORDER}
        self.skipped = {kind: 0 for kind in ORDER}
        self.successes = {kind: 0 for kind in ORDER}
        self.reviewed = set()
        self.schedule = list(ORDER)
        self.stagnation = 0
        self.numeric_scale = 0
        self.numeric_cursor = 0
        self.numeric_direction = -1
        self.coordinate = None

    @staticmethod
    def score(result):
        return result.metrics['mse'] if result.metrics['complete'] else math.inf

    @property
    def finished(self):
        metrics = self.best_result.metrics
        return self.iteration >= self.max_steps or (len(self.reviewed) == 4 and metrics['complete'] and metrics['rmse'] <= self.target_rmse)

    def choose_parent(self, kind):
        if kind == 'leaf':
            return self.best_tree
        candidates = [(score, tree) for score, tree in self.archive if eligible(tree, kind)]
        if not candidates:
            return None
        if eligible(self.best_tree, kind) and self.rng.random() < .8:
            return self.best_tree
        return self.rng.choice(candidates[:6])[1]

    def propose(self, parent, kind):
        options = eligible(parent, kind)
        self.coordinate = None
        kwargs = {}
        if kind == 'leaf':
            numeric = [(path, node) for path, node in options if is_number(node.value)]
            if numeric and self.rng.random() < .85:
                self.numeric_cursor %= len(numeric)
                path, node = numeric[self.numeric_cursor]
                scale = (1, .1, .01, .001)[self.numeric_scale]
                value = float(node.value) + self.numeric_direction * scale
                text = format(value, '.12g')
                if not math.isfinite(value) or float(text) == float(node.value):
                    return mutate(parent, kind, self.max_height, rng=self.rng)
                self.coordinate = (self.numeric_direction, len(numeric))
                return mutate(parent, kind, self.max_height, path, self.rng, leaf_value=text)
        if kind == 'switch':
            # Prioriza intercambios que puedan cambiar el significado.
            useful = [(path, node) for path, node in options if node.value not in ('+', '*') and node.children[0] != node.children[1]]
            kwargs['path'] = self.rng.choice(useful or options)[0]
        elif kind == 'branch':
            # Estancamiento: permite reinicios de raíz; si hay progreso, cambio local.
            if self.stagnation >= 8 and self.rng.random() < .3:
                kwargs['path'] = ()
            else:
                local = [(path, node) for path, node in options if path]
                kwargs['path'] = self.rng.choice(local or options)[0]
        return mutate(parent, kind, self.max_height, rng=self.rng, **kwargs)

    def advance(self, cancelled=lambda: False):
        if self.finished:
            raise StopIteration('La evolución terminó.')
        if cancelled():
            raise InterruptedError('Evolución detenida.')
        if not self.schedule:
            # Cada bloque revisa los cuatro tipos; el orden se adapta a resultados.
            def priority(kind):
                rate = self.successes[kind] / max(1, self.counts[kind])
                return rate + (.4 if kind == 'branch' and self.stagnation >= 8 else 0)
            self.schedule = sorted(ORDER, key=priority, reverse=True)
        kind = self.schedule.pop(0)
        self.reviewed.add(kind)
        self.iteration += 1
        parent = self.choose_parent(kind)
        if parent is None:
            self.skipped[kind] += 1
            self.stagnation += 1
            return Step(self.iteration, kind, None, None, self.best_tree, self.best_result, False,
                        'Omitida: no hay nodos compatibles; no se inventan hijos para forzarla.')
        mutation = self.propose(parent, kind)
        if len(serialize(mutation.after)) > 2000:
            self.skipped[kind] += 1
            return Step(self.iteration, kind, mutation, None, self.best_tree, self.best_result, False, 'Descartada: expresión mayor de 2000 caracteres.')
        trial = compare_data(self.data, mutation.after)
        if cancelled():
            raise InterruptedError('Evolución detenida.')
        self.counts[kind] += 1
        old, new = self.score(self.best_result), self.score(trial)
        accepted = new < old or math.isfinite(new) and new == old and mutation.after.size < self.best_tree.size
        if accepted:
            self.best_tree, self.best_result = mutation.after, trial
            self.successes[kind] += 1
            self.stagnation = 0
            reason = 'Aceptada: menor error global.' if new < old else 'Aceptada: mismo error y menos nodos.'
        else:
            self.stagnation += 1
            reason = ('Rechazada: cobertura incompleta o desbordamiento.' if not trial.metrics['complete'] else
                      'Sin cambio estructural: ramas idénticas.' if mutation.after == mutation.before else
                      'Rechazada: no mejora al mejor individuo.')
        if kind == 'leaf' and self.coordinate is not None:
            direction, number_of_constants = self.coordinate
            if not accepted:
                if direction == -1:
                    self.numeric_direction = 1
                else:
                    self.numeric_direction = -1
                    self.numeric_cursor += 1
                    if self.numeric_cursor >= number_of_constants:
                        self.numeric_cursor = 0
                        self.numeric_scale = (self.numeric_scale + 1) % 4
        elif accepted:
            self.numeric_cursor = 0
            self.numeric_direction = -1
            self.numeric_scale = 0
        if trial.metrics['complete']:
            key = serialize(mutation.after)
            if all(serialize(tree) != key for _, tree in self.archive):
                self.archive.append((new, mutation.after))
            self.archive.sort(key=lambda pair: (pair[0], pair[1].size))
            self.archive = self.archive[:10]
        return Step(self.iteration, kind, mutation, trial, self.best_tree, self.best_result, accepted, reason)
