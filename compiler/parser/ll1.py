"""LL(1) Predictive Table-Driven Parser for MM."""

from compiler.parser.grammar import EPSILON, EOF_SYMBOL, Grammar


class LL1Parser:
    """Constructs an LL(1) parsing table from FIRST/FOLLOW sets and parses input."""

    def __init__(self, grammar: Grammar):
        self.grammar = grammar
        self.first = grammar.compute_first()
        self.follow = grammar.compute_follow(self.first)
        self.table = {}
        self.conflicts = []
        self._build_table()

    def _build_table(self):
        for i, j in self.grammar.productions.items():
            for rule in j:
                first_rule = self.grammar.first_of_sequence(rule, self.first)
                for terminal in first_rule - {EPSILON}:
                    self._add_entry(i, terminal, rule)

                if EPSILON in first_rule:
                    for terminal in self.follow[i]:
                        self._add_entry(i, terminal, rule)

    def _add_entry(self, non_terminal, terminal, rule):
        key = (non_terminal, terminal)
        if key in self.table and self.table[key] != rule:
            self.conflicts.append(
                f"LL(1) conflict at M[{non_terminal}, {terminal}]: "
                f"{self.table[key]} vs {rule}"
            )
        else:
            self.table[key] = rule

    def is_ll1(self):
        return len(self.conflicts) == 0

    def parse(self, symbols, trace=False):
        """Parse a list of terminal symbols ending with '$'."""
        if not symbols or symbols[-1] != EOF_SYMBOL:
            symbols = list(symbols) + [EOF_SYMBOL]

        stack = [EOF_SYMBOL, self.grammar.start_symbol]
        idx = 0
        nts = set(self.grammar.non_terminals)
        steps = []
        errors = []

        while stack:
            top = stack[-1]
            lookahead = symbols[idx]

            if top == EOF_SYMBOL and lookahead == EOF_SYMBOL:
                steps.append((" ".join(stack), " ".join(symbols[idx:]), "ACCEPT"))
                break

            if top not in nts:
                if top == lookahead:
                    steps.append((" ".join(stack), " ".join(symbols[idx:]), f"MATCH '{lookahead}'"))
                    stack.pop()
                    idx += 1
                else:
                    msg = f"LL(1) Syntax Error: expected '{top}', found '{lookahead}'"
                    errors.append(msg)
                    steps.append((" ".join(stack), " ".join(symbols[idx:]), f"ERROR: {msg}"))
                    break
            else:
                prod = self.table.get((top, lookahead))
                if prod is None:
                    expected = sorted(t for (nt, t) in self.table if nt == top)
                    msg = (
                        f"LL(1) Syntax Error at '{lookahead}': "
                        f"no rule for {top} (expected one of {expected})"
                    )
                    errors.append(msg)
                    steps.append((" ".join(stack), " ".join(symbols[idx:]), f"ERROR: {msg}"))
                    break

                rhs_str = " ".join(prod)
                steps.append((" ".join(stack), " ".join(symbols[idx:]), f"{top} -> {rhs_str}"))
                stack.pop()
                if prod != [EPSILON]:
                    for sym in reversed(prod):
                        stack.append(sym)

        if trace:
            self.print_trace(steps)

        return len(errors) == 0, errors, steps

    def format_table(self):
        terminals = sorted(set(t for (_, t) in self.table))
        lines = [f"  {'Non-Terminal':<12} | " + " | ".join(f"{t:<14}" for t in terminals)]
        lines.append("  " + "-" * (15 + 17 * len(terminals)))
        for nt in self.grammar.non_terminals:
            row = []
            for t in terminals:
                rule = self.table.get((nt, t))
                cell = f"{nt}->{' '.join(rule)}" if rule else "-"
                row.append(f"{cell:<14}")
            lines.append(f"  {nt:<12} | " + " | ".join(row))
        return "\n".join(lines)

    def print_trace(self, steps):
        print(f"  {'STACK':<32} | {'INPUT':<28} | ACTION")
        print("  " + "-" * 84)
        for stack_s, input_s, action in steps:
            print(f"  {stack_s:<32} | {input_s:<28} | {action}")
