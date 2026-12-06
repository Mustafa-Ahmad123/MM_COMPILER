"""Grammar representation, transformations, and FIRST/FOLLOW computation for MM."""

EPSILON = "ε"
EOF_SYMBOL = "$"


class Grammar:
    """Represents a Context-Free Grammar (CFG) with transformation & analysis utilities."""

    def __init__(self, start_symbol, productions):
        self.start_symbol = start_symbol
        self.productions = {}
        for i, j in productions.items():
            self.productions[i] = []
            for rule in j:
                self.productions[i].append(list(rule))
        self.non_terminals = list(self.productions.keys())
        self.terminals = self._collect_terminals()

    def _collect_terminals(self):
        syms = []
        seen = set()
        nts = set(self.productions.keys())
        for j in self.productions.values():
            for rule in j:
                for sym in rule:
                    if sym != EPSILON and sym not in nts and sym not in seen:
                        seen.add(sym)
                        syms.append(sym)
        return syms

    def _fresh_non_terminal(self, base):
        candidate = f"{base}'"
        while candidate in self.productions:
            candidate += "'"
        return candidate

    def eliminate_left_recursion(self):
        """Return a new Grammar with indirect and immediate left recursion removed."""
        nts = list(self.productions.keys())

        # Make a copy of productions
        prods = {}
        for nt in nts:
            prods[nt] = []
            for rule in self.productions[nt]:
                prods[nt].append(list(rule))

        # Process each non-terminal
        for i in range(len(nts)):
            ai = nts[i]

            # Step 1: Remove indirect left recursion
            for j in range(i):
                aj = nts[j]
                updated = []

                for rule in prods[ai]:
                    if rule and rule[0] == aj:
                        for aj_rule in prods[aj]:
                            if aj_rule == [EPSILON]:
                                updated.append(rule[1:] if rule[1:] else [EPSILON])
                            else:
                                updated.append(aj_rule + rule[1:])
                    else:
                        updated.append(rule)

                prods[ai] = updated

            # Step 2: Separate alpha and beta
            alpha = []
            beta = []

            for rule in prods[ai]:
                if rule and rule[0] == ai:
                    alpha.append(rule[1:])
                else:
                    beta.append(rule)

            # Step 3: Eliminate immediate left recursion
            if alpha:
                ai_prime = ai + "'"
                while ai_prime in prods:
                    ai_prime += "'"

                new_ai = []
                for b in beta:
                    if b == [EPSILON]:
                        new_ai.append([ai_prime])
                    else:
                        new_ai.append(b + [ai_prime])

                prods[ai] = new_ai

                # Create productions for new non-terminal
                new_prime_rules = []
                for a in alpha:
                    new_prime_rules.append(a + [ai_prime])
                new_prime_rules.append([EPSILON])

                prods[ai_prime] = new_prime_rules

        return Grammar(self.start_symbol, prods)

    def left_factor(self):
        """Return a new Grammar with common prefixes factored out."""
        prods = {}
        for i, j in self.productions.items():
            prods[i] = []
            for rule in j:
                prods[i].append(list(rule))
        changed = True

        while changed:
            changed = False
            for nt in list(prods.keys()):
                rules = prods[nt]
                # Group productions by their first symbol
                groups = {}
                for rule in rules:
                    key = rule[0] if rule else EPSILON
                    groups.setdefault(key, []).append(rule)

                for prefix_sym, group in groups.items():
                    if prefix_sym != EPSILON and len(group) > 1:
                        # Find longest common prefix among this group
                        prefix_len = 1
                        while all(
                            len(r) > prefix_len and r[prefix_len] == group[0][prefix_len]
                            for r in group
                        ):
                            prefix_len += 1

                        common_prefix = group[0][:prefix_len]
                        new_nt = f"{nt}'"
                        while new_nt in prods:
                            new_nt += "'"

                        remaining = [r for r in rules if r not in group]
                        remaining.append(common_prefix + [new_nt])
                        prods[nt] = remaining

                        factored_tails = [
                            r[prefix_len:] if r[prefix_len:] else [EPSILON]
                            for r in group
                        ]
                        prods[new_nt] = factored_tails
                        changed = True
                        break

                if changed:
                    break

        return Grammar(self.start_symbol, prods)

    def compute_first(self):
        """Compute FIRST sets for all non-terminals."""
        first = {nt: set() for nt in self.non_terminals}
        nts = set(self.non_terminals)

        changed = True
        while changed:
            changed = False
            for i, j in self.productions.items():
                for rule in j:
                    if rule == [EPSILON]:
                        if EPSILON not in first[i]:
                            first[i].add(EPSILON)
                            changed = True
                        continue

                    all_nullable = True
                    for sym in rule:
                        if sym not in nts:
                            if sym not in first[i]:
                                first[i].add(sym)
                                changed = True
                            all_nullable = False
                            break
                        else:
                            before = len(first[i])
                            first[i].update(first[sym] - {EPSILON})
                            if len(first[i]) > before:
                                changed = True
                            if EPSILON not in first[sym]:
                                all_nullable = False
                                break

                    if all_nullable and EPSILON not in first[i]:
                        first[i].add(EPSILON)
                        changed = True

        return first

    def first_of_sequence(self, seq, first_sets=None):
        """Compute FIRST(alpha) for a sequence of grammar symbols."""
        if first_sets is None:
            first_sets = self.compute_first()

        if not seq or seq == [EPSILON]:
            return {EPSILON}

        nts = set(self.non_terminals)
        result = set()
        all_nullable = True

        for sym in seq:
            if sym == EPSILON:
                continue
            if sym not in nts:
                result.add(sym)
                all_nullable = False
                break
            result.update(first_sets[sym] - {EPSILON})
            if EPSILON not in first_sets[sym]:
                all_nullable = False
                break

        if all_nullable:
            result.add(EPSILON)

        return result

    def compute_follow(self, first_sets=None):
        """Compute FOLLOW sets for all non-terminals."""
        if first_sets is None:
            first_sets = self.compute_first()

        follow = {nt: set() for nt in self.non_terminals}
        follow[self.start_symbol].add(EOF_SYMBOL)
        nts = set(self.non_terminals)

        changed = True
        while changed:
            changed = False
            for i, j in self.productions.items():
                for rule in j:
                    for k in range(len(rule)):
                        sym = rule[k]
                        if sym not in nts:
                            continue
                        beta = rule[k + 1:]
                        first_beta = self.first_of_sequence(beta, first_sets)

                        before = len(follow[sym])
                        follow[sym].update(first_beta - {EPSILON})
                        if not beta or EPSILON in first_beta:
                            follow[sym].update(follow[i])
                        if len(follow[sym]) > before:
                            changed = True

        return follow

    def format_grammar(self):
        lines = []
        for i, j in self.productions.items():
            alts = [" ".join(rule) for rule in j]
            lines.append(f"  {i} -> {' | '.join(alts)}")
        return "\n".join(lines)

    def format_first_follow(self):
        first = self.compute_first()
        follow = self.compute_follow(first)
        lines = ["  Non-Terminal | FIRST                          | FOLLOW"]
        lines.append("  " + "-" * 68)
        for nt in self.non_terminals:
            f_str = ", ".join(sorted(first[nt]))
            fl_str = ", ".join(sorted(follow[nt]))
            lines.append(f"  {nt:<12} | {{{f_str}}}".ljust(48) + f"| {{{fl_str}}}")
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# MM Language Grammars & Ambiguity Resolution
# ---------------------------------------------------------------------------

