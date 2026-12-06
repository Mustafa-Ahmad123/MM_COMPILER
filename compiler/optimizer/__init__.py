"""MM Compiler Code Optimization Package (Phase 6)."""

from compiler.optimizer.cfg import BasicBlock, build_basic_blocks, build_cfg, format_cfg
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
from compiler.optimizer.pipeline import CodeOptimizer

__all__ = [
    "BasicBlock",
    "build_basic_blocks",
    "build_cfg",
    "format_cfg",
    "constant_folding",
    "constant_propagation",
    "copy_propagation",
    "common_subexpression_elimination",
    "dead_code_elimination",
    "loop_invariant_code_motion",
    "global_optimization",
    "machine_dependent_optimization",
    "CodeOptimizer",
]
