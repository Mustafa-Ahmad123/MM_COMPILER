"""Type system: type equivalence, implicit/explicit type conversion, and operator overloading."""

LITERAL_TO_TYPE = {
    "INTEGER_LITERAL": "INTEGER",
    "FLOAT_LITERAL": "FLOAT",
    "STRING_LITERAL": "STRING",
    "CHARACTER_LITERAL": "CHARACTER",
    "BOOLEAN_LITERAL": "BOOL",
}

NUMERIC_TYPES = ("INTEGER", "FLOAT")


def are_types_equivalent(t1, t2):
    """Structural/name type equivalence for MM primitive and array types."""
    if t1 is None or t2 is None:
        return False
    return t1 == t2


def can_convert(src_type, dst_type):
    """Check if src_type can be implicitly widened/converted to dst_type."""
    if are_types_equivalent(src_type, dst_type):
        return True, None
    # Widening conversion: INTEGER -> FLOAT
    if src_type == "INTEGER" and dst_type == "FLOAT":
        return True, "implicit widening INTEGER -> FLOAT"
    return False, f"cannot convert '{src_type}' to '{dst_type}'"


def resolve_binary_op(op, left_type, right_type):
    """Resolve overloaded binary operators (+, -, *, /, %, relational, logical)."""
    if left_type is None or right_type is None:
        return None, None

    # '+' is overloaded for numeric addition and STRING concatenation
    if op == "+":
        if left_type == "STRING" and right_type == "STRING":
            return "STRING", "overloaded '+' (STRING concatenation)"
        if left_type in NUMERIC_TYPES and right_type in NUMERIC_TYPES:
            res = "FLOAT" if "FLOAT" in (left_type, right_type) else "INTEGER"
            note = "implicit INTEGER -> FLOAT" if left_type != right_type else None
            return res, note
        return None, f"operator '+' not defined for '{left_type}' and '{right_type}'"

    if op in ("-", "*", "/"):
        if left_type in NUMERIC_TYPES and right_type in NUMERIC_TYPES:
            res = "FLOAT" if "FLOAT" in (left_type, right_type) else "INTEGER"
            note = "implicit INTEGER -> FLOAT" if left_type != right_type else None
            return res, note
        return None, f"operator '{op}' requires numeric operands, got '{left_type}' and '{right_type}'"

    if op == "%":
        if left_type == "INTEGER" and right_type == "INTEGER":
            return "INTEGER", None
        return None, f"operator '%' requires INTEGER operands, got '{left_type}' and '{right_type}'"

    if op in (">", "<", ">=", "<=", "==", "!="):
        if left_type in NUMERIC_TYPES and right_type in NUMERIC_TYPES:
            return "BOOL", None
        if are_types_equivalent(left_type, right_type) and op in ("==", "!="):
            return "BOOL", None
        return None, f"cannot compare '{left_type}' and '{right_type}' with '{op}'"

    if op in ("AND", "OR"):
        if left_type == "BOOL" and right_type == "BOOL":
            return "BOOL", None
        return None, f"logical operator '{op}' requires BOOL operands, got '{left_type}' and '{right_type}'"

    return None, f"unknown operator '{op}'"


def resolve_unary_op(op, operand_type):
    if operand_type is None:
        return None, None
    if op == "NOT":
        if operand_type == "BOOL":
            return "BOOL", None
        return None, f"operator 'NOT' requires BOOL, got '{operand_type}'"
    if op in ("+", "-"):
        if operand_type in NUMERIC_TYPES:
            return operand_type, None
        return None, f"unary '{op}' requires numeric operand, got '{operand_type}'"
    return None, f"unknown unary operator '{op}'"
