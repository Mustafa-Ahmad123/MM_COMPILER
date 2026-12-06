"""LALR(1) Parser built by merging CLR(1) states with identical LR(0) cores."""

from compiler.parser._lr_base import BaseLRParser, build_lr1_automaton
from compiler.parser.grammar import EOF_SYMBOL, Grammar


class LALR1Parser(BaseLRParser):
    """Constructs an LALR(1) parsing table by merging LR(1) cores."""

    name = "LALR(1)"

    def __init__(self, grammar: Grammar):
        super().__init__(grammar)
        aug_start, _, self.prods, lr1_states, lr1_transitions = build_lr1_automaton(grammar)
        self.terminals = grammar.terminals
        self.non_terminals = grammar.non_terminals
        self._merge_and_build(aug_start, lr1_states, lr1_transitions)

    def _merge_and_build(self, aug_start, lr1_states, lr1_transitions):
        core_to_merged_id = {}
        old_to_new = {}
        merged_states = []

        for old_id in range(len(lr1_states)):
            items = lr1_states[old_id]
            core = frozenset((prod_idx, dot) for (prod_idx, dot, _) in items)
            if core not in core_to_merged_id:
                core_to_merged_id[core] = len(merged_states)
                merged_states.append(set())
            new_id = core_to_merged_id[core]
            old_to_new[old_id] = new_id
            merged_states[new_id].update(items)

        self.states = [frozenset(s) for s in merged_states]

        for (old_src, sym), old_dst in lr1_transitions.items():
            src = old_to_new[old_src]
            dst = old_to_new[old_dst]
            if sym in self.terminals:
                self._set_action(src, sym, ("shift", dst))
            elif sym in self.non_terminals:
                self.goto[(src, sym)] = dst

        for state_id in range(len(self.states)):
            items = self.states[state_id]
            for prod_idx, dot, la in items:
                left, right = self.prods[prod_idx]
                if dot == len(right):
                    if left == aug_start and la == EOF_SYMBOL:
                        self._set_action(state_id, EOF_SYMBOL, ("accept",))
                    else:
                        self._set_action(state_id, la, ("reduce", prod_idx))
