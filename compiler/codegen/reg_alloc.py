"""Register allocator assigning R0..R3 to temporary variables and program values."""


class RegisterAllocator:
    """Manages registers R0..R3 using register and address descriptors."""

    def __init__(self, num_regs=4):
        self.registers = [f"R{i}" for i in range(num_regs)]
        self.reg_desc = {r: None for r in self.registers}
        self.addr_desc = {}
        self.assignments = []
        self.next_evict = 0

    def get_reg(self, var_name):
        """Return (reg, evicted_var) for var_name, allocating or spilling if needed."""
        if var_name in self.addr_desc:
            return self.addr_desc[var_name], None

        for r in self.registers:
            if self.reg_desc[r] is None:
                self._bind(r, var_name)
                return r, None

        chosen = self.registers[self.next_evict]
        self.next_evict = (self.next_evict + 1) % len(self.registers)

        old_var = self.reg_desc[chosen]
        if old_var is not None and old_var in self.addr_desc:
            del self.addr_desc[old_var]

        self._bind(chosen, var_name)
        return chosen, old_var

    def reset(self):
        """Clear active register bindings at basic block / label boundaries."""
        self.reg_desc = {r: None for r in self.registers}
        self.addr_desc.clear()
        self.next_evict = 0

    def _bind(self, reg, var_name):
        self.reg_desc[reg] = var_name
        self.addr_desc[var_name] = reg
        self.assignments.append((var_name, reg))

    def format_allocations(self):
        lines = [f"  {'TEMP / VAR':<14} | ASSIGNED REGISTER"]
        lines.append("  " + "-" * 34)
        seen = set()
        for var_name, reg in self.assignments:
            if (var_name, reg) not in seen:
                seen.add((var_name, reg))
                lines.append(f"  {var_name:<14} | {reg}")
        return "\n".join(lines)
