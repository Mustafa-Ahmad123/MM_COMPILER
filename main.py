from compiler.codegen import (
    DAGCodeGenerator,
    TargetCodeGenerator,
    TargetSimulator,
    format_target_code,
)
from compiler.icg import TACGenerator, format_quadruples, format_tac
from compiler.lexer import Lexer
from compiler.optimizer import CodeOptimizer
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
    get_mm_lr_expr_grammar,
    get_short_grammar,
)
from compiler.semantic import (
    ASTBuilder,
    DAGBuilder,
    SemanticAnalyzer,
    evaluate_l_attributed,
    evaluate_s_attributed,
    format_ast,
    format_sdd_sdt_rules,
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

MM_SEMANTIC_VALID = """
INTEGER x = 10;
FLOAT y = x;
STRING msg = "Hi " + "MM";

FUNCTION INTEGER add(INTEGER a, INTEGER b) {
    RETURN a + b;
}

FUNCTION FLOAT add(FLOAT a, FLOAT b) {
    RETURN a + b;
}

INTEGER sum1 = add(2, 3);
FLOAT sum2 = add(2.5, 3.5);
"""

MM_SEMANTIC_ERRORS = """
INTEGER a = 5;
INTEGER a = 10;
b = 20;
INTEGER c = "hello";
IF (a) {
    OUTPUT(a);
}
"""

MM_ICG_SAMPLE = """
INTEGER x = 10;
INTEGER y = (x + 5) * 2;
INTEGER arr[3] = {1, 2, 3};
arr[1] = x + arr[0];

FUNCTION INTEGER add(INTEGER a, INTEGER b) {
    RETURN a + b;
}

INTEGER res = add(x, y);

IF (x > 5) {
    IF (y > 20) {
        OUTPUT("Both");
    } ELSE {
        OUTPUT("Only x");
    }
} ELSE {
    OUTPUT("Low");
}

SWITCH (x) {
    CASE 10:
        OUTPUT("Ten");
    DEFAULT:
        OUTPUT("Other");
}

FOR (INTEGER i = 0; i < 3; i = i + 1) {
    OUTPUT(i);
}

WHILE (x > 0) {
    x = x - 1;
}

DO {
    x = x + 1;
} WHILE (x < 5);
"""

MM_OPT_SAMPLE = """
INTEGER a = 2 + 3;
INTEGER b = a;
INTEGER c = (b + 1) + (b + 1);
INTEGER unused = 99 * 0;
INTEGER k = 10;
INTEGER i = 0;
WHILE (i < 3) {
    INTEGER inv = k * 2;
    OUTPUT(inv + i);
    i = i + 1;
}
OUTPUT(c);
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
    syms = ["id" if t.token_type == "IDENTIFIER" else ("num" if t.token_type in ("INTEGER_LITERAL", "FLOAT_LITERAL") else t.value) for t in expr_tokens if t.token_type != "EOF"] + ["$"]
    ok, errs, _ = op_parser.parse(syms, trace=True)
    print(f"Operator Precedence Result: {'ACCEPTED' if ok else errs}")


def run_shift_reduce():
    run_section("8. BOTTOM-UP SHIFT-REDUCE PARSER")
    lr_grammar = get_mm_lr_expr_grammar()
    sr_parser = ShiftReduceParser(lr_grammar)
    sr_tokens = Lexer("x + y * z").get_tokens()
    syms = ["id" if t.token_type == "IDENTIFIER" else t.value for t in sr_tokens if t.token_type != "EOF"] + ["$"]
    ok, errs, _ = sr_parser.parse(syms, trace=True)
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


def run_ast_and_dag():
    run_section("10. ABSTRACT SYNTAX TREE (AST) & DAG")
    sample = "INTEGER res = (a + b) * (a + b);"
    tokens = Lexer(sample).get_tokens()
    ast = ASTBuilder(tokens).build()
    print("Source:", sample)
    print("\nAST:")
    print(format_ast(ast))

    dag = DAGBuilder()
    dag.build_expr(ast.statements[0].init_expr)
    print("\nDAG for (a + b) * (a + b):")
    print(dag.format_dag())


def run_sdd_and_sdt():
    run_section("11. SDD / SDT (S-ATTRIBUTED & L-ATTRIBUTED)")
    print(format_sdd_sdt_rules())

    expr_tokens = Lexer("2 + 3 * 4").get_tokens()
    expr_ast = ASTBuilder(expr_tokens).parse_expression()
    val, postfix, s_steps = evaluate_s_attributed(expr_ast)
    print("\nS-Attributed Evaluation for '2 + 3 * 4':")
    for step in s_steps:
        print(" ", step)
    print(f"  Result = {val} | Postfix SDT = {' '.join(postfix)}")

    assigned, l_steps = evaluate_l_attributed("INTEGER", ["x", "y", "z"])
    print("\nL-Attributed Evaluation for 'INTEGER x, y, z;':")
    for step in l_steps:
        print(" ", step)
    print("  Symbol Types:", assigned)


def run_semantic_analysis():
    run_section("12. SYMBOL TABLE, TYPE CHECKING, OVERLOADING & SEMANTIC ERRORS")
    print("--- Valid Program (Type Conversion & Overloading) ---")
    ast_ok = ASTBuilder(Lexer(MM_SEMANTIC_VALID).get_tokens()).build()
    sem_ok = SemanticAnalyzer()
    ok, errs, notes = sem_ok.analyze(ast_ok)
    print(sem_ok.symtab.format_table())
    if notes:
        print("\nType / Overload Notes:")
        for n in notes:
            print(" ", n)
    print(f"\nSemantic Check: {'PASSED' if ok else errs}")

    print("\n--- Invalid Program (Semantic Error Detection) ---")
    ast_bad = ASTBuilder(Lexer(MM_SEMANTIC_ERRORS).get_tokens()).build()
    sem_bad = SemanticAnalyzer()
    _, bad_errs, _ = sem_bad.analyze(ast_bad)
    for err in bad_errs:
        print(" ", err)


def run_icg():
    run_section("13. INTERMEDIATE CODE GENERATION - THREE-ADDRESS CODE (PHASE 5)")
    ast = ASTBuilder(Lexer(MM_ICG_SAMPLE).get_tokens()).build()
    tac_gen = TACGenerator()
    instructions = tac_gen.generate(ast)
    print("Generated Three-Address Code (TAC):")
    print(format_tac(instructions))
    print("\nQuadruples Table:")
    print(format_quadruples(instructions))


def run_optimization():
    run_section("14. CODE OPTIMIZATION (PHASE 6)")
    ast = ASTBuilder(Lexer(MM_OPT_SAMPLE).get_tokens()).build()
    instructions = TACGenerator().generate(ast)
    opt = CodeOptimizer()
    original, optimized, blocks, edges, report = opt.optimize(instructions)
    print(opt.format_report(original, optimized, blocks, edges, report))


def run_target_codegen():
    run_section("15. TARGET CODE GENERATION & SIMULATOR (PHASE 7)")
    # 1. DAG-based code generation demo
    dag_ast = ASTBuilder(Lexer("INTEGER z = (a + b) * (a + b);").get_tokens()).build()
    dag = DAGBuilder()
    dag.build_expr(dag_ast.statements[0].init_expr)
    dag_asm = DAGCodeGenerator().generate_from_dag(dag)
    print("--- DAG-Based Target Code Generation for '(a + b) * (a + b)' ---")
    print(format_target_code(dag_asm))

    # 2. Full Optimized TAC -> Target Assembly + Register Allocation + Simulation
    ast = ASTBuilder(Lexer(MM_OPT_SAMPLE).get_tokens()).build()
    tac = TACGenerator().generate(ast)
    _, opt_tac, _, _, _ = CodeOptimizer().optimize(tac)

    cg = TargetCodeGenerator()
    target_asm = cg.generate(opt_tac)
    print("\n--- Register Allocation (R0..R3) ---")
    print(cg.allocator.format_allocations())
    print("\n--- Target Assembly & Instruction Costs ---")
    print(format_target_code(target_asm))

    sim = TargetSimulator()
    outputs, regs, _ = sim.run(target_asm)
    print("\n--- Simulated Target Execution Output ---")
    print("  OUTPUT :", outputs)
    print("  FINAL REGS:", regs)


def run_all():
    run_lexer()
    run_recursive_descent()
    run_grammar_transformations()
    run_ll1()
    run_operator_precedence()
    run_shift_reduce()
    run_lr_parsers()
    run_ast_and_dag()
    run_sdd_and_sdt()
    run_semantic_analysis()
    run_icg()
    run_optimization()
    run_target_codegen()


def main():
    actions = {
        "1": run_lexer,
        "2": run_recursive_descent,
        "3": run_grammar_transformations,
        "4": run_ll1,
        "5": run_operator_precedence,
        "6": run_shift_reduce,
        "7": run_lr_parsers,
        "8": run_ast_and_dag,
        "9": run_sdd_and_sdt,
        "10": run_semantic_analysis,
        "11": run_icg,
        "12": run_optimization,
        "13": run_target_codegen,
        "14": run_all,
    }

    while True:
        print("\n" + "=" * 54)
        print("MM COMPILER - SELECT PHASE TO RUN")
        print("=" * 54)
        print("  1.  Lexical Analysis (Tokens)")
        print("  2.  Recursive Descent Parser (Full MM)")
        print("  3.  Grammar Transformations & Ambiguity Resolution")
        print("  4.  FIRST / FOLLOW & LL(1) Parser")
        print("  5.  Operator Precedence Parser")
        print("  6.  Bottom-Up Shift-Reduce Parser")
        print("  7.  LR(0), SLR(1), CLR(1), LALR(1) Parsers")
        print("  8.  AST & DAG Construction (Phase 4)")
        print("  9.  SDD / SDT: S-Attributed & L-Attributed (Phase 4)")
        print("  10. Symbol Table, Type Checking & Semantic Errors (Phase 4)")
        print("  11. Intermediate Code Generation: TAC (Phase 5)")
        print("  12. Code Optimization & CFG (Phase 6)")
        print("  13. Target Code Generation & Simulator (Phase 7)")
        print("  14. Run All Phases")
        print("  0.  Exit")

        choice = input("\nEnter your choice (0-14): ").strip()
        if choice == "0":
            print("Exiting.")
            break
        action = actions.get(choice)
        if action is None:
            print("Invalid choice. Please enter a number between 0 and 14.")
        else:
            action()
            try:
                input("\nPress Enter to return to menu...")
            except EOFError:
                break


if __name__ == "__main__":
    main()
