import math
import unittest
from expression import parse, sample, walk, serialize
from evolution import Evolution, ORDER

class EvolutionTests(unittest.TestCase):
    def setUp(self):
        self.initial = parse('6+10*cos(7.23*x^3)')
        self.data = sample(parse('6.87+11*cos(7.23*x^3)'), -2, 2, .05)

    def test_all_types_and_best_never_worsens(self):
        engine = Evolution(self.initial, self.data, max_steps=40, target_rmse=0)
        previous = engine.score(engine.best_result)
        while not engine.finished:
            step = engine.advance()
            current = engine.score(step.best_result)
            self.assertLessEqual(current, previous)
            previous = current
            if step.mutation:
                self.assertEqual(step.mutation.kind, step.kind)
                self.assertLessEqual(step.mutation.after.height, 6)
                self.assertLessEqual(step.mutation.after.size, 150)
                for _, node in walk(step.mutation.after):
                    if node.children:
                        from symbols import BY_TOKEN
                        self.assertEqual(len(node.children), BY_TOKEN[node.value].arity)
        self.assertEqual(engine.reviewed, set(ORDER))
        self.assertTrue(all(engine.counts[kind] > 0 for kind in ORDER))
        self.assertEqual(tuple(self.data), engine.data)

    def test_reproducibility(self):
        runs = []
        for _ in range(2):
            engine = Evolution(self.initial, self.data, seed=78, max_steps=12, target_rmse=0)
            events = []
            while not engine.finished:
                step = engine.advance()
                events.append((step.kind, serialize(step.mutation.after) if step.mutation else '', step.accepted))
            runs.append(events)
        self.assertEqual(runs[0], runs[1])

    def test_incompatible_mutations_are_explicit(self):
        engine = Evolution(parse('x', 0), [(-1,-1),(0,0),(1,1)], max_height=0, max_steps=4, target_rmse=0)
        steps = [engine.advance() for _ in range(4)]
        self.assertTrue(engine.finished)
        self.assertEqual(engine.skipped['operator'], 1)
        self.assertEqual(engine.skipped['switch'], 1)
        self.assertIsNone(steps[1].mutation)
        self.assertEqual(engine.best_result.metrics['mse'], 0)
        self.assertRaises(StopIteration, engine.advance)

    def test_no_early_stop_before_four_reviews(self):
        engine = Evolution(parse('x+1'), [(0,1),(1,2)], max_steps=20)
        for _ in range(3):
            self.assertFalse(engine.finished)
            engine.advance()
        engine.advance()
        self.assertTrue(engine.finished)
        self.assertEqual(engine.reviewed, set(ORDER))

    def test_validation_and_cancellation(self):
        for kwargs in [{'max_steps':3},{'max_steps':2001},{'target_rmse':-1},{'target_rmse':math.inf}]:
            self.assertRaises(ValueError, Evolution, self.initial, self.data, **kwargs)
        self.assertRaises(ValueError, Evolution, self.initial, [(0,math.nan),(1,1)])
        engine = Evolution(self.initial, self.data)
        self.assertRaises(InterruptedError, engine.advance, lambda: True)
        self.assertEqual(engine.iteration, 0)

if __name__ == '__main__':
    unittest.main()
