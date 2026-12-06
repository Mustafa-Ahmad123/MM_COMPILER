"""MM Compiler Intermediate Code Generation (Three-Address Code) Package."""

from compiler.icg.generator import TACGenerator
from compiler.icg.tac import TACInstruction, format_quadruples, format_tac

__all__ = [
    "TACInstruction",
    "TACGenerator",
    "format_tac",
    "format_quadruples",
]
