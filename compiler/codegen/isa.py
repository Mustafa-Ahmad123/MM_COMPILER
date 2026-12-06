"""Target Instruction Set Architecture (ISA) and instruction cost calculation."""

ISA_SPEC = {
    "MOV": "Move immediate/register/memory into destination",
    "ADD": "Add two operands into destination",
    "SUB": "Subtract second operand from first into destination",
    "MUL": "Multiply two operands into destination",
    "DIV": "Divide first operand by second into destination",
    "MOD": "Modulo of first operand by second into destination",
    "CMP_GT": "Set destination = 1 if op1 > op2 else 0",
    "CMP_LT": "Set destination = 1 if op1 < op2 else 0",
    "CMP_GE": "Set destination = 1 if op1 >= op2 else 0",
    "CMP_LE": "Set destination = 1 if op1 <= op2 else 0",
    "CMP_EQ": "Set destination = 1 if op1 == op2 else 0",
    "CMP_NE": "Set destination = 1 if op1 != op2 else 0",
    "JMP": "Unconditional jump to label",
    "JZ": "Jump to label if register == 0 (FALSE)",
    "JNZ": "Jump to label if register != 0 (TRUE)",
    "LOAD": "Load from memory/array into register",
    "STORE": "Store register/value into memory/array",
    "PUSH": "Push argument onto call stack",
    "CALL": "Call subroutine/function",
    "RET": "Return from subroutine",
    "OUT": "Output register/value",
    "LABEL": "Branch target label",
    "HALT": "Stop execution",
}


class TargetInstruction:
    """Represents one target assembly instruction with its cost."""

    def __init__(self, op, dst=None, src1=None, src2=None):
        self.op = op
        self.dst = dst
        self.src1 = src1
        self.src2 = src2
        self.cost = self._calc_cost()

    def _is_reg(self, operand):
        return isinstance(operand, str) and operand.startswith("R") and operand[1:].isdigit()

    def _calc_cost(self):
        if self.op in ("LABEL", "HALT"):
            return 0
        if self.op in ("JMP", "JZ", "JNZ", "CALL", "RET"):
            return 2
        cost = 1
        for operand in (self.dst, self.src1, self.src2):
            if operand is not None and not self._is_reg(operand):
                cost += 1
        return cost

    def to_asm(self):
        if self.op == "LABEL":
            return f"{self.dst}:"
        parts = [p for p in (self.dst, self.src1, self.src2) if p is not None]
        if not parts:
            return f"  {self.op}"
        return f"  {self.op:<7} {', '.join(str(p) for p in parts)}"


def total_code_cost(instructions):
    return sum(ins.cost for ins in instructions)


def format_target_code(instructions):
    lines = []
    for ins in instructions:
        if ins.op == "LABEL":
            lines.append(ins.to_asm())
        else:
            lines.append(f"{ins.to_asm():<34} ; cost = {ins.cost}")
    lines.append(f"\n  Total Target Instructions : {len(instructions)}")
    lines.append(f"  Total Instruction Cost    : {total_code_cost(instructions)}")
    return "\n".join(lines)
