"""Pruebas opcionales: pantalla virtual con ARBOL_GUI_TEST=1."""
import os
from pathlib import Path
import random
import tempfile
import time
import unittest
from unittest.mock import patch

@unittest.skipUnless(os.environ.get('ARBOL_GUI_TEST') == '1' and os.environ.get('DISPLAY'), 'Requiere pantalla virtual explícita.')
class InterfaceTests(unittest.TestCase):
    def setUp(self):
        import tkinter as tk
        from app import App
        self.root = tk.Tk()
        self.app = App(self.root)
        self.root.update()
        time.sleep(.12)
        self.root.update()
        self.app.start.set('-2')
        self.app.end.set('2')
        self.app.step.set('0,1')
        self.app.reference.set('x')
        self.app.load_expression('(x-2)/(sen(x)+3)')
        self.root.update()

    def tearDown(self):
        self.app.close()

    def test_preview_apply_discard_undo(self):
        app = self.app
        original = app.tree
        for kind, path in [('leaf', (0, 1)), ('operator', (0,)), ('switch', ()), ('branch', ())]:
            app.random_node.set(False)
            app.selected_path = path
            app.rng = random.Random(8)
            app.preview_mutation(kind)
            self.root.update()
            self.assertIsNotNone(app.pending, app.status.get())
            self.assertEqual(app.tree, original)
            self.assertEqual(len(app.mutation_metrics.get_children()), 5)
            self.assertTrue(app.before_canvas.changed)
            self.assertTrue(app.after_canvas.changed)
            app.discard_mutation()
            self.assertEqual(app.tree, original)
        app.random_node.set(False)
        app.selected_path = ()
        app.preview_mutation('switch')
        expected = app.pending.after
        app.apply_mutation()
        self.assertEqual(app.tree, expected)
        self.assertEqual(app.notebook.select(), str(app.mutations_tab))
        self.assertEqual(app.before_canvas.tree, original)
        self.assertEqual(app.after_canvas.tree, expected)
        self.assertEqual(len(app.mutation_metrics.get_children()), 5)
        self.assertIn('APLICADA', app.mutation_text.get())
        self.assertIsNone(app.pending)
        app.undo()
        self.assertEqual(app.tree, original)

    def test_mutation_error_does_not_leave_tab(self):
        app = self.app
        app.notebook.select(app.mutations_tab)
        app.step.set('0')
        app.preview_mutation('leaf')
        self.assertEqual(app.notebook.select(), str(app.mutations_tab))
        self.assertIsNone(app.pending)
        self.assertIn('No se pudo preparar', app.mutation_text.get())
        app.step.set('0.1')
        app.generate()
        app.random_node.set(False)
        app.selected_path = ()
        app.preview_mutation('leaf')
        self.assertEqual(app.notebook.select(), str(app.mutations_tab))
        self.assertIsNone(app.pending)
        self.assertIn('Selecciona', app.mutation_text.get())

    def test_worker_improvement_and_manual_mutation(self):
        from expression import DEFAULT_REFERENCE, DEFAULT_CANDIDATE
        app = self.app
        app.reference.set(DEFAULT_REFERENCE)
        app.start.set('-10')
        app.end.set('10')
        app.step.set('0,001')
        app.load_expression(DEFAULT_CANDIDATE)
        app.start_improve()
        deadline = time.monotonic() + 20
        while app.busy and time.monotonic() < deadline:
            self.root.update()
            time.sleep(.015)
        self.assertFalse(app.busy)
        self.assertEqual(app.result.metrics['mse'], 0)
        self.assertIn('Mejora aplicada', app.improvement_text.get())
        app.random_node.set(False)
        app.selected_path = (0,)
        app.mutation_value.set('8.5')
        app.preview_mutation('leaf')
        self.assertIsNotNone(app.pending, app.status.get())
        self.assertEqual(app.pending.after.children[0].value, '8.5')

    def test_controls_visible_at_minimum_size(self):
        self.root.geometry('1080x820+0+0')
        self.root.update()
        app = self.app
        def descendants(widget):
            for child in widget.winfo_children():
                yield child
                yield from descendants(child)
        for tab, target in ((app.lab, app.sequence_canvas), (app.mutations_tab, None)):
            app.notebook.select(tab)
            self.root.update()
            if target is None:
                target = next(w for w in descendants(tab) if w.winfo_class() == 'TButton' and w.cget('text') == 'Aplicar esta mutación')
            self.assertTrue(target.winfo_ismapped())
            self.assertLessEqual(target.winfo_rooty() + target.winfo_height(), self.root.winfo_rooty() + self.root.winfo_height())

    def test_traversals_csv_and_stale_preview(self):
        app = self.app
        app.order.set('post')
        app.reset_traversal()
        app.next_step()
        self.assertEqual(app.position, 0)
        app.toggle_play()
        app.stop_play()
        self.assertIsNone(app.timer)
        app.random_node.set(False)
        app.selected_path = ()
        app.preview_mutation('branch')
        app.step.set('0.2')
        self.assertIsNone(app.pending)
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp)/'data.csv')
            with patch('app.filedialog.asksaveasfilename', return_value=path):
                app.export_csv('reference')
            self.assertTrue(Path(path).exists())
        app.step.set('0')
        self.assertFalse(app.generate())
        self.assertIn('paso', app.status.get())


