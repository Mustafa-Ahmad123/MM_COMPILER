"""Basic Block identification and Control-Flow Graph (CFG) construction for TAC."""


class BasicBlock:
    def __init__(self, name, instructions):
        self.name = name
        self.instructions = instructions


def build_basic_blocks(instructions):
    """Partition TAC instructions into basic blocks using leader rules."""
    if not instructions:
        return []

    leaders = {0}
    label_to_pos = {}
    for i in range(len(instructions)):
        if instructions[i].op == "LABEL":
            label_to_pos[instructions[i].result] = i

    for i in range(len(instructions)):
        ins = instructions[i]
        if ins.op in ("GOTO", "IF_FALSE", "IF_TRUE"):
            if ins.result in label_to_pos:
                leaders.add(label_to_pos[ins.result])
            if i + 1 < len(instructions):
                leaders.add(i + 1)
        elif ins.op in ("FUNC_BEGIN", "FUNC_END"):
            leaders.add(i)
            if i + 1 < len(instructions):
                leaders.add(i + 1)

    sorted_leaders = sorted(leaders)
    blocks = []
    for i in range(len(sorted_leaders)):
        start = sorted_leaders[i]
        end = sorted_leaders[i + 1] if i + 1 < len(sorted_leaders) else len(instructions)
        blocks.append(BasicBlock(f"B{i + 1}", instructions[start:end]))
    return blocks


def build_cfg(blocks):
    """Build directed CFG adjacency list {block_name: [successor_names]}."""
    label_to_block = {}
    for b in blocks:
        if b.instructions and b.instructions[0].op == "LABEL":
            label_to_block[b.instructions[0].result] = b.name

    edges = {b.name: [] for b in blocks}
    for i in range(len(blocks)):
        b = blocks[i]
        if not b.instructions:
            continue
        last = b.instructions[-1]
        if last.op == "GOTO":
            target = label_to_block.get(last.result)
            if target is not None:
                edges[b.name].append(target)
        elif last.op in ("IF_FALSE", "IF_TRUE"):
            target = label_to_block.get(last.result)
            if target is not None:
                edges[b.name].append(target)
            if i + 1 < len(blocks):
                edges[b.name].append(blocks[i + 1].name)
        elif last.op not in ("RETURN", "FUNC_END"):
            if i + 1 < len(blocks):
                edges[b.name].append(blocks[i + 1].name)

    return edges


def format_cfg(blocks, edges):
    lines = []
    for b in blocks:
        succs = ", ".join(edges.get(b.name, [])) or "EXIT"
        lines.append(f"  {b.name} -> [{succs}]")
        for ins in b.instructions:
            lines.append(f"    {ins.to_tac().strip()}")
    return "\n".join(lines)
