import unittest

from bot.planner.predicates import DictScope, ExprError, eval_expr, parse_expr


def ev(s: str, data: dict):
    return eval_expr(parse_expr(s), DictScope(data))


class TestPredicates(unittest.TestCase):
    def test_compare_percent(self):
        self.assertTrue(ev("hp < 60%", {"hp": 0.5}))
        self.assertFalse(ev("hp < 60%", {"hp": 0.9}))

    def test_equal_string(self):
        self.assertTrue(ev("map == '训练场I'", {"map": "训练场I"}))
        self.assertFalse(ev("map != '训练场I'", {"map": "训练场I"}))

    def test_bool_ops(self):
        d = {"hp": 0.3, "mp": 0.8}
        self.assertTrue(ev("hp < 60% and mp > 20%", d))
        self.assertFalse(ev("hp < 60% and mp < 20%", d))
        self.assertTrue(ev("hp > 90% or mp < 20%", {"hp": 0.3, "mp": 0.1}))
        self.assertFalse(ev("hp > 90% or mp < 20%", d))

    def test_not_call(self):
        d = {"buffs": set()}
        d["buff_active"] = lambda s: s in d["buffs"]
        self.assertTrue(ev("not buff_active('圣甲术')", d))
        d["buffs"].add("圣甲术")
        self.assertFalse(ev("not buff_active('圣甲术')", d))

    def test_call_args(self):
        d = {"items": {"红色药水": 3}}
        d["item_count"] = lambda i: d["items"].get(i, 0)
        self.assertTrue(ev("item_count('红色药水') >= 1", d))
        self.assertFalse(ev("item_count('蓝色药水') >= 1", d))

    def test_parens_precedence(self):
        d = {"a": 0, "b": 0, "c": 1}
        self.assertTrue(ev("a == 1 and b == 1 or c == 1", d))   # and 优先级高于 or
        self.assertFalse(ev("a == 1 and (b == 1 or c == 1)", d))  # 括号改变结合

    def test_no_spaces(self):
        self.assertTrue(ev("hp<60%", {"hp": 0.4}))

    def test_syntax_error(self):
        with self.assertRaises(ExprError):
            parse_expr("hp << 50")
        with self.assertRaises(ExprError):
            parse_expr("hp < 60% extra")

    def test_unknown_var(self):
        with self.assertRaises(ExprError):
            ev("foo < 1", {})


if __name__ == "__main__":
    unittest.main()