@unittest.skipUnless(os.environ.get('ARBOL_GUI_TEST') == '1' and os.environ.get('DISPLAY'), 'Requiere pantalla virtual explícita.')
class EvolutionInterfaceTests(unittest.TestCase):
    """Montaje nativo y acciones del proceso evolutivo."""
    setUp = InterfaceTests.setUp
    tearDown = InterfaceTests.tearDown
    def wait_step(self, number):
        panel = self.app.evolution
        deadline = time.monotonic() + 12
        while time.monotonic() < deadline:
            self.root.update()
            if len(panel.log.get_children()) >= number and not panel.inflight:
                return
            time.sleep(.01)
        self.fail(panel.message.get())

    def test_evolution_four_steps_and_graph(self):
        app = self.app
        app.reference.set('x+1')
        app.load_expression('x+0')
        panel = app.evolution
        app.notebook.select(panel)
        panel.limit.set('4')
        panel.goal.set('0')
        panel.start(single=True)
        self.wait_step(1)
        self.assertTrue(panel.paused)
        for i in range(2,5):
            panel.step_once()
            self.wait_step(i)
        self.assertFalse(panel.running)
        self.assertFalse(app.busy)
        self.assertEqual(len(panel.log.get_children()),4)
        self.assertEqual(len(panel.error_curve.values),5)
        self.assertEqual(panel.engine.reviewed, {'leaf','operator','switch','branch'})
        self.assertTrue(all(value >= 1 for value in panel.engine.counts.values()))
        self.assertEqual(app.tree, panel.engine.best_tree)
        self.assertIsNotNone(panel.plot.trial_values)
        finite = [v for v in panel.error_curve.values if v is not None]
        self.assertTrue(all(a >= b for a,b in zip(finite,finite[1:])))

    def test_evolution_edit_stops_without_overwriting(self):
        panel = self.app.evolution
        panel.start(single=True)
        self.wait_step(1)
        self.app.expression.set('x+123')
        deadline = time.monotonic()+2
        while panel.running and time.monotonic()<deadline:
            self.root.update()
            time.sleep(.01)
        self.assertFalse(panel.running)
        self.assertFalse(self.app.busy)
        self.assertEqual(self.app.expression.get(),'x+123')
        self.assertIn('modificadas', panel.message.get())

    def test_evolution_visible_at_minimum_size(self):
        self.root.geometry('1080x820+0+0')
        panel = self.app.evolution
        self.app.notebook.select(panel)
        self.root.update()
        self.assertTrue(panel.log.winfo_ismapped())
        self.assertGreater(panel.plot.canvas.winfo_height(), 40)
        self.assertLessEqual(panel.log.winfo_rooty()+panel.log.winfo_height(), self.root.winfo_rooty()+self.root.winfo_height())

    def test_stop_does_not_unlock_an_unrelated_search(self):
        panel = self.app.evolution
        panel.start(single=True)
        self.wait_step(1)
        panel.stop()
        self.app.busy = True
        panel.stop()
        self.assertTrue(self.app.busy)
        self.app.busy = False

@unittest.skipUnless(os.environ.get('ARBOL_GUI_TEST') == '1' and os.environ.get('DISPLAY'), 'Requiere pantalla virtual explícita.')
class AutomaticRefreshTests(unittest.TestCase):
    setUp = InterfaceTests.setUp
    tearDown = InterfaceTests.tearDown

    def wait_for(self, condition):
        deadline = time.monotonic()+5
        while time.monotonic()<deadline:
            self.root.update()
            if condition():
                return
            time.sleep(.01)
        self.fail(self.app.status.get())

    def test_edit_updates_both_graphs_without_button(self):
        app = self.app
        app.expression.set('3*x')
        app.reference.set('x^2')
        self.wait_for(lambda: app.result is not None and app.result.rows[-1].estimated == 6 and app.result.rows[-1].y == 4)
        self.assertEqual(app.plot.result.rows[-1].estimated,6)
        self.assertEqual(app.evolution.plot.result.rows[-1].estimated,6)
        self.assertEqual(app.evolution.plot.result.rows[-1].y,4)
        self.assertEqual(app.expression.get(),'3*x')
        self.assertFalse(app.busy)

    def test_refresh_queued_while_old_search_stops(self):
        app = self.app
        app.busy = True
        app.expression.set('3*x')
        self.assertFalse(app.generate())
        self.assertIsNotNone(app.refresh_timer)
        app.busy = False
        self.wait_for(lambda: app.result is not None and app.result.rows[-1].estimated == 6)
        self.assertEqual(app.evolution.plot.result.rows[-1].estimated,6)

    def test_invalid_input_clears_stale_graph_and_recovers(self):
        app = self.app
        app.expression.set('sen(')
        self.wait_for(lambda: app.result is None)
        self.assertIsNone(app.plot.result)
        self.assertIsNone(app.evolution.plot.result)
        self.assertIsNone(app.tree_canvas.tree)
        self.assertEqual(app.expression.get(),'sen(')
        self.assertIn('Expresión del árbol',app.status.get())
        app.expression.set('sen(x)')
        self.wait_for(lambda: app.result is not None)
        self.assertIsNotNone(app.evolution.plot.result)
        self.assertEqual(len(app.evolution.log.get_children()),0)

    def test_edit_stops_evolution_and_loads_new_curve(self):
        app = self.app
        panel = app.evolution
        panel.start(single=True)
        self.wait_for(lambda: not panel.inflight and len(panel.log.get_children())==1)
        app.expression.set('x+9')
        self.assertFalse(panel.running)
        self.wait_for(lambda: app.result is not None and app.result.rows[-1].estimated == 11)
        self.assertEqual(panel.plot.result.rows[-1].estimated,11)
        self.assertIsNone(panel.engine)
        self.assertEqual(len(panel.log.get_children()),0)
        self.assertFalse(app.busy)

if __name__ == '__main__':
    unittest.main()
