"""Target Code Generator translating optimized TAC into target assembly."""

from compiler.codegen.isa import TargetInstruction
from compiler.codegen.reg_alloc import RegisterAllocator

BIN_OP_TO_ASM = {
    "+": "ADD",
    "-": "SUB",
    "*": "MUL",
    "/": "DIV",
    "%": "MOD",
    ">": "CMP_GT",
    "<": "CMP_LT",
    ">=": "CMP_GE",
    "<=": "CMP_LE",
    "==": "CMP_EQ",
    "!=": "CMP_NE",
}


def _is_literal(val):
    if val is None:
        return False
    s = str(val)
    if s in ("TRUE", "FALSE"):
        return True
    if s.startswith('"') or s.startswith("'"):
        return True
    if s.startswith("-"):
        s = s[1:]
    return s.replace(".", "", 1).isdigit() if s else False


class TargetCodeGenerator:
    """Selects target instructions and allocates registers for optimized TAC."""

    def __init__(self):
        self.allocator = RegisterAllocator(num_regs=4)
        self.instructions = []

    def emit(self, op, dst=None, src1=None, src2=None):
        self.instructions.append(TargetInstruction(op, dst, src1, src2))

    def _alloc_write(self, var_name):
        reg, evicted = self.allocator.get_reg(str(var_name))
        if evicted is not None:
            self.emit("STORE", evicted, reg)
        return reg

    def _operand_for_read(self, val):
        if _is_literal(val):
            return val
        name = str(val)
        already_in_reg = name in self.allocator.addr_desc
        reg, evicted = self.allocator.get_reg(name)
        if evicted is not None:
            self.emit("STORE", evicted, reg)
        if not already_in_reg:
            self.emit("LOAD", reg, name)
        return reg

    def generate(self, tac_instructions):
        self.instructions = []
        for ins in tac_instructions:
            op = ins.op

            if op in ("DECL", "ARRAY_DECL"):
                continue

            if op == "LABEL":
                self.allocator.reset()
                self.emit("LABEL", ins.result)
            elif op == "GOTO":
                self.emit("JMP", ins.result)
            elif op == "IF_FALSE":
                cond_reg = self._operand_for_read(ins.arg1)
                self.emit("JZ", cond_reg, ins.result)
            elif op == "IF_TRUE":
                cond_reg = self._operand_for_read(ins.arg1)
                self.emit("JNZ", cond_reg, ins.result)
            elif op == "=":
                src = self._operand_for_read(ins.arg1)
                dst_reg = self._alloc_write(ins.result)
                self.emit("MOV", dst_reg, src)
                self.emit("STORE", ins.result, dst_reg)
            elif op in BIN_OP_TO_ASM:
                s1 = self._operand_for_read(ins.arg1)
                s2 = self._operand_for_read(ins.arg2)
                dst_reg = self._alloc_write(ins.result)
                self.emit(BIN_OP_TO_ASM[op], dst_reg, s1, s2)
                self.emit("STORE", ins.result, dst_reg)
            elif op == "=[]":
                idx_op = self._operand_for_read(ins.arg2)
                dst_reg = self._alloc_write(ins.result)
                self.emit("LOAD", dst_reg, f"{ins.arg1}[{idx_op}]")
            elif op == "[]=":
                val_op = self._operand_for_read(ins.arg2)
                idx_op = self._operand_for_read(ins.arg1)
                self.emit("STORE", f"{ins.result}[{idx_op}]", val_op)
            elif op == "FUNC_BEGIN":
                self.emit("LABEL", f"FN_{ins.result}")
            elif op == "FUNC_END":
                self.emit("RET")
            elif op == "PARAM":
                arg_op = self._operand_for_read(ins.arg1)
                self.emit("PUSH", arg_op)
            elif op == "CALL":
                self.emit("CALL", f"FN_{ins.arg1}", ins.arg2)
                if ins.result is not None:
                    dst_reg = self._alloc_write(ins.result)
                    self.emit("MOV", dst_reg, "R0")
            elif op == "RETURN":
                if ins.arg1 is not None:
                    ret_op = self._operand_for_read(ins.arg1)
                    self.emit("MOV", "R0", ret_op)
                self.emit("RET")
            elif op == "OUTPUT":
                out_op = self._operand_for_read(ins.arg1)
                self.emit("OUT", out_op)

        self.emit("HALT")
        return self.instructions
