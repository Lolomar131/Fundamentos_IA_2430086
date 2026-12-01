import unittest
from search import Board, search, mission

class SearchTests(unittest.TestCase):
    def test_bfs_shortest(self):
        b = Board(rows=5, cols=5, start=(0,0), food=(2,2), goal=(4,4))
        result = search(b, b.start, b.goal, 'BFS')
        self.assertEqual(len(result.path)-1, 8)

    def test_both_avoid_walls_and_do_not_repeat(self):
        b = Board(rows=5, cols=5, start=(0,0), food=(2,2), goal=(4,4), walls={(1,0), (1,1), (1,2)})
        for algorithm in ('BFS','DFS'):
            for result in mission(b, algorithm):
                self.assertTrue(result.path)
                self.assertEqual(len(set(result.visited)), len(result.visited))
                self.assertFalse(set(result.path) & b.walls)
                for a, z in zip(result.path, result.path[1:]):
                    self.assertEqual(abs(a[0]-z[0])+abs(a[1]-z[1]), 1)
            first, second = mission(b, algorithm)
            self.assertEqual(first.path[-1], b.food)
            self.assertEqual(second.path[0], b.food)
            self.assertEqual(second.path[-1], b.goal)

    def test_unreachable_food_stops_mission(self):
        b = Board(rows=3, cols=3, start=(0,0), food=(1,1), goal=(2,2), walls={(0,1),(1,0)})
        for algorithm in ('BFS','DFS'):
            results = mission(b, algorithm)
            self.assertEqual(len(results), 1)
            self.assertEqual(results[0].path, [])

    def test_unreachable_goal(self):
        b = Board(rows=3, cols=3, start=(0,0), food=(0,1), goal=(2,2), walls={(1,2),(2,1)})
        for algorithm in ('BFS','DFS'):
            first, second = mission(b, algorithm)
            self.assertTrue(first.path)
            self.assertFalse(second.path)

    def test_same_cell(self):
        self.assertEqual(search(Board(), (0,0), (0,0), 'DFS').path, [(0,0)])

if __name__ == '__main__': unittest.main()
