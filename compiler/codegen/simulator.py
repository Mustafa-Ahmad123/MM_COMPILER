"""Simulated Target Machine (VM) to execute generated target assembly."""


class TargetSimulator:
    """Executes TargetInstruction lists and captures runtime output."""

    def __init__(self):
        self.regs = {"R0": 0, "R1": 0, "R2": 0, "R3": 0}
        self.memory = {}
        self.outputs = []

    def _val(self, operand):
        if operand is None:
            return 0
        if isinstance(operand, (int, float)):
            return operand
        s = str(operand)
        if s in self.regs:
            return self.regs[s]
        if s == "TRUE":
            return 1
        if s == "FALSE":
            return 0
        if s.startswith('"') and s.endswith('"'):
            return s[1:-1]
        if s.startswith("'") and s.endswith("'"):
            return s[1:-1]
        if s.lstrip("-").isdigit():
            return int(s)
        if s.lstrip("-").replace(".", "", 1).isdigit():
            return float(s)
        return self.memory.get(s, 0)

    def run(self, instructions, max_steps=1000):
        self.regs = {"R0": 0, "R1": 0, "R2": 0, "R3": 0}
        self.memory = {}
        self.outputs = []

        labels = {}
        for i in range(len(instructions)):
            if instructions[i].op == "LABEL":
                labels[instructions[i].dst] = i

        pc = 0
        steps = 0
        while pc < len(instructions) and steps < max_steps:
            steps += 1
            ins = instructions[pc]
            op = ins.op

            if op in ("LABEL", "PUSH"):
                pc += 1
                continue
            if op == "HALT":
                break
            if op == "JMP":
                pc = labels.get(ins.dst, pc + 1)
                continue
            if op == "JZ":
                if self._val(ins.dst) == 0:
                    pc = labels.get(ins.src1, pc + 1)
                    continue
            elif op == "JNZ":
                if self._val(ins.dst) != 0:
                    pc = labels.get(ins.src1, pc + 1)
                    continue
            elif op == "MOV":
                self.regs[ins.dst] = self._val(ins.src1)
            elif op == "STORE":
                self.memory[ins.dst] = self._val(ins.src1)
            elif op == "LOAD":
                self.regs[ins.dst] = self.memory.get(ins.src1, 0)
            elif op == "ADD":
                self.regs[ins.dst] = self._val(ins.src1) + self._val(ins.src2)
            elif op == "SUB":
                self.regs[ins.dst] = self._val(ins.src1) - self._val(ins.src2)
            elif op == "MUL":
                self.regs[ins.dst] = self._val(ins.src1) * self._val(ins.src2)
            elif op == "DIV":
                d = self._val(ins.src2)
                self.regs[ins.dst] = self._val(ins.src1) / d if d != 0 else 0
            elif op == "MOD":
                d = self._val(ins.src2)
                self.regs[ins.dst] = self._val(ins.src1) % d if d != 0 else 0
            elif op == "CMP_GT":
                self.regs[ins.dst] = 1 if self._val(ins.src1) > self._val(ins.src2) else 0
            elif op == "CMP_LT":
                self.regs[ins.dst] = 1 if self._val(ins.src1) < self._val(ins.src2) else 0
            elif op == "CMP_GE":
                self.regs[ins.dst] = 1 if self._val(ins.src1) >= self._val(ins.src2) else 0
            elif op == "CMP_LE":
                self.regs[ins.dst] = 1 if self._val(ins.src1) <= self._val(ins.src2) else 0
            elif op == "CMP_EQ":
                self.regs[ins.dst] = 1 if self._val(ins.src1) == self._val(ins.src2) else 0
            elif op == "CMP_NE":
                self.regs[ins.dst] = 1 if self._val(ins.src1) != self._val(ins.src2) else 0
            elif op == "OUT":
                self.outputs.append(str(self._val(ins.dst)))

            pc += 1

        return self.outputs, self.regs, self.memory
