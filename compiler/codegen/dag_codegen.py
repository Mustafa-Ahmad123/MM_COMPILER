"""DAG-based target code generator minimizing register pressure."""

from compiler.codegen.isa import TargetInstruction

OP_MAP = {
    "+": "ADD",
    "-": "SUB",
    "*": "MUL",
    "/": "DIV",
    "%": "MOD",
}


class DAGCodeGenerator:
    """Generates target assembly from an expression DAG."""

    def __init__(self):
        self.instructions = []
        self.node_regs = {}
        self.reg_counter = 0

    def _next_reg(self):
        reg = f"R{self.reg_counter % 4}"
        self.reg_counter += 1
        return reg

    def generate_from_dag(self, dag_builder):
        """Emit target code for each node in the DAG, reusing already-computed nodes."""
        self.instructions = []
        self.node_regs = {}
        self.reg_counter = 0

        for node in dag_builder.nodes:
            if node.left is None and node.right is None:
                reg = self._next_reg()
                self.instructions.append(TargetInstruction("MOV", reg, node.label))
                self.node_regs[node.num] = reg
            elif node.left is not None and node.right is None:
                src_reg = self.node_regs[node.left]
                self.instructions.append(TargetInstruction("SUB", src_reg, 0, src_reg))
                self.node_regs[node.num] = src_reg
            else:
                l_reg = self.node_regs[node.left]
                r_reg = self.node_regs[node.right]
                dst_reg = self._next_reg()
                asm_op = OP_MAP.get(node.label, "ADD")
                self.instructions.append(TargetInstruction(asm_op, dst_reg, l_reg, r_reg))
                self.node_regs[node.num] = dst_reg

        return self.instructions
