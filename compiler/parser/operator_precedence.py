"""Operator Precedence Parser for MM expressions."""

from compiler.parser.grammar import EOF_SYMBOL

# Operator precedence table: '>' (reduce), '<' (shift), '=' (equal), None (error)
OPERATORS = ["id", "+", "-", "*", "/", "%", "(", ")", EOF_SYMBOL]

# Precedence rank (higher = tighter binding)
PRECEDENCE = {
    EOF_SYMBOL: 0,
    "(": 1,
    ")": 1,
    "+": 2,
    "-": 2,
    "*": 3,
    "/": 3,
    "%": 3,
    "id": 4,
}


def build_precedence_relation(op1, op2):
    """Return '<', '>', '=', or None between stack top terminal op1 and input op2."""
    if op1 == "(" and op2 == ")":
        return "="
    if op1 == EOF_SYMBOL and op2 == EOF_SYMBOL:
        return "="
    if op1 == "(" and op2 == EOF_SYMBOL:
        return None
    if op1 == EOF_SYMBOL and op2 == ")":
        return None
    if op1 == "id" and op2 in ("id", "("):
        return None
    if op1 == ")" and op2 in ("id", "("):
        return None
    if op2 == "(":
        return "<"
    if op1 == "(":
        return "<"
    if op1 == ")":
        return ">"
    if op2 == ")":
        return ">"
    if op1 == "id":
        return ">"
    if op2 == "id":
        return "<"
    if op1 == EOF_SYMBOL:
        return "<"
    if op2 == EOF_SYMBOL:
        return ">"

    # Left-associative binary operators: equal or higher precedence reduces
    return ">" if PRECEDENCE[op1] >= PRECEDENCE[op2] else "<"


class OperatorPrecedenceParser:
    """Bottom-up operator precedence parser for arithmetic expressions."""

    def __init__(self):
        self.table = {
            (op1, op2): build_precedence_relation(op1, op2)
            for op1 in OPERATORS
            for op2 in OPERATORS
        }

    def parse(self, symbols, trace=False):
        """Parse an expression token stream (using 'id' for operands/nums) ending with '$'."""
        if not symbols or symbols[-1] != EOF_SYMBOL:
            symbols = list(symbols) + [EOF_SYMBOL]

        # Normalize numeric/literal operands to 'id' for operator-precedence parsing
        norm = [
            "id" if s in ("num", "str", "char", "bool") else s
            for s in symbols
        ]

        stack = [EOF_SYMBOL]
        idx = 0
        steps = []
        errors = []

        while True:
            top_term = next(s for s in reversed(stack) if s != "E")
            lookahead = norm[idx]

            if lookahead not in OPERATORS:
                msg = f"Operator Precedence Error: unexpected symbol '{lookahead}'"
                errors.append(msg)
                steps.append((" ".join(stack), " ".join(norm[idx:]), f"ERROR: {msg}"))
                break

            if top_term == EOF_SYMBOL and lookahead == EOF_SYMBOL:
                steps.append((" ".join(stack), " ".join(norm[idx:]), "ACCEPT"))
                break

            rel = self.table.get((top_term, lookahead))
            if rel in ("<", "="):
                steps.append((" ".join(stack), " ".join(norm[idx:]), f"SHIFT '{lookahead}' ({rel})"))
                stack.append(lookahead)
                idx += 1
            elif rel == ">":
                # Reduce handle on top of stack
                if stack[-1] == "id":
                    stack.pop()
                    stack.append("E")
                    steps.append((" ".join(stack), " ".join(norm[idx:]), "REDUCE E -> id"))
                elif len(stack) >= 3 and stack[-3:] == ["(", "E", ")"]:
                    stack[-3:] = ["E"]
                    steps.append((" ".join(stack), " ".join(norm[idx:]), "REDUCE E -> ( E )"))
                elif len(stack) >= 3 and stack[-3] == "E" and stack[-2] in ("+", "-", "*", "/", "%") and stack[-1] == "E":
                    op = stack[-2]
                    stack[-3:] = ["E"]
                    steps.append((" ".join(stack), " ".join(norm[idx:]), f"REDUCE E -> E {op} E"))
                else:
                    msg = f"Operator Precedence Error: invalid handle near '{lookahead}'"
                    errors.append(msg)
                    steps.append((" ".join(stack), " ".join(norm[idx:]), f"ERROR: {msg}"))
                    break
            else:
                msg = f"Operator Precedence Error: invalid pair ({top_term}, {lookahead})"
                errors.append(msg)
                steps.append((" ".join(stack), " ".join(norm[idx:]), f"ERROR: {msg}"))
                break

        accepted = len(errors) == 0 and stack == [EOF_SYMBOL, "E"]
        if len(errors) == 0 and not accepted:
            errors.append("Operator Precedence Error: expression did not reduce to E")

        if trace:
            self.print_trace(steps)

        return accepted, errors, steps

    def format_table(self):
        lines = [f"  {'Op':<4} | " + " | ".join(f"{op:<3}" for op in OPERATORS)]
        lines.append("  " + "-" * (7 + 6 * len(OPERATORS)))
        for op1 in OPERATORS:
            row = " | ".join(f"{(self.table[(op1, op2)] or '.'):<3}" for op2 in OPERATORS)
            lines.append(f"  {op1:<4} | {row}")
        return "\n".join(lines)

    def print_trace(self, steps):
        print(f"  {'STACK':<28} | {'INPUT':<24} | ACTION")
        print("  " + "-" * 76)
        for stack_s, input_s, action in steps:
            print(f"  {stack_s:<28} | {input_s:<24} | {action}")
