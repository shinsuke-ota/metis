"""Formulas of calculated values: a small, closed subset of Python expressions.

Never eval(): the text is parsed and only the operations below are carried out.
"""
import ast
import operator

from devices.readings import Unavailable

MAX_LENGTH = 2000
MAX_NODES = 500
LIMIT = 1e300  # keeps integers from growing without end
BINARY = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
          ast.Mod: operator.mod}
BITS = {ast.BitAnd: operator.and_, ast.BitOr: operator.or_, ast.BitXor: operator.xor,
        ast.LShift: operator.lshift, ast.RShift: operator.rshift}
COMPARE = {ast.Gt: operator.gt, ast.GtE: operator.ge, ast.Lt: operator.lt, ast.LtE: operator.le,
           ast.Eq: operator.eq, ast.NotEq: operator.ne}
FUNCTIONS = {"min": min, "max": max, "abs": abs}


def pick(index, *table):
    if index != int(index) or not 0 <= index < len(table):
        raise Unavailable(f"pick の番号 {index:g} に対応する値がありません")
    return table[int(index)]


class Formula:
    """names: IDs of other calculated values it uses. Raises ValueError when it cannot be accepted."""

    def __init__(self, text):
        if not text.strip():
            raise ValueError("式を入力してください")
        if len(text) > MAX_LENGTH:
            raise ValueError(f"式は {MAX_LENGTH} 文字以内にしてください")
        try:
            self.tree = ast.parse(text.strip(), mode="eval").body
        except (SyntaxError, ValueError, RecursionError, MemoryError):
            raise ValueError("式の書き方が正しくありません") from None
        if sum(1 for _ in ast.walk(self.tree)) > MAX_NODES:
            raise ValueError("式が長すぎます。途中の値を別の計算値に分けてください")
        self.names = set()
        self.check(self.tree)

    def check(self, node):
        if isinstance(node, ast.Constant):
            if type(node.value) not in (int, float) or not abs(node.value) < LIMIT:
                raise ValueError(f"{node.value!r} はここでは使えません")
        elif isinstance(node, ast.Name):
            self.names.add(node.id)
        elif isinstance(node, ast.BinOp) and type(node.op) in {**BINARY, **BITS}:
            self.check(node.left)
            self.check(node.right)
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd, ast.Not)):
            self.check(node.operand)
        elif isinstance(node, ast.BoolOp):
            for value in node.values:
                self.check(value)
        elif isinstance(node, ast.Compare):
            if len(node.ops) != 1 or type(node.ops[0]) not in COMPARE:
                raise ValueError("比較は2つの値の間だけで使えます。組み合わせるときは、それぞれをかっこで囲んでください")
            self.check(node.left)
            self.check(node.comparators[0])
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.keywords:
            self.check_call(node.func.id, node.args)
        else:
            raise ValueError("使えない書き方があります。四則、比較、and・or・not、ビット演算、min・max・abs・pick と、"
                             "機器の値だけが使えます")

    def check_call(self, name, args):
        if name in FUNCTIONS or name == "pick":
            if len(args) < 2 and name != "abs" or name == "abs" and len(args) != 1:
                raise ValueError(f"{name} の引数の数が違います")
            for arg in args:
                self.check(arg)
            return
        if not args or not all(isinstance(a, ast.Constant) and type(a.value) in (str, int) for a in args) \
                or not isinstance(args[0].value, str):
            raise ValueError(f"{name} は {name}('ノード:機器', 3) のように、機器の ID から書いてください")

    def evaluate(self, reading, values):
        """reading(device_id, key) and values(name) give numbers or raise Unavailable."""
        def run(node):
            result = step(node)
            if isinstance(result, bool):
                result = int(result)
            if not (abs(result) < LIMIT):  # also catches nan
                raise Unavailable("計算結果が大きすぎます")
            return result

        def step(node):
            if isinstance(node, ast.Constant):
                return node.value
            if isinstance(node, ast.Name):
                return values(node.id)
            if isinstance(node, ast.UnaryOp):
                value = run(node.operand)
                return not value if isinstance(node.op, ast.Not) else -value if isinstance(node.op, ast.USub) else value
            if isinstance(node, ast.BoolOp):
                results = [bool(run(value)) for value in node.values]
                return all(results) if isinstance(node.op, ast.And) else any(results)
            if isinstance(node, ast.Compare):
                return COMPARE[type(node.ops[0])](run(node.left), run(node.comparators[0]))
            if isinstance(node, ast.BinOp):
                left, right, kind = run(node.left), run(node.right), type(node.op)
                if kind in BINARY:
                    if right == 0 and kind in (ast.Div, ast.Mod):
                        raise Unavailable("0 で割っています")
                    return BINARY[kind](left, right)
                if left != int(left) or right != int(right):
                    raise Unavailable("ビット演算は整数にだけ使えます")
                if kind in (ast.LShift, ast.RShift) and not 0 <= right <= 64:
                    raise Unavailable("シフトは 0〜64 です")
                return BITS[kind](int(left), int(right))
            name = node.func.id
            if name in FUNCTIONS:
                return FUNCTIONS[name](*(run(arg) for arg in node.args))
            if name == "pick":
                return pick(*(run(arg) for arg in node.args))
            device_id, *rest = (arg.value for arg in node.args)
            return reading(device_id, ":".join([name, *map(str, rest)]))

        try:
            return run(self.tree)
        except (OverflowError, ZeroDivisionError):
            raise Unavailable("計算できません") from None
