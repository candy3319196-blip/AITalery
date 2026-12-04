"""bot.world.pathfind 单元测试: 合成地图验证行走链/跳跃判定/A*。"""
import unittest

from bot.world.pathfind import (Foothold, FootholdGraph, JumpParams,
                                build_from_rows, jump_reaches)


def fh(id_, x1, x2, y, prev=0, next_=0, layer=0):
    return Foothold(id=id_, x1=x1, y1=y, x2=x2, y2=y, layer=layer, prev=prev, next=next_)


class TestJumpReaches(unittest.TestCase):
    def setUp(self):
        self.p = JumpParams()  # max_height≈216, max_distance≈196

    def test_jump_up_reachable(self):
        a = fh(1, 0, 100, 0)
        b = fh(2, 115, 190, -80)  # 上方 80px, 水平 15~90px
        ok, t = jump_reaches(a, b, self.p)
        self.assertTrue(ok)
        self.assertGreater(t, 0)

    def test_jump_down_reachable(self):
        a = fh(1, 0, 100, -80)
        b = fh(2, 200, 350, 0)  # 下方 80px
        ok, t = jump_reaches(a, b, self.p)
        self.assertTrue(ok, "向下跳飞行时间更长, 采样区间需覆盖")

    def test_jump_too_high_unreachable(self):
        a = fh(1, 0, 100, 0)
        b = fh(2, 100, 200, -300)  # 300px > 最大跳高
        ok, _ = jump_reaches(a, b, self.p)
        self.assertFalse(ok)

    def test_jump_too_far_unreachable(self):
        a = fh(1, 0, 100, 0)
        b = fh(2, 500, 600, -50)  # 水平 400px 远
        ok, _ = jump_reaches(a, b, self.p)
        self.assertFalse(ok)


class TestGraphPlan(unittest.TestCase):
    def _graph(self, rows, **kw):
        return build_from_rows(rows, **kw)

    def test_walk_chain(self):
        rows = [
            {"id": 1, "x1": 0, "y1": 0, "x2": 100, "y2": 0, "prev": 0, "next": 2},
            {"id": 2, "x1": 100, "y1": 0, "x2": 200, "y2": 0, "prev": 1, "next": 0},
        ]
        g = self._graph(rows)
        path = g.plan(1, 2)
        self.assertEqual([(s.fh, s.action) for s in path],
                         [(1, "start"), (2, "walk")])

    def test_jump_then_walk_path(self):
        rows = [
            {"id": 1, "x1": 0, "y1": 0, "x2": 100, "y2": 0, "prev": 0, "next": 0},
            {"id": 2, "x1": 115, "y1": -80, "x2": 190, "y2": -80, "prev": 0, "next": 3},
            {"id": 3, "x1": 400, "y1": -80, "x2": 500, "y2": -80, "prev": 2, "next": 0},
        ]
        g = self._graph(rows)
        path = g.plan(1, 3)
        self.assertEqual([(s.fh, s.action) for s in path],
                         [(1, "start"), (2, "jump"), (3, "walk")])

    def test_unreachable(self):
        rows = [
            {"id": 1, "x1": 0, "y1": 0, "x2": 100, "y2": 0, "prev": 0, "next": 0},
            {"id": 2, "x1": 1000, "y1": -300, "x2": 1100, "y2": -300, "prev": 0, "next": 0},
        ]
        g = self._graph(rows)
        self.assertEqual(g.plan(1, 2), [])

    def test_directed_jump_not_forced_symmetric(self):
        # 高台 -> 低台可达, 但低台 -> 高台若水平距离不足则不可达
        rows = [
            {"id": 1, "x1": 0, "y1": 0, "x2": 100, "y2": 0, "prev": 0, "next": 0},
            {"id": 2, "x1": 800, "y1": -80, "x2": 900, "y2": -80, "prev": 0, "next": 0},
        ]
        g = self._graph(rows)
        self.assertEqual(g.plan(2, 1), [], "低台反向跳不到高台时应不可达")
        self.assertEqual(g.plan(1, 2), [], "水平 700px 也应不可达")

    def test_climb_edges(self):
        rows = [
            {"id": 1, "x1": 0, "y1": 0, "x2": 100, "y2": 0, "prev": 0, "next": 0},
            {"id": 2, "x1": 0, "y1": -300, "x2": 100, "y2": -300, "prev": 0, "next": 0},
        ]
        g = self._graph(rows, ropes=[{"x": 50, "y1": 0, "y2": -300}])
        path = g.plan(1, 2)
        self.assertEqual([(s.fh, s.action) for s in path],
                         [(1, "start"), (2, "climb")])


if __name__ == "__main__":
    unittest.main()
