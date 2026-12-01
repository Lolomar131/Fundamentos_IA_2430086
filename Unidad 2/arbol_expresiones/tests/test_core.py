import csv
import math
from pathlib import Path
import random
import tempfile
import unittest

from expression import *
from analysis import compare, compare_data, write_csv, improve, Cancelled
from mutations import mutate, eligible


class ParserTests(unittest.TestCase):
    def test_precedence_and_functions(self):
        for source, expected in [('2+3*4', 14), ('(2+3)*4', 20), ('2^3^2', 512), ('-2^2', -4),
                                 ('(-2)^2', 4), ('2^-2^2', .0625), ('8/4/2', 1), ('-7%3', -1),
                                 ('raiz(9)+sen(pi/2)', 4), ('sqrt(9)+sin(pi/2)', 4)]:
            with self.subTest(source=source):
                self.assertAlmostEqual(evaluate(parse(source), 0), expected)

    def test_errors(self):
        for source in ['', '2x', 'x+y', 'sen x', 'x+', '(x', 'x)', 'print(1)', 'x**2', '1e999']:
            with self.subTest(source=source):
                self.assertRaises(ValueError, parse, source)

    def test_height(self):
        self.assertEqual(parse('x', 0).height, 0)
        self.assertEqual(parse('(x+1)*2', 2).height, 2)
        self.assertRaises(ValueError, parse, '(x+1)*2', 1)
        self.assertRaises(ValueError, parse, 'x', 13)

    def test_domains(self):
        for source in ['1/0', 'ln(-1)', 'raiz(-1)', '(-1)^0.5', 'exp(1000)']:
            self.assertTrue(math.isnan(evaluate(parse(source), 1)))

    def test_traversals(self):
        tree = parse('x+2*3')
        self.assertEqual([n.value for _, n in walk(tree, 'pre')], ['+', 'x', '*', '2', '3'])
        self.assertEqual([n.value for _, n in walk(tree, 'in')], ['x', '+', '2', '*', '3'])
        self.assertEqual([n.value for _, n in walk(tree, 'post')], ['x', '2', '3', '*', '+'])

    def test_roundtrip_and_negative_leaf(self):
        tree = parse('x*(-1.2345678901234567)')
        restored = parse(serialize(tree))
        self.assertEqual(tree, restored)
        self.assertEqual(parse('-3').height, 0)

    def test_sampling_decimal(self):
        self.assertEqual(decimal('0,001'), decimal('0.001'))
        data = sample(parse('x'), -10, 10, decimal('0,001'))
        self.assertEqual(len(data), 20001)
        self.assertEqual((data[0][0], data[-1][0]), (-10, 10))
        self.assertTrue(all(a[0] < b[0] for a, b in zip(data, data[1:])))
        self.assertEqual(len(sample(parse('x'), 0, 1, .3)), 5)
        for args in [(0, 0, 1), (2, 1, 1), (0, 1, 0), (0, 1, 1e-9)]:
            self.assertRaises(ValueError, sample, parse('x'), *args)

    def test_random_limits(self):
        rng = random.Random(22)
        for height in range(13):
            for _ in range(20):
                tree = random_tree(height, rng=rng, require_x=True)
                self.assertLessEqual(tree.height, height)
                self.assertLessEqual(tree.size, 150)
                self.assertTrue(any(n.value == 'x' for _, n in walk(tree)))
                restored = parse(serialize(tree), height)
                for x in (-1, 0, 1):
                    a, b = evaluate(tree, x), evaluate(restored, x)
                    self.assertTrue(a == b or math.isnan(a) and math.isnan(b))