def get_mm_left_recursive_expr_grammar():
    """Original left-recursive MM arithmetic expression grammar."""
    return Grammar("Expr", {
        "Expr": [["Expr", "+", "Term"], ["Expr", "-", "Term"], ["Term"]],
        "Term": [["Term", "*", "Factor"], ["Term", "/", "Factor"], ["Term", "%", "Factor"], ["Factor"]],
        "Factor": [["(", "Expr", ")"], ["id"], ["num"]],
    })


def get_mm_left_factoring_demo_grammar():
    """MM statement/IF grammar before left factoring."""
    return Grammar("Stmt", {
        "Stmt": [
            ["IF", "(", "Expr", ")", "Block", "ELSE", "Block"],
            ["IF", "(", "Expr", ")", "Block"],
            ["id", "=", "Expr", ";"],
        ],
        "Block": [["{", "Stmt", "}"]],
        "Expr": [["id"], ["num"]],
    })


def get_dangling_else_grammars():
    """Return ambiguous dangling-else grammar and its unambiguous resolution."""
    ambiguous = Grammar("Stmt", {
        "Stmt": [
            ["IF", "(", "Cond", ")", "Stmt"],
            ["IF", "(", "Cond", ")", "Stmt", "ELSE", "Stmt"],
            ["other"],
        ],
        "Cond": [["id"]],
    })

    resolved = Grammar("Stmt", {
        "Stmt": [["Matched"], ["Unmatched"]],
        "Matched": [
            ["IF", "(", "Cond", ")", "Matched", "ELSE", "Matched"],
            ["other"],
        ],
        "Unmatched": [
            ["IF", "(", "Cond", ")", "Stmt"],
            ["IF", "(", "Cond", ")", "Matched", "ELSE", "Unmatched"],
        ],
        "Cond": [["id"]],
    })
    return ambiguous, resolved


