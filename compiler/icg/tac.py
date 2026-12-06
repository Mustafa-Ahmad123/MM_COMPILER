"""Three-Address Code (TAC) instruction and quadruple representation."""


class TACInstruction:
    """Represents a single Three-Address Code instruction / quadruple."""

    def __init__(self, op, arg1=None, arg2=None, result=None):
        self.op = op
        self.arg1 = arg1
        self.arg2 = arg2
        self.result = result

    def to_tac(self):
        op = self.op
        if op == "LABEL":
            return f"{self.result}:"
        if op == "GOTO":
            return f"  GOTO {self.result}"
        if op == "IF_FALSE":
            return f"  IF_FALSE {self.arg1} GOTO {self.result}"
        if op == "IF_TRUE":
            return f"  IF_TRUE {self.arg1} GOTO {self.result}"
        if op == "DECL":
            return f"  DECL {self.arg1} {self.result}"
        if op == "ARRAY_DECL":
            return f"  ARRAY_DECL {self.arg1} {self.result}[{self.arg2}]"
        if op == "=":
            return f"  {self.result} = {self.arg1}"
        if op == "[]=":
            return f"  {self.result}[{self.arg1}] = {self.arg2}"
        if op == "=[]":
            return f"  {self.result} = {self.arg1}[{self.arg2}]"
        if op in ("+", "-", "*", "/", "%", ">", "<", ">=", "<=", "==", "!=", "AND", "OR"):
            return f"  {self.result} = {self.arg1} {op} {self.arg2}"
        if op in ("u+", "u-", "NOT"):
            sym = op[1:] if op.startswith("u") else "NOT "
            return f"  {self.result} = {sym}{self.arg1}"
        if op == "FUNC_BEGIN":
            return f"FUNC_BEGIN {self.result} ({self.arg1})"
        if op == "FUNC_END":
            return f"FUNC_END {self.result}"
        if op == "PARAM_DECL":
            return f"  PARAM_DECL {self.arg1} {self.result}"
        if op == "PARAM":
            return f"  PARAM {self.arg1}"
        if op == "CALL":
            if self.result is not None:
                return f"  {self.result} = CALL {self.arg1}, {self.arg2}"
            return f"  CALL {self.arg1}, {self.arg2}"
        if op == "RETURN":
            return f"  RETURN {self.arg1}" if self.arg1 is not None else "  RETURN"
        if op == "OUTPUT":
            return f"  OUTPUT {self.arg1}"
        if op == "INPUT":
            return f"  INPUT {self.result}"
        return f"  {op} {self.arg1} {self.arg2} {self.result}"


def format_tac(instructions):
    return "\n".join(instr.to_tac() for instr in instructions)


def format_quadruples(instructions):
    lines = [f"  {'#':<4} | {'OP':<12} | {'ARG1':<12} | {'ARG2':<12} | RESULT"]
    lines.append("  " + "-" * 60)
    for idx in range(len(instructions)):
        ins = instructions[idx]
        a1 = str(ins.arg1) if ins.arg1 is not None else "-"
        a2 = str(ins.arg2) if ins.arg2 is not None else "-"
        res = str(ins.result) if ins.result is not None else "-"
        lines.append(f"  {idx + 1:<4} | {ins.op:<12} | {a1:<12} | {a2:<12} | {res}")
    return "\n".join(lines)
