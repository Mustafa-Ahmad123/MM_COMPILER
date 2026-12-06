"""Loop optimization (LICM), global optimization, and machine-dependent peephole passes."""

from compiler.icg.tac import TACInstruction
from compiler.optimizer.cfg import build_basic_blocks, build_cfg
from compiler.optimizer.local_opt import (
    common_subexpression_elimination,
    constant_folding,
    constant_propagation,
    copy_propagation,
    dead_code_elimination,
)


def loop_invariant_code_motion(instructions):
    """Detect simple WHILE/FOR loops and hoist invariant computations before the loop."""
    blocks = build_basic_blocks(instructions)
    edges = build_cfg(blocks)
    block_index = {blocks[i].name: i for i in range(len(blocks))}

    # Find back-edge: B_tail -> B_header where index(B_header) <= index(B_tail)
    hoisted_count = 0
    for b in blocks:
        for succ in edges.get(b.name, []):
            if block_index[succ] <= block_index[b.name]:
                h_idx = block_index[succ]
                t_idx = block_index[b.name]
                loop_blocks = blocks[h_idx:t_idx + 1]

                # Collect variables modified inside the loop
                modified = set()
                for lb in loop_blocks:
                    for ins in lb.instructions:
                        if ins.result is not None and ins.op not in ("LABEL", "GOTO", "IF_FALSE", "IF_TRUE"):
                            modified.add(ins.result)

                # Identify invariant arithmetic expressions inside loop body (not header)
                invariant = []
                for lb in loop_blocks[1:]:
                    kept = []
                    for ins in lb.instructions:
                        if (
                            ins.op in ("+", "-", "*", "/", "%")
                            and ins.arg1 not in modified
                            and ins.arg2 not in modified
                        ):
                            invariant.append(ins)
                            hoisted_count += 1
                        else:
                            kept.append(ins)
                    lb.instructions = kept

                if invariant:
                    # Insert hoisted instructions right before loop header
                    pre_block = blocks[h_idx - 1] if h_idx > 0 else None
                    if pre_block is not None:
                        pre_block.instructions.extend(invariant)
                    else:
                        blocks[h_idx].instructions = invariant + blocks[h_idx].instructions

    if hoisted_count == 0:
        return instructions, 0

    rebuilt = []
    for b in blocks:
        rebuilt.extend(b.instructions)
    return rebuilt, hoisted_count


def global_optimization(instructions):
    """Iteratively apply folding, propagation, CSE, and DCE across the whole program."""
    curr = list(instructions)
    total_changes = 0
    for _ in range(4):
        curr, c1 = constant_folding(curr)
        curr, c2 = constant_propagation(curr)
        curr, c3 = copy_propagation(curr)
        curr, c4 = common_subexpression_elimination(curr)
        curr, c5 = dead_code_elimination(curr)
        step_total = c1 + c2 + c3 + c4 + c5
        total_changes += step_total
        if step_total == 0:
            break
    return curr, total_changes


def machine_dependent_optimization(instructions):
    """Peephole & strength-reduction optimizations (x * 2 -> x + x, x + 0 -> x, etc.)."""
    out = []
    count = 0
    i = 0
    while i < len(instructions):
        ins = instructions[i]

        # Strength reduction: x * 2 -> x + x
        if ins.op == "*" and str(ins.arg2) == "2":
            out.append(TACInstruction("+", ins.arg1, ins.arg1, ins.result))
            count += 1
            i += 1
            continue

        # Algebraic identities
        if ins.op == "+" and str(ins.arg2) == "0":
            out.append(TACInstruction("=", ins.arg1, None, ins.result))
            count += 1
            i += 1
            continue
        if ins.op == "-" and str(ins.arg2) == "0":
            out.append(TACInstruction("=", ins.arg1, None, ins.result))
            count += 1
            i += 1
            continue
        if ins.op == "*" and str(ins.arg2) == "1":
            out.append(TACInstruction("=", ins.arg1, None, ins.result))
            count += 1
            i += 1
            continue
        if ins.op == "*" and str(ins.arg2) == "0":
            out.append(TACInstruction("=", "0", None, ins.result))
            count += 1
            i += 1
            continue

        # Peephole: GOTO L immediately followed by L:
        if ins.op == "GOTO" and i + 1 < len(instructions):
            nxt = instructions[i + 1]
            if nxt.op == "LABEL" and nxt.result == ins.result:
                count += 1
                i += 1
                continue

        out.append(ins)
        i += 1

    return out, count