def get_short_grammar():
    """Classic short textbook grammar: S -> A a A b | B b B a, A -> ε, B -> ε."""
    return Grammar("S", {
        "S": [["A", "a", "A", "b"], ["B", "b", "B", "a"]],
        "A": [[EPSILON]],
        "B": [[EPSILON]],
    })


def get_mm_ll1_grammar():
    """Compact LL(1)-compatible MM grammar for statements and expressions."""
    return Grammar("Stmt", {
        "Stmt": [
            ["INTEGER", "id", "InitOpt", ";"],
            ["IF", "(", "Expr", ")", "{", "Stmt", "}", "ElseOpt"],
            ["OUTPUT", "(", "Expr", ")", ";"],
        ],
        "InitOpt": [["=", "Expr"], [EPSILON]],
        "ElseOpt": [["ELSE", "{", "Stmt", "}"], [EPSILON]],
        "Expr": [["Term", "Expr'"]],
        "Expr'": [["+", "Term", "Expr'"], [">", "Term", "Expr'"], [EPSILON]],
        "Term": [["Factor", "Term'"]],
        "Term'": [["*", "Factor", "Term'"], [EPSILON]],
        "Factor": [["(", "Expr", ")"], ["id"], ["num"]],
    })


def get_mm_lr_expr_grammar():
    """Unambiguous expression grammar for LR(0), SLR(1), CLR(1), LALR(1), Shift-Reduce."""
    return Grammar("E", {
        "E": [["E", "+", "T"], ["T"]],
        "T": [["T", "*", "F"], ["F"]],
        "F": [["(", "E", ")"], ["id"]],
    })


def tokens_to_grammar_symbols(tokens):
    """Convert Lexer Token objects into grammar terminal symbols ending with '$'."""
    symbols = []
    for tok in tokens:
        if tok.token_type == "EOF":
            continue
        if tok.token_type == "IDENTIFIER":
            symbols.append("id")
        elif tok.token_type in ("INTEGER_LITERAL", "FLOAT_LITERAL"):
            symbols.append("num")
        elif tok.token_type == "STRING_LITERAL":
            symbols.append("str")
        elif tok.token_type == "CHARACTER_LITERAL":
            symbols.append("char")
        elif tok.token_type == "BOOLEAN_LITERAL":
            symbols.append("bool")
        else:
            symbols.append(tok.value)
    symbols.append(EOF_SYMBOL)
    return symbols
