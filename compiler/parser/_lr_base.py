"""Shared LR(0)/SLR(1)/CLR(1)/LALR(1) table construction and table-driven engine."""

from compiler.parser.grammar import EPSILON, EOF_SYMBOL, Grammar


def augment_grammar(grammar: Grammar):
    """Return augmented grammar S' -> S and numbered productions list."""
    aug_start = f"{grammar.start_symbol}'"
    while aug_start in grammar.productions:
        aug_start += "'"

    prods = [(aug_start, [grammar.start_symbol])]
    for i, j in grammar.productions.items():
        for rule in j:
            prods.append((i, [] if rule == [EPSILON] else list(rule)))

    aug_dict = {aug_start: [[grammar.start_symbol]]}
    for i, j in grammar.productions.items():
        aug_dict[i] = [list(rule) for rule in j]

    return aug_start, Grammar(aug_start, aug_dict), prods


def closure_lr0(items, prods, non_terminals):
    """Compute LR(0) closure of a set of (prod_idx, dot_pos) items."""
    closure_set = set(items)
    added = True
    while added:
        added = False
        for prod_idx, dot in list(closure_set):
            _, rule = prods[prod_idx]
            if dot < len(rule):
                sym = rule[dot]
                if sym in non_terminals:
                    for idx in range(len(prods)):
                        head = prods[idx][0]
                        if head == sym and (idx, 0) not in closure_set:
                            closure_set.add((idx, 0))
                            added = True
    return frozenset(closure_set)


def goto_lr0(items, symbol, prods, non_terminals):
    """Compute LR(0) GOTO(items, symbol)."""
    moved = {
        (prod_idx, dot + 1)
        for prod_idx, dot in items
        if dot < len(prods[prod_idx][1]) and prods[prod_idx][1][dot] == symbol
    }
    return closure_lr0(moved, prods, non_terminals) if moved else frozenset()


def build_lr0_automaton(grammar: Grammar):
    """Build canonical collection of LR(0) item sets and transitions."""
    aug_start, aug_grammar, prods = augment_grammar(grammar)
    nts = set(aug_grammar.non_terminals)
    symbols = aug_grammar.terminals + aug_grammar.non_terminals

    start_state = closure_lr0({(0, 0)}, prods, nts)
    states = [start_state]
    state_map = {start_state: 0}
    transitions = {}

    queue = [0]
    while queue:
        state_id = queue.pop(0)
        state = states[state_id]
        for sym in symbols:
            if sym == aug_start:
                continue
            target = goto_lr0(state, sym, prods, nts)
            if target:
                if target not in state_map:
                    state_map[target] = len(states)
                    states.append(target)
                    queue.append(state_map[target])
                transitions[(state_id, sym)] = state_map[target]

    return aug_start, aug_grammar, prods, states, transitions


def closure_lr1(items, prods, aug_grammar, first_sets):
    """Compute LR(1) closure of a set of (prod_idx, dot_pos, lookahead) items."""
    nts = set(aug_grammar.non_terminals)
    closure_set = set(items)
    added = True
    while added:
        added = False
        for prod_idx, dot, la in list(closure_set):
            _, rule = prods[prod_idx]
            if dot < len(rule):
                sym = rule[dot]
                if sym in nts:
                    beta_la = rule[dot + 1:] + [la]
                    lookaheads = aug_grammar.first_of_sequence(beta_la, first_sets) - {EPSILON}
                    for idx in range(len(prods)):
                        head = prods[idx][0]
                        if head == sym:
                            for b in lookaheads:
                                item = (idx, 0, b)
                                if item not in closure_set:
                                    closure_set.add(item)
                                    added = True
    return frozenset(closure_set)


def goto_lr1(items, symbol, prods, aug_grammar, first_sets):
    """Compute LR(1) GOTO(items, symbol)."""
    moved = {
        (prod_idx, dot + 1, la)
        for prod_idx, dot, la in items
        if dot < len(prods[prod_idx][1]) and prods[prod_idx][1][dot] == symbol
    }
    return closure_lr1(moved, prods, aug_grammar, first_sets) if moved else frozenset()


def build_lr1_automaton(grammar: Grammar):
    """Build canonical collection of LR(1) item sets and transitions."""
    aug_start, aug_grammar, prods = augment_grammar(grammar)
    first_sets = aug_grammar.compute_first()
    symbols = aug_grammar.terminals + aug_grammar.non_terminals

    start_state = closure_lr1({(0, 0, EOF_SYMBOL)}, prods, aug_grammar, first_sets)
    states = [start_state]
    state_map = {start_state: 0}
    transitions = {}

    queue = [0]
    while queue:
        state_id = queue.pop(0)
        state = states[state_id]
        for sym in symbols:
            if sym == aug_start:
                continue
            target = goto_lr1(state, sym, prods, aug_grammar, first_sets)
            if target:
                if target not in state_map:
                    state_map[target] = len(states)
                    states.append(target)
                    queue.append(state_map[target])
                transitions[(state_id, sym)] = state_map[target]

    return aug_start, aug_grammar, prods, states, transitions