class MutationTests(unittest.TestCase):
    def setUp(self):
        self.tree = parse('(x-2)/(sen(x)+3)')

    def test_leaf_only(self):
        result = mutate(self.tree, 'leaf', path=(0, 1), leaf_value='5')
        self.assertEqual(get_node(result.after, (0, 1)), Node('5'))
        self.assertEqual(result.after.children[1], self.tree.children[1])
        self.assertEqual(result.before.height, result.after.height)
        self.assertEqual(result.before.size, result.after.size)
        self.assertEqual(result.affected_after, ((0, 1),))

    def test_internal_preserves_arity(self):
        result = mutate(self.tree, 'operator', path=(0,), operator='*')
        self.assertEqual(result.after.children[0].children, self.tree.children[0].children)
        self.assertEqual(result.after.children[0].value, '*')
        self.assertRaises(ValueError, mutate, self.tree, 'operator', path=(0,), operator='sen')
        result = mutate(self.tree, 'operator', path=(1, 0), operator='cos')
        self.assertEqual(result.after.children[1].children[0].value, 'cos')

    def test_switch_exchanges_whole_branches(self):
        result = mutate(self.tree, 'switch', path=())
        self.assertEqual(result.after.value, '/')
        self.assertEqual(result.after.children, self.tree.children[::-1])
        self.assertNotEqual(evaluate(result.before, 1), evaluate(result.after, 1))
        self.assertEqual(result.before.size, result.after.size)
        self.assertRaises(ValueError, mutate, self.tree, 'switch', path=(1, 0))

    def test_commutative_switch(self):
        result = mutate(parse('x+2'), 'switch', path=())
        self.assertEqual(evaluate(result.before, 4), evaluate(result.after, 4))
        self.assertIn('conmutativa', result.description)

    def test_branch_root_is_valid(self):
        branch = parse('cos(x)')
        result = mutate(self.tree, 'branch', path=(), branch=branch)
        self.assertEqual(result.after, branch)
        self.assertIn('RAÍZ', result.description)

    def test_local_branch_respects_remaining_height(self):
        result = mutate(self.tree, 'branch', max_height=3, path=(0,), branch=parse('x+1'))
        self.assertEqual(result.after.children[1], self.tree.children[1])
        self.assertRaises(ValueError, mutate, self.tree, 'branch', max_height=3, path=(0, 0), branch=parse('sen(sen(x))'))

    def test_invalid_leaf_and_operator(self):
        for value in ('y', 'nan', 'inf', 'x+1'):
            self.assertRaises(ValueError, mutate, self.tree, 'leaf', path=(0, 0), leaf_value=value)
        self.assertRaises(ValueError, mutate, self.tree, 'leaf', path=())
        self.assertRaises(ValueError, mutate, Node('x'), 'switch')

    def test_immutability_and_property_sequences(self):
        original = self.tree
        rng = random.Random(42)
        current = self.tree
        for _ in range(200):
            kind = rng.choice(['leaf', 'operator', 'switch', 'branch'])
            if not eligible(current, kind):
                continue
            before = current
            result = mutate(current, kind, max_height=6, rng=rng)
            current = result.after
            self.assertEqual(before, result.before)
            self.assertLessEqual(current.height, 6)
            self.assertLessEqual(current.size, 150)
            validate(current, 6)
        self.assertEqual(original, self.tree)


class MetricsTests(unittest.TestCase):
    def test_formulas_oracle(self):
        result = compare(parse('x'), parse('0'), 0, 2, 1)
        self.assertAlmostEqual(result.metrics['mse'], 5/3)
        self.assertAlmostEqual(result.metrics['rmse'], math.sqrt(5/3))
        self.assertEqual(result.metrics['nmse'], 1)
        self.assertEqual(result.metrics['r2'], -1.5)

    def test_undefined_and_incomplete(self):
        self.assertIsNone(compare(parse('0'), parse('0'), 0, 1, 1).metrics['nmse'])
        self.assertIsNone(compare(parse('1.1'), parse('1.1'), -10, 10, .001).metrics['r2'])
        result = compare(parse('x'), parse('raiz(x)'), -1, 1, 1)
        self.assertFalse(result.metrics['complete'])
        self.assertEqual(result.metrics['invalid'], 1)

    def test_csv_preserves_all_rows(self):
        result = compare(parse('x'), parse('raiz(x)'), -1, 1, 1)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'test.csv'
            write_csv(path, result)
            with path.open(encoding='utf-8-sig', newline='') as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 3)
            self.assertEqual(rows[0]['estado'], 'estimacion_no_finita')
            self.assertEqual(rows[0]['y_estimado'], '')
            write_csv(path, result, 'reference')
            with path.open(encoding='utf-8-sig', newline='') as stream:
                self.assertEqual(next(csv.reader(stream)), ['x', 'y'])

    def test_improvement_and_cancellation(self):
        reference, candidate = parse(DEFAULT_REFERENCE), parse(DEFAULT_CANDIDATE)
        data = sample(reference, -10, 10, .001)
        result = improve(candidate, data)
        checked = compare_data(data, result['tree'])
        self.assertLessEqual(checked.metrics['mse'], 1e-24)
        self.assertEqual(checked.metrics['r2'], 1)
        self.assertRaises(Cancelled, improve, candidate, data, cancelled=lambda: True)
        result = improve(parse('x+0'), [(0, 0), (1, 1)], max_height=1)
        self.assertEqual(result['tree'], Node('x'))

if __name__ == '__main__':
    unittest.main()
