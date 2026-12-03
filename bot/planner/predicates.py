"""DSL 条件表达式解析与求值（docs/任务DSL设计.md §4）。

语法：
  or_expr  := and_expr ('or' and_expr)*
  and_expr := not_expr ('and' not_expr)*
  not_expr := 'not' not_expr | cmp_expr
  cmp_expr := primary (cmpop primary)?
  primary  := NUMBER ('%')? | STRING | IDENT | IDENT '(' arglist ')' | '(' or_expr ')'

语义：
  NUMBER%    → NUMBER/100（如 60% → 0.6）
  IDENT      → 作用域变量（hp、mp、map、pos 等）
  IDENT(args)→ 作用域函数（item_count('药水')、buff_active('技能')）
  无比较运算符的表达式按真值（truthiness）判断。
  变量名仅支持 ASCII 标识符；怪物/物品/地图名请写成字符串字面量。
"""
from __future__ import annotations

import re
from typing import Any


class ExprError(Exception):
    """表达式语法或求值错误。"""


class Scope:
    def get(self, name: str) -> Any:  # pragma: no cover
        raise NotImplementedError

    def call(self, name: str, args: tuple) -> Any:  # pragma: no cover
        raise NotImplementedError


class DictScope(Scope):
    """以 dict 为数据源的默认作用域：变量取 dict 值，函数取 dict 中的可调用项。"""

    def __init__(self, data: dict):
        self.data = data

    def get(self, name: str) -> Any:
        if name not in self.data:
            raise ExprError(f"未知变量: {name}")
        return self.data[name]

    def call(self, name: str, args: tuple) -> Any:
        fn = self.data.get(name)
        if not callable(fn):
            raise ExprError(f"未知函数: {name}")
        return fn(*args)


_TOKEN = re.compile(
    r"""(?:
        (?P<num>\d+(?:\.\d+)?)
      | (?P<str>'[^']*'|"[^"]*")
      | (?P<ident>[A-Za-z_]\w*)
      | (?P<op>>=|<=|==|!=|>|<)
      | (?P<lp>\()
      | (?P<rp>\))
      | (?P<comma>,)
      | (?P<pct>%)
    )""",
    re.VERBOSE,
)

_CMP = {
    ">": lambda a, b: a > b,
    ">=": lambda a, b: a >= b,
    "<": lambda a, b: a < b,
    "<=": lambda a, b: a <= b,
    "==": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
}


def _tokenize(text: str):
    pos = 0
    n = len(text)
    while pos < n:
        if text[pos].isspace():
            pos += 1
            continue
        m = _TOKEN.match(text, pos)
        if not m:
            raise ExprError(f"无法识别的字符: ...{text[pos:pos + 10]!r} (位置 {pos})")
        kind = m.lastgroup
        value = m.group()
        pos = m.end()
        if kind == "str":
            value = value[1:-1]
        yield kind, value


class _Parser:
    def __init__(self, text: str):
        self.tokens = list(_tokenize(text))
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else (None, None)

    def next(self):
        tok = self.peek()
        self.pos += 1
        return tok

    def expect(self, kind):
        k, v = self.next()
        if k != kind:
            raise ExprError(f"语法错误: 期望 {kind}, 实际 {k or '结束'} ({v!r})")
        return v

    def parse(self):
        node = self.parse_or()
        if self.pos != len(self.tokens):
            raise ExprError(f"多余内容: {self.peek()[1]!r}")
        return node

    def parse_or(self):
        node = self.parse_and()
        while self.peek()[1] == "or":
            self.next()
            node = ("or", node, self.parse_and())
        return node

    def parse_and(self):
        node = self.parse_not()
        while self.peek()[1] == "and":
            self.next()
            node = ("and", node, self.parse_not())
        return node

    def parse_not(self):
        if self.peek()[1] == "not":
            self.next()
            return ("not", self.parse_not())
        return self.parse_cmp()

    def parse_cmp(self):
        left = self.parse_primary()
        k, _ = self.peek()
        if k == "op":
            _, op = self.next()
            right = self.parse_primary()
            return ("cmp", op, left, right)
        return left

    def parse_primary(self):
        k, v = self.next()
        if k == "lp":
            node = self.parse_or()
            self.expect("rp")
            return node
        if k == "num":
            if self.peek()[0] == "pct":
                self.next()
                return ("num", float(v) / 100.0)
            return ("num", float(v))
        if k == "str":
            return ("str", v)
        if k == "ident":
            if self.peek()[0] == "lp":
                self.next()
                args = []
                if self.peek()[0] != "rp":
                    while True:
                        args.append(self.parse_primary())
                        if self.peek()[0] == "comma":
                            self.next()
                            continue
                        break
                self.expect("rp")
                return ("call", v, args)
            return ("var", v)
        raise ExprError(f"语法错误: 意外的 {k} ({v!r})")


def parse_expr(text: str):
    """把表达式文本解析为 AST 元组。"""
    return _Parser(text).parse()


def eval_expr(node, scope: Scope) -> Any:
    """在作用域上求值 AST。"""
    if not isinstance(node, tuple):
        return node
    tag = node[0]
    if tag == "num":
        return node[1]
    if tag == "str":
        return node[1]
    if tag == "var":
        return scope.get(node[1])
    if tag == "call":
        return scope.call(node[1], tuple(eval_expr(a, scope) for a in node[2]))
    if tag == "cmp":
        return _CMP[node[1]](eval_expr(node[2], scope), eval_expr(node[3], scope))
    if tag == "and":
        return bool(eval_expr(node[1], scope)) and bool(eval_expr(node[2], scope))
    if tag == "or":
        return bool(eval_expr(node[1], scope)) or bool(eval_expr(node[2], scope))
    if tag == "not":
        return not bool(eval_expr(node[1], scope))
    raise ExprError(f"未知节点: {tag}")
