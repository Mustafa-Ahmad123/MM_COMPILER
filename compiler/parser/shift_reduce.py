"""Bottom-Up Shift-Reduce Parser for MM."""

from compiler.parser.grammar import EOF_SYMBOL, Grammar


class ShiftReduceParser:
    """General bottom-up shift-reduce parser with handle reduction and trace."""

    def __init__(self, grammar: Grammar):
        self.grammar = grammar
        self.rules = []
        for i, j in grammar.productions.items():
            for rule in j:
                self.rules.append((i, rule))

    def _find_handle(self, stack, lookahead):
        """Find a matching rule on top of stack, respecting + vs * precedence."""
        for i, j in sorted(self.rules, key=lambda r: len(r[1]), reverse=True):
            n = len(j)
            if n > 0 and stack[-n:] == j:
                # Don't reduce to E if '*' follows (Wait for T * F)
                if i == "E" and lookahead == "*":
                    continue
                # Don't reduce T -> E when T is the right operand of '*'
                if i == "E" and j == ["T"] and len(stack) >= 2 and stack[-2] == "*":
                    continue
                return i, j
        return None

    def parse(self, symbols, trace=False):
        """Parse input symbols ending with '$' using shift-reduce actions."""
        if not symbols or symbols[-1] != EOF_SYMBOL:
            symbols = list(symbols) + [EOF_SYMBOL]

        norm = ["id" if s == "num" else s for s in symbols]
        stack = []
        pos = 0
        steps = []
        errors = []

        while True:
            lookahead = norm[pos]

            # Try reducing as long as a valid handle is on top of stack
            handle = self._find_handle(stack, lookahead)
            if handle is not None:
                i, j = handle
                stack = stack[:-len(j)] + [i]
                steps.append((" ".join(stack), " ".join(norm[pos:]), f"REDUCE {i} -> {' '.join(j)}"))
                continue

            if stack == [self.grammar.start_symbol] and lookahead == EOF_SYMBOL:
                steps.append((" ".join(stack), " ".join(norm[pos:]), "ACCEPT"))
                break

            if lookahead != EOF_SYMBOL:
                stack.append(lookahead)
                pos += 1
                steps.append((" ".join(stack), " ".join(norm[pos:]), f"SHIFT '{lookahead}'"))
            else:
                msg = f"Shift-Reduce Syntax Error: cannot reduce stack {stack}"
                errors.append(msg)
                steps.append((" ".join(stack), " ".join(norm[pos:]), f"ERROR: {msg}"))
                break

        if trace:
            self.print_trace(steps)

        return len(errors) == 0, errors, steps

    def print_trace(self, steps):
        print(f"  {'STACK':<28} | {'INPUT':<24} | ACTION")
        print("  " + "-" * 76)
        for stack_s, input_s, action in steps:
            print(f"  {stack_s:<28} | {input_s:<24} | {action}")
