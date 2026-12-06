"""SLR(1) Parser using LR(0) item sets and FOLLOW sets for reductions."""

from compiler.parser._lr_base import BaseLRParser, build_lr0_automaton
from compiler.parser.grammar import EOF_SYMBOL, Grammar


class SLR1Parser(BaseLRParser):
    """Constructs an SLR(1) parsing table and parses input."""

    name = "SLR(1)"

    def __init__(self, grammar: Grammar):
        super().__init__(grammar)
        aug_start, aug_grammar, self.prods, self.states, transitions = build_lr0_automaton(grammar)
        self.terminals = grammar.terminals
        self.non_terminals = grammar.non_terminals
        self.follow = grammar.compute_follow()
        self._build_table(aug_start, transitions)

    def _build_table(self, aug_start, transitions):
        for (i, sym), target in transitions.items():
            if sym in self.terminals:
                self._set_action(i, sym, ("shift", target))
            elif sym in self.non_terminals:
                self.goto[(i, sym)] = target

        for i in range(len(self.states)):
            items = self.states[i]
            for prod_idx, dot in items:
                left, right = self.prods[prod_idx]
                if dot == len(right):
                    if left == aug_start:
                        self._set_action(i, EOF_SYMBOL, ("accept",))
                    else:
                        for t in self.follow[left]:
                            self._set_action(i, t, ("reduce", prod_idx))
