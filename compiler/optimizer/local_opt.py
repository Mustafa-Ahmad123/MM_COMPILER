"""Local & DAG-based TAC optimizations: folding, propagation, CSE, and DCE."""

from compiler.icg.tac import TACInstruction


def _is_number(val):
    if val is None:
        return False
    s = str(val)
    if s.startswith("-"):
        s = s[1:]
    if not s:
        return False
    return s.replace(".", "", 1).isdigit()


def _to_number(val):
    s = str(val)
    return float(s) if "." in s else int(s)


def constant_folding(instructions):
    """Evaluate constant expressions at compile time."""
    out = []
    folded = 0
    for ins in instructions:
        if ins.op in ("+", "-", "*", "/", "%", ">", "<", ">=", "<=", "==", "!="):
            if _is_number(ins.arg1) and _is_number(ins.arg2):
                a = _to_number(ins.arg1)
                b = _to_number(ins.arg2)
                if ins.op == "+":
                    res = a + b
                elif ins.op == "-":
                    res = a - b
                elif ins.op == "*":
                    res = a * b
                elif ins.op == "/" and b != 0:
                    res = a / b
                elif ins.op == "%" and b != 0:
                    res = a % b
                elif ins.op == ">":
                    res = "TRUE" if a > b else "FALSE"
                elif ins.op == "<":
                    res = "TRUE" if a < b else "FALSE"
                elif ins.op == ">=":
                    res = "TRUE" if a >= b else "FALSE"
                elif ins.op == "<=":
                    res = "TRUE" if a <= b else "FALSE"
                elif ins.op == "==":
                    res = "TRUE" if a == b else "FALSE"
                elif ins.op == "!=":
                    res = "TRUE" if a != b else "FALSE"
                else:
                    out.append(ins)
                    continue
                out.append(TACInstruction("=", str(res), None, ins.result))
                folded += 1
                continue
        out.append(ins)
    return out, folded


def constant_propagation(instructions):
    """Replace uses of variables known to hold constant values."""
    consts = {}
    out = []
    propagated = 0
    for ins in instructions:
        if ins.op in ("LABEL", "FUNC_BEGIN", "FUNC_END", "GOTO", "IF_FALSE", "IF_TRUE"):
            if ins.op in ("LABEL", "FUNC_BEGIN"):
                consts.clear()
            out.append(ins)
            continue

        a1 = ins.arg1
        a2 = ins.arg2
        if a1 in consts and ins.op not in ("DECL", "ARRAY_DECL", "PARAM_DECL", "CALL"):
            a1 = consts[a1]
            propagated += 1
        if a2 in consts and ins.op not in ("DECL", "ARRAY_DECL", "PARAM_DECL", "CALL"):
            a2 = consts[a2]
            propagated += 1

        new_ins = TACInstruction(ins.op, a1, a2, ins.result)
        out.append(new_ins)

        if ins.op == "=" and _is_number(a1):
            consts[ins.result] = a1
        elif ins.result is not None and ins.op not in ("DECL", "ARRAY_DECL", "[]="):
            consts.pop(ins.result, None)

    return out, propagated


def copy_propagation(instructions):
    """Replace uses of variables assigned via simple copies (x = y)."""
    copies = {}
    out = []
    propagated = 0
    for ins in instructions:
        if ins.op in ("LABEL", "FUNC_BEGIN", "FUNC_END"):
            copies.clear()
            out.append(ins)
            continue

        a1 = ins.arg1
        a2 = ins.arg2
        if a1 in copies and ins.op not in ("DECL", "ARRAY_DECL", "PARAM_DECL", "CALL"):
            a1 = copies[a1]
            propagated += 1
        if a2 in copies and ins.op not in ("DECL", "ARRAY_DECL", "PARAM_DECL", "CALL"):
            a2 = copies[a2]
            propagated += 1

        out.append(TACInstruction(ins.op, a1, a2, ins.result))

        # Invalidate any copy that depends on modified variable
        if ins.result is not None and ins.op not in ("DECL", "ARRAY_DECL", "[]="):
            for k in list(copies.keys()):
                if k == ins.result or copies[k] == ins.result:
                    del copies[k]
            if ins.op == "=" and a1 is not None and not _is_number(a1) and not str(a1).startswith('"'):
                copies[ins.result] = a1

    return out, propagated


def common_subexpression_elimination(instructions):
    """DAG-style CSE within basic blocks: reuse earlier temp for identical (op, arg1, arg2)."""
    expr_map = {}
    out = []
    eliminated = 0
    bin_ops = ("+", "-", "*", "/", "%", ">", "<", ">=", "<=", "==", "!=")

    for ins in instructions:
        if ins.op in ("LABEL", "FUNC_BEGIN", "FUNC_END", "GOTO", "IF_FALSE", "IF_TRUE"):
            expr_map.clear()
            out.append(ins)
            continue

        if ins.op in bin_ops:
            key = (ins.op, ins.arg1, ins.arg2)
            if key in expr_map:
                out.append(TACInstruction("=", expr_map[key], None, ins.result))
                eliminated += 1
                continue
            expr_map[key] = ins.result
            out.append(ins)
        else:
            if ins.result is not None and ins.op not in ("DECL", "ARRAY_DECL", "[]="):
                for k in list(expr_map.keys()):
                    if k[1] == ins.result or k[2] == ins.result or expr_map[k] == ins.result:
                        del expr_map[k]
            out.append(ins)

    return out, eliminated


def dead_code_elimination(instructions):
    """Remove assignments to temporaries/variables whose values are never read."""
    used = set()
    side_effect_ops = (
        "LABEL", "GOTO", "IF_FALSE", "IF_TRUE", "FUNC_BEGIN", "FUNC_END",
        "PARAM_DECL", "PARAM", "CALL", "RETURN", "OUTPUT", "INPUT",
        "DECL", "ARRAY_DECL", "[]=",
    )

    for ins in instructions:
        if ins.arg1 is not None and ins.op not in ("DECL", "ARRAY_DECL", "PARAM_DECL", "FUNC_BEGIN", "CALL"):
            used.add(ins.arg1)
        if ins.arg2 is not None and ins.op not in ("ARRAY_DECL", "CALL"):
            used.add(ins.arg2)
        if ins.op == "[]=" and ins.result is not None:
            used.add(ins.result)

    out = []
    removed = 0
    for ins in instructions:
        if ins.op not in side_effect_ops and ins.result is not None and ins.result not in used:
            removed += 1
            continue
        out.append(ins)
    return out, removed
