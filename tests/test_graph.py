import unittest

from bot.world.graph import Edge, MapGraph


class TestMapGraph(unittest.TestCase):
    def setUp(self):
        # 地图: 1(村庄) - 2(郊外) - 3(训练场), 另有 2 - 4(危险图, 高代价)
        self.g = MapGraph([
            Edge(1, 2, "right"),
            Edge(2, 3, "right"),
            Edge(2, 4, "top", cost=9.0),
        ])

    def test_direct_route(self):
        cost, path = self.g.route(1, 2)
        self.assertEqual(cost, 1.0)
        self.assertEqual(path, [1, 2])

    def test_indirect_route(self):
        cost, path = self.g.route(1, 3)
        self.assertEqual(cost, 2.0)
        self.assertEqual(path, [1, 2, 3])

    def test_same_map(self):
        cost, path = self.g.route(3, 3)
        self.assertEqual(cost, 0.0)
        self.assertEqual(path, [3])

    def test_unreachable(self):
        cost, path = self.g.route(1, 999)
        self.assertEqual(cost, float("inf"))
        self.assertEqual(path, [])

    def test_cost_preference(self):
        # 边有向：3 到 4 需先补反向边 3->2(1)，再走 2->4(9)
        self.g.add(Edge(3, 2, "left", cost=1.0))
        cost, path = self.g.route(3, 4)
        self.assertEqual(cost, 10.0)
        self.assertEqual(path, [3, 2, 4])

    def test_route_with_portals(self):
        cost, steps = self.g.route_with_portals(1, 3)
        self.assertEqual(cost, 2.0)
        self.assertEqual(steps, [(1, "right", 2), (2, "right", 3)])

    def test_directionality_and_reverse_edges(self):
        # 边是有向的：4 出发无路
        cost, path = self.g.route(4, 1)
        self.assertEqual(cost, float("inf"))
        # 传送门通常双向：WZ 加载器为每个传送门补一条反向边
        self.g.add(Edge(4, 3, "down", cost=2.0))
        self.g.add(Edge(3, 2, "left", cost=1.0))
        self.g.add(Edge(2, 1, "left", cost=1.0))
        cost, path = self.g.route(4, 1)
        self.assertEqual(cost, 4.0)
        self.assertEqual(path, [4, 3, 2, 1])


if __name__ == "__main__":
    unittest.main()
