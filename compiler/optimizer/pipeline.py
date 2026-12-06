"""Optimization pipeline combining all Phase 6 passes with before/after reporting."""

from compiler.icg.tac import format_tac
from compiler.optimizer.cfg import build_basic_blocks, build_cfg, format_cfg
from compiler.optimizer.local_opt import (
    common_subexpression_elimination,
    constant_folding,
    constant_propagation,
    copy_propagation,
    dead_code_elimination,
)
from compiler.optimizer.loop_and_machine_opt import (
    global_optimization,
    loop_invariant_code_motion,
    machine_dependent_optimization,
)


class CodeOptimizer:
    """Runs all Phase 6 optimization passes and records improvements."""

    def optimize(self, instructions):
        report = []
        original = list(instructions)
        blocks = build_basic_blocks(original)
        edges = build_cfg(blocks)

        curr = list(original)

        curr, n_fold = constant_folding(curr)
        report.append(("Constant Folding", n_fold))

        curr, n_cprop = constant_propagation(curr)
        report.append(("Constant Propagation", n_cprop))

        curr, n_copy = copy_propagation(curr)
        report.append(("Copy Propagation", n_copy))

        curr, n_cse = common_subexpression_elimination(curr)
        report.append(("DAG / Common Subexpression Elimination", n_cse))

        curr, n_licm = loop_invariant_code_motion(curr)
        report.append(("Loop Optimization (LICM)", n_licm))

        curr, n_glob = global_optimization(curr)
        report.append(("Global Optimization (Fixed-Point)", n_glob))

        curr, n_mach = machine_dependent_optimization(curr)
        report.append(("Machine-Dependent (Peephole / Strength)", n_mach))

        curr, n_dce = dead_code_elimination(curr)
        report.append(("Dead-Code Elimination", n_dce))

        return original, curr, blocks, edges, report

    def format_report(self, original, optimized, blocks, edges, report):
        lines = ["--- Basic Blocks & Control-Flow Graph (CFG) ---"]
        lines.append(format_cfg(blocks, edges))
        lines.append("\n--- Optimization Pass Summary ---")
        for name, count in report:
            lines.append(f"  {name:<42}: {count} improvement(s)")
        lines.append(f"\n  Original TAC instructions : {len(original)}")
        lines.append(f"  Optimized TAC instructions: {len(optimized)}")
        lines.append("\n--- Original TAC ---")
        lines.append(format_tac(original))
        lines.append("\n--- Optimized TAC ---")
        lines.append(format_tac(optimized))
        return "\n".join(lines)
