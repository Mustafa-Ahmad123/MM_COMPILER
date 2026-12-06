from compiler.lexer import Lexer
from compiler.parser import (
    CLR1Parser,
    LALR1Parser,
    LL1Parser,
    LR0Parser,
    OperatorPrecedenceParser,
    Parser,
    SLR1Parser,
    ShiftReduceParser,
    get_dangling_else_grammars,
    get_mm_left_factoring_demo_grammar,
    get_mm_left_recursive_expr_grammar,
    get_mm_ll1_grammar,
    get_mm_lr_expr_grammar,
    get_short_grammar,
    tokens_to_grammar_symbols,
)

MM_FULL_SAMPLE = """
INTEGER age = 20;
IF (age >= 18) {
    OUTPUT("Eligible");
} ELSE {
    OUTPUT("Minor");
}
WHILE (age > 18) {
    age = age - 1;
}
"""


def load_source():
    try:
        with open("input.mm", "r", encoding="utf-8") as f:
            data = f.read().strip()
            if data:
                return data
    except OSError:
        pass
    return MM_FULL_SAMPLE


def run_section(title):
    print("\n" + "=" * 72)
    print(title)
    print("=" * 72)


def run_lexer():
    run_section("1. LEXICAL ANALYSIS (TOKENS)")
    source = load_source()
    tokens = Lexer(source).get_tokens()
    for tok in tokens:
        print(" ", tok)


def run_recursive_descent():
    run_section("2. RECURSIVE DESCENT PARSER (Full MM Language)")
    source = load_source()
    tokens = Lexer(source).get_tokens()
    rd_parser = Parser(tokens)
    rd_parser.parse_program()


def run_grammar_transformations():
    run_section("3. LEFT RECURSION ELIMINATION")
    raw_expr = get_mm_left_recursive_expr_grammar()
    print("Original Left-Recursive Grammar:")
    print(raw_expr.format_grammar())
    no_lr = raw_expr.eliminate_left_recursion()
    print("\nAfter Left Recursion Elimination:")
    print(no_lr.format_grammar())

    run_section("4. LEFT FACTORING")
    unfactored = get_mm_left_factoring_demo_grammar()
    print("Original Grammar:")
    print(unfactored.format_grammar())
    factored = unfactored.left_factor()
    print("\nAfter Left Factoring:")
    print(factored.format_grammar())

    run_section("5. AMBIGUOUS GRAMMAR RESOLUTION (Dangling-Else)")
    ambiguous, resolved = get_dangling_else_grammars()
    print("Ambiguous Dangling-Else Grammar:")
    print(ambiguous.format_grammar())
    print("\nResolved Unambiguous Grammar (Matched / Unmatched):")
    print(resolved.format_grammar())


def run_ll1():
    run_section("6. FIRST / FOLLOW SETS & LL(1) PARSER")
    short_grammar = get_short_grammar()
    print("Grammar:")
    print(short_grammar.format_grammar())
    print()
    print(short_grammar.format_first_follow())
    ll1_parser = LL1Parser(short_grammar)
    print(f"\nLL(1) Conflicts: {len(ll1_parser.conflicts)}")
    ok, errs, _ = ll1_parser.parse(["a", "b", "$"], trace=True)
    print(f"LL(1) Result: {'ACCEPTED' if ok else errs}")


def run_operator_precedence():
    run_section("7. OPERATOR PRECEDENCE PARSER")
    op_parser = OperatorPrecedenceParser()
    expr_tokens = Lexer("a + b * (c - 2)").get_tokens()
    ok, errs, _ = op_parser.parse(tokens_to_grammar_symbols(expr_tokens), trace=True)
    print(f"Operator Precedence Result: {'ACCEPTED' if ok else errs}")


def run_shift_reduce():
    run_section("8. BOTTOM-UP SHIFT-REDUCE PARSER")
    lr_grammar = get_mm_lr_expr_grammar()
    sr_parser = ShiftReduceParser(lr_grammar)
    sr_tokens = Lexer("x + y * z").get_tokens()
    ok, errs, _ = sr_parser.parse(tokens_to_grammar_symbols(sr_tokens), trace=True)
    print(f"Shift-Reduce Result: {'ACCEPTED' if ok else errs}")


def run_lr_parsers():
    run_section("9. LR(0), SLR(1), CLR(1), LALR(1) PARSERS")
    short_grammar = get_short_grammar()
    print("Grammar:")
    print(short_grammar.format_grammar())
    print()
    test_syms = ["a", "b", "$"]
    for cls in (LR0Parser, SLR1Parser, CLR1Parser, LALR1Parser):
        p = cls(short_grammar)
        ok, errs, _ = p.parse(test_syms, trace=(cls is CLR1Parser))
        print(
            f"  {p.name:<8} | States: {len(p.states):<3} | "
            f"Conflicts: {len(p.conflicts):<2} | Parse: {'ACCEPTED' if ok else errs}"
        )


def run_all():
    run_lexer()
    run_recursive_descent()
    run_grammar_transformations()
    run_ll1()
    run_operator_precedence()
    run_shift_reduce()
    run_lr_parsers()


def main():
    actions = {
        "1": run_lexer,
        "2": run_recursive_descent,
        "3": run_grammar_transformations,
        "4": run_ll1,
        "5": run_operator_precedence,
        "6": run_shift_reduce,
        "7": run_lr_parsers,
        "8": run_all,
    }

    while True:
        print("\n" + "=" * 48)
        print("MM COMPILER - SELECT PHASE TO RUN")
        print("=" * 48)
        print("  1. Lexical Analysis (Tokens)")
        print("  2. Recursive Descent Parser (Full MM)")
        print("  3. Grammar Transformations & Ambiguity Resolution")
        print("  4. FIRST / FOLLOW & LL(1) Parser")
        print("  5. Operator Precedence Parser")
        print("  6. Bottom-Up Shift-Reduce Parser")
        print("  7. LR(0), SLR(1), CLR(1), LALR(1) Parsers")
        print("  8. Run All Phases")
        print("  0. Exit")

        choice = input("\nEnter your choice (0-8): ").strip()
        if choice == "0":
            print("Exiting.")
            break
        action = actions.get(choice)
        if action is None:
            print("Invalid choice. Please enter a number between 0 and 8.")
        else:
            action()
            try:
                input("\nPress Enter to return to menu...")
            except EOFError:
                break


if __name__ == "__main__":
    main()
