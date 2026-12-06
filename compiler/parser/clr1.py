"""CLR(1) (Canonical LR(1)) Parser with LR(1) item sets and lookaheads."""

from compiler.parser._lr_base import BaseLRParser, build_lr1_automaton
from compiler.parser.grammar import EOF_SYMBOL, Grammar


class CLR1Parser(BaseLRParser):
    """Constructs a Canonical LR(1) parsing table and parses input."""

    name = "CLR(1)"

    def __init__(self, grammar: Grammar):
        super().__init__(grammar)
        aug_start, aug_grammar, self.prods, self.states, transitions = build_lr1_automaton(grammar)
        self.terminals = grammar.terminals
        self.non_terminals = grammar.non_terminals
        self._build_table(aug_start, transitions)

    def _build_table(self, aug_start, transitions):
        for (state_id, sym), target in transitions.items():
            if sym in self.terminals:
                self._set_action(state_id, sym, ("shift", target))
            elif sym in self.non_terminals:
                self.goto[(state_id, sym)] = target

        for state_id in range(len(self.states)):
            items = self.states[state_id]
            for prod_idx, dot, la in items:
                left, right = self.prods[prod_idx]
                if dot == len(right):
                    if left == aug_start and la == EOF_SYMBOL:
                        self._set_action(state_id, EOF_SYMBOL, ("accept",))
                    else:
                        self._set_action(state_id, la, ("reduce", prod_idx))
