"""Directed Acyclic Graph (DAG) builder for expression optimization & common subexpressions."""

from compiler.semantic.ast_builder import (
    BinaryOpNode,
    LiteralNode,
    UnaryOpNode,
    VarNode,
)


class DAGNode:
    def __init__(self, node_id, label, left_id=None, right_id=None):
        self.node_id = node_id
        self.label = label
        self.left_id = left_id
        self.right_id = right_id


class DAGBuilder:
    """Constructs a DAG from expression ASTs by reusing identical subexpression nodes."""

    def __init__(self):
        self.nodes = []
        self.lookup = {}
        self.reused_count = 0

    def _get_or_create(self, label, left_id=None, right_id=None):
        key = (label, left_id, right_id)
        if key in self.lookup:
            self.reused_count += 1
            return self.lookup[key]

        node_id = len(self.nodes) + 1
        self.nodes.append(DAGNode(node_id, label, left_id, right_id))
        self.lookup[key] = node_id
        return node_id

    def build_expr(self, expr_node):
        if isinstance(expr_node, LiteralNode):
            return self._get_or_create(str(expr_node.value))
        if isinstance(expr_node, VarNode):
            return self._get_or_create(expr_node.name)
        if isinstance(expr_node, UnaryOpNode):
            child_id = self.build_expr(expr_node.operand)
            return self._get_or_create(f"u{expr_node.op}", child_id, None)
        if isinstance(expr_node, BinaryOpNode):
            left_id = self.build_expr(expr_node.left)
            right_id = self.build_expr(expr_node.right)
            return self._get_or_create(expr_node.op, left_id, right_id)
        return self._get_or_create(type(expr_node).__name__)

    def format_dag(self):
        lines = [f"  {'ID':<4} | {'OP / LEAF':<12} | {'LEFT':<6} | RIGHT"]
        lines.append("  " + "-" * 40)
        for n in self.nodes:
            left_s = f"#{n.left_id}" if n.left_id is not None else "-"
            right_s = f"#{n.right_id}" if n.right_id is not None else "-"
            lines.append(f"  #{n.node_id:<3} | {n.label:<12} | {left_s:<6} | {right_s}")
        lines.append(f"  Common subexpressions eliminated (reused nodes): {self.reused_count}")
        return "\n".join(lines)