class BaseLRParser:
    """Shared table-driven LR parser runner and table formatter."""

    name = "LR"

    def __init__(self, grammar: Grammar):
        self.grammar = grammar
        self.action = {}
        self.goto = {}
        self.conflicts = []
        self.states = []
        self.prods = []
        self.terminals = []
        self.non_terminals = []

    def _set_action(self, state_id, terminal, value):
        key = (state_id, terminal)
        if key in self.action and self.action[key] != value:
            self.conflicts.append(
                f"{self.name} conflict at state {state_id}, '{terminal}': "
                f"{self.action[key]} vs {value}"
            )
            # Prefer shift over reduce on shift-reduce conflict
            if value[0] == "shift" and self.action[key][0] == "reduce":
                self.action[key] = value
        else:
            self.action[key] = value

    def has_conflicts(self):
        return len(self.conflicts) > 0

    def parse(self, symbols, trace=False):
        """Parse input symbols ending with '$' using ACTION/GOTO tables."""
        if not symbols or symbols[-1] != EOF_SYMBOL:
            symbols = list(symbols) + [EOF_SYMBOL]

        norm = ["id" if s == "num" else s for s in symbols]
        state_stack = [0]
        sym_stack = []
        idx = 0
        steps = []
        errors = []

        while True:
            state = state_stack[-1]
            lookahead = norm[idx]
            act = self.action.get((state, lookahead))

            if act is None:
                expected = sorted(t for (st, t) in self.action if st == state)
                msg = (
                    f"{self.name} Syntax Error at '{lookahead}' (state {state}): "
                    f"expected one of {expected}"
                )
                errors.append(msg)
                steps.append((str(state_stack), " ".join(norm[idx:]), f"ERROR: {msg}"))
                break

            kind = act[0]
            if kind == "shift":
                next_state = act[1]
                steps.append((str(state_stack), " ".join(norm[idx:]), f"SHIFT {next_state}"))
                sym_stack.append(lookahead)
                state_stack.append(next_state)
                idx += 1
            elif kind == "reduce":
                prod_idx = act[1]
                head, body = self.prods[prod_idx]
                for _ in body:
                    sym_stack.pop()
                    state_stack.pop()
                top_state = state_stack[-1]
                goto_state = self.goto.get((top_state, head))
                if goto_state is None:
                    msg = f"{self.name} Error: missing GOTO({top_state}, {head})"
                    errors.append(msg)
                    steps.append((str(state_stack), " ".join(norm[idx:]), f"ERROR: {msg}"))
                    break
                sym_stack.append(head)
                state_stack.append(goto_state)
                body_str = " ".join(body) if body else EPSILON
                steps.append((str(state_stack), " ".join(norm[idx:]), f"REDUCE {head} -> {body_str}"))
            elif kind == "accept":
                steps.append((str(state_stack), " ".join(norm[idx:]), "ACCEPT"))
                break

        if trace:
            self.print_trace(steps)

        return len(errors) == 0, errors, steps

    def format_table(self):
        terms = self.terminals + [EOF_SYMBOL]
        nts = self.non_terminals
        header = (
            f"  {'State':<5} | "
            + " | ".join(f"{t:<6}" for t in terms)
            + " || "
            + " | ".join(f"{nt:<4}" for nt in nts)
        )
        lines = [header, "  " + "-" * len(header)]
        for s in range(len(self.states)):
            act_cells = []
            for t in terms:
                act = self.action.get((s, t))
                if act is None:
                    cell = "-"
                elif act[0] == "shift":
                    cell = f"s{act[1]}"
                elif act[0] == "reduce":
                    cell = f"r{act[1]}"
                else:
                    cell = "acc"
                act_cells.append(f"{cell:<6}")
            goto_cells = [
                f"{str(self.goto.get((s, nt), '-')):<4}"
                for nt in nts
            ]
            lines.append(f"  {s:<5} | " + " | ".join(act_cells) + " || " + " | ".join(goto_cells))
        return "\n".join(lines)

    def print_trace(self, steps):
        print(f"  {'STATES':<26} | {'INPUT':<24} | ACTION")
        print("  " + "-" * 74)
        for st_s, in_s, act in steps:
            print(f"  {st_s:<26} | {in_s:<24} | {act}")
