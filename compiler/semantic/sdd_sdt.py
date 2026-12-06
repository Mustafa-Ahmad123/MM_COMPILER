"""Syntax-Directed Definitions (SDD), SDT Schemes, S-attributed & L-attributed evaluation."""

from compiler.semantic.ast_builder import BinaryOpNode, LiteralNode, UnaryOpNode


# ---------------------------------------------------------------------------
# 1. S-Attributed Definition (Bottom-Up Synthesized Attributes)
#    Grammar:
#      E -> E1 + T  { E.val = E1.val + T.val }
#      T -> T1 * F  { T.val = T1.val * F.val }
#      F -> num     { F.val = num.lexval }
# ---------------------------------------------------------------------------

def evaluate_s_attributed(expr_node, trace=None):
    """Evaluate an expression AST bottom-up using synthesized attributes (.val) and SDT postfix."""
    if trace is None:
        trace = []

    if isinstance(expr_node, LiteralNode):
        val = float(expr_node.value) if "." in str(expr_node.value) else int(expr_node.value)
        trace.append(f"F -> {expr_node.value}  {{ F.val = {val} }}  [SDT emit: {expr_node.value}]")
        return val, [str(expr_node.value)], trace

    if isinstance(expr_node, UnaryOpNode):
        sub_val, sub_post, trace = evaluate_s_attributed(expr_node.operand, trace)
        val = -sub_val if expr_node.op == "-" else sub_val
        trace.append(f"E -> {expr_node.op} E1  {{ E.val = {val} }}")
        return val, sub_post + [f"u{expr_node.op}"], trace

    if isinstance(expr_node, BinaryOpNode):
        l_val, l_post, trace = evaluate_s_attributed(expr_node.left, trace)
        r_val, r_post, trace = evaluate_s_attributed(expr_node.right, trace)
        op = expr_node.op
        if op == "+":
            val = l_val + r_val
        elif op == "-":
            val = l_val - r_val
        elif op == "*":
            val = l_val * r_val
        elif op == "/":
            val = l_val / r_val if r_val != 0 else 0
        else:
            val = 0
        trace.append(f"E -> E1 {op} E2  {{ E.val = {l_val} {op} {r_val} = {val} }}  [SDT emit: {op}]")
        return val, l_post + r_post + [op], trace

    return 0, [], trace


# ---------------------------------------------------------------------------
# 2. L-Attributed Definition (Inherited + Synthesized Attributes)
#    Grammar:
#      D -> T L      { L.inh = T.type }
#      T -> INTEGER  { T.type = 'INTEGER' } | FLOAT { T.type = 'FLOAT' }
#      L -> id , L1  { add_type(id, L.inh); L1.inh = L.inh }
#      L -> id       { add_type(id, L.inh) }
# ---------------------------------------------------------------------------

def evaluate_l_attributed(var_type, var_names):
    """Demonstrate L-attributed top-down/left-to-right inherited type propagation."""
    steps = [
        f"T -> {var_type}  {{ T.type = '{var_type}' }}",
        f"D -> T L  {{ L.inh = T.type = '{var_type}' }}",
    ]
    assigned = {}
    for k in range(len(var_names)):
        name = var_names[k]
        assigned[name] = var_type
        if k < len(var_names) - 1:
            steps.append(
                f"L -> {name} , L1  {{ add_type({name}, '{var_type}'); L1.inh = L.inh = '{var_type}' }}"
            )
        else:
            steps.append(f"L -> {name}  {{ add_type({name}, '{var_type}') }}")
    return assigned, steps


def format_sdd_sdt_rules():
    lines = [
        "  [S-Attributed SDD & SDT (Postfix Translation)]",
        "    E -> E1 + T   { E.val = E1.val + T.val }    { print('+') }",
        "    T -> T1 * F   { T.val = T1.val * F.val }    { print('*') }",
        "    F -> num      { F.val = num.lexval }        { print(num) }",
        "",
        "  [L-Attributed SDD (Inherited Type Propagation)]",
        "    D -> T L      { L.inh = T.type }",
        "    L -> id , L1  { add_type(id.entry, L.inh); L1.inh = L.inh }",
        "    L -> id       { add_type(id.entry, L.inh) }",
    ]
    return "\n".join(lines)
