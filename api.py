"""Lightweight HTTP JSON API wrapping all 7 phases of the MM Compiler."""

import json
import os
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

from compiler.codegen import (
    DAGCodeGenerator,
    TargetCodeGenerator,
    TargetSimulator,
    total_code_cost,
)
from compiler.icg import TACGenerator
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
)
from compiler.semantic.ast_builder import (
    ArrayAccessNode,
    ArrayDeclNode,
    AssignNode,
    BinaryOpNode,
    BlockNode,
    CallNode,
    DoWhileNode,
    ForNode,
    FunctionNode,
    IfNode,
    InputNode,
    LiteralNode,
    OutputNode,
    ProgramNode,
    ReturnNode,
    SwitchNode,
    UnaryOpNode,
    VarDeclNode,
    VarNode,
    WhileNode,
)


def ast_to_dict(node):
    if isinstance(node, ProgramNode):
        return {"label": "Program", "children": [ast_to_dict(s) for s in node.statements]}
    if isinstance(node, BlockNode):
        return {"label": "BlockStatement", "children": [ast_to_dict(s) for s in node.statements]}
    if isinstance(node, VarDeclNode):
        ch = [ast_to_dict(node.init_expr)] if node.init_expr is not None else []
        return {"label": f"VarDecl ({node.var_type} {node.name})", "children": ch}
    if isinstance(node, ArrayDeclNode):
        return {"label": f"ArrayDecl ({node.elem_type} {node.name}[])", "children": [ast_to_dict(node.size_expr)]}
    if isinstance(node, AssignNode):
        return {"label": "Assignment", "children": [ast_to_dict(node.target), ast_to_dict(node.value_expr)]}
    if isinstance(node, IfNode):
        ch = [ast_to_dict(node.condition), ast_to_dict(node.then_block)]
        if node.else_block is not None:
            ch.append(ast_to_dict(node.else_block))
        return {"label": "IfStatement", "children": ch}
    if isinstance(node, WhileNode):
        return {"label": "WhileStatement", "children": [ast_to_dict(node.condition), ast_to_dict(node.body)]}
    if isinstance(node, DoWhileNode):
        return {"label": "DoWhileStatement", "children": [ast_to_dict(node.body), ast_to_dict(node.condition)]}
    if isinstance(node, ForNode):
        return {"label": "ForStatement", "children": [ast_to_dict(node.body)]}
    if isinstance(node, SwitchNode):
        return {"label": f"SwitchStatement ({len(node.cases)} cases)", "children": []}
    if isinstance(node, FunctionNode):
        p_str = ", ".join(f"{t} {n}" for t, n in node.params)
        return {
            "label": f"FunctionDeclaration ({node.return_type} {node.name}({p_str}))",
            "children": [ast_to_dict(node.body)],
        }
    if isinstance(node, ReturnNode):
        ch = [ast_to_dict(node.expr)] if node.expr is not None else []
        return {"label": "ReturnStatement", "children": ch}
    if isinstance(node, OutputNode):
        return {"label": "OutputStatement", "children": [ast_to_dict(a) for a in node.args]}
    if isinstance(node, InputNode):
        return {"label": "InputStatement", "children": [ast_to_dict(node.target)]}
    if isinstance(node, CallNode):
        return {"label": f"Call ({node.name})", "children": [ast_to_dict(a) for a in node.args]}
    if isinstance(node, BinaryOpNode):
        return {"label": f"BinaryExpr ({node.op})", "children": [ast_to_dict(node.left), ast_to_dict(node.right)]}
    if isinstance(node, UnaryOpNode):
        return {"label": f"UnaryExpr ({node.op})", "children": [ast_to_dict(node.operand)]}
    if isinstance(node, LiteralNode):
        return {"label": f"Literal ({node.value})", "children": []}
    if isinstance(node, VarNode):
        return {"label": f"Var ({node.name})", "children": []}
    if isinstance(node, ArrayAccessNode):
        return {"label": f"ArrayAccess ({node.name})", "children": [ast_to_dict(node.index_expr)]}
    return {"label": type(node).__name__, "children": []}


def _find_first_expr(node):
    if isinstance(node, VarDeclNode) and node.init_expr is not None:
        return node.init_expr
    if isinstance(node, AssignNode):
        return node.value_expr
    if isinstance(node, ProgramNode):
        for s in node.statements:
            res = _find_first_expr(s)
            if res is not None:
                return res
    if isinstance(node, FunctionNode):
        for s in node.body.statements:
            res = _find_first_expr(s)
            if res is not None:
                return res
    if isinstance(node, BlockNode):
        for s in node.statements:
            res = _find_first_expr(s)
            if res is not None:
                return res
    return None


def compile_source(source_code, ll_lr_input="a b", expr_input="a + b * c", sdd_expr="2 + 3 * 4", sdd_decl="INTEGER x, y, z"):
    diagnostics = []

    # 1. Lexical Analysis
    t0 = time.perf_counter()
    lexer = Lexer(source_code)
    tokens = lexer.get_tokens()
    lex_ms = round((time.perf_counter() - t0) * 1000, 2)

    token_list = []
    invalid_count = 0
    for i in range(len(tokens)):
        tok = tokens[i]
        if tok.token_type == "EOF":
            continue
        if tok.token_type == "INVALID":
            invalid_count += 1
            diagnostics.append({"phase": "LEX", "line": tok.line, "message": f"Invalid lexeme '{tok.value}'"})
        token_list.append({
            "index": i + 1,
            "type": tok.token_type,
            "value": tok.value,
            "line": tok.line,
        })

    # 2. Syntax Analysis
    t1 = time.perf_counter()
    rd_parser = Parser(tokens)
    rd_ok = rd_parser.parse_program()
    syn_ms = round((time.perf_counter() - t1) * 1000, 2)

    for err in rd_parser.errors:
        line_num = 1
        if "Line " in err:
            try:
                line_num = int(err.split("Line ")[1].split(":")[0])
            except ValueError:
                line_num = 1
        diagnostics.append({"phase": "SYN", "line": line_num, "message": err})

    raw_expr = get_mm_left_recursive_expr_grammar()
    no_lr = raw_expr.eliminate_left_recursion()
    unfactored = get_mm_left_factoring_demo_grammar()
    factored = unfactored.left_factor()
    ambiguous_de, resolved_de = get_dangling_else_grammars()

    short_g = get_short_grammar()
    first_sets = short_g.compute_first()
    follow_sets = short_g.compute_follow(first_sets)
    ll1_p = LL1Parser(short_g)
    ll_lr_syms = [s for s in ll_lr_input.strip().split() if s] + ["$"]
    ll1_ok, ll1_errs, ll1_steps = ll1_p.parse(ll_lr_syms)

    op_p = OperatorPrecedenceParser()
    expr_toks = Lexer(expr_input).get_tokens()
    expr_syms = [
        "id" if t.token_type == "IDENTIFIER" else ("num" if t.token_type in ("INTEGER_LITERAL", "FLOAT_LITERAL") else t.value)
        for t in expr_toks if t.token_type != "EOF"
    ] + ["$"]
    op_ok, op_errs, op_steps = op_p.parse(expr_syms)
    op_ops = ["+", "*", "(", ")", "id"]
    op_matrix = [[op_p.table.get((r, c)) or "·" for c in op_ops] for r in op_ops]

    lr_g = get_mm_lr_expr_grammar()
    sr_p = ShiftReduceParser(lr_g)
    sr_ok, sr_errs, sr_steps = sr_p.parse(expr_syms)

    lr_summary = []
    for cls in (LR0Parser, SLR1Parser, CLR1Parser, LALR1Parser):
        p = cls(short_g)
        ok, _, _ = p.parse(ll_lr_syms)
        lr_summary.append({
            "name": p.name,
            "states": len(p.states),
            "conflicts": len(p.conflicts),
            "accepted": ok,
        })

    syntax_data = {
        "accepted": rd_ok,
        "timeMs": syn_ms,
        "errors": rd_parser.errors,
        "transforms": [
            {"title": "Left Recursion Elimination", "before": raw_expr.format_grammar(), "after": no_lr.format_grammar(), "status": "TRANSFORMED"},
            {"title": "Left Factoring", "before": unfactored.format_grammar(), "after": factored.format_grammar(), "status": "TRANSFORMED"},
            {"title": "Dangling-Else Resolution", "before": ambiguous_de.format_grammar(), "after": resolved_de.format_grammar(), "status": "RESOLVED"},
        ],
        "firstFollow": [
            {"nt": nt, "first": ", ".join(sorted(first_sets[nt])), "follow": ", ".join(sorted(follow_sets[nt]))}
            for nt in short_g.non_terminals
        ],
        "ll1": {"accepted": ll1_ok, "errors": ll1_errs, "conflicts": len(ll1_p.conflicts), "steps": ll1_steps, "input": ll_lr_input},
        "opPrec": {"accepted": op_ok, "errors": op_errs, "ops": op_ops, "matrix": op_matrix, "steps": op_steps, "input": expr_input},
        "shiftReduce": {"accepted": sr_ok, "errors": sr_errs, "steps": sr_steps, "input": expr_input},
        "lrFamily": lr_summary,
    }

    semantic_data = {"ok": False, "timeMs": 0, "ast": None, "dag": [], "dagReused": 0, "symbols": [], "notes": [], "errors": [], "sddS": [], "sddL": []}
    icg_data = {"timeMs": 0, "tac": [], "quadruples": []}
    opt_data = {"timeMs": 0, "blocks": [], "passes": [], "originalTac": [], "optimizedTac": [], "reductionPct": 0}
    target_data = {"timeMs": 0, "asm": [], "totalCost": 0, "allocations": [], "outputs": [], "regs": {}, "dagAsm": []}

    if rd_ok:
        t2 = time.perf_counter()
        ast = ASTBuilder(tokens).build()
        sem = SemanticAnalyzer()
        sem_ok, sem_errs, sem_notes = sem.analyze(ast)
        sem_ms = round((time.perf_counter() - t2) * 1000, 2)

        for err in sem_errs:
            line_num = 1
            if "Line " in err:
                try:
                    line_num = int(err.split("Line ")[1].split(":")[0])
                except ValueError:
                    line_num = 1
            diagnostics.append({"phase": "SEM", "line": line_num, "message": err})

        dag = DAGBuilder()
        sample_expr = _find_first_expr(ast)
        if sample_expr is not None:
            dag.build_expr(sample_expr)

        try:
            s_expr = ASTBuilder(Lexer(sdd_expr).get_tokens()).parse_expression()
            s_val, s_post, s_steps = evaluate_s_attributed(s_expr)
        except Exception:
            s_val, s_post, s_steps = 0, [], ["Invalid arithmetic literal expression"]

        decl_parts = sdd_decl.replace(",", " ").split()
        decl_type = decl_parts[0] if decl_parts else "INTEGER"
        decl_vars = decl_parts[1:] if len(decl_parts) > 1 else ["x"]
        _, l_steps = evaluate_l_attributed(decl_type, decl_vars)

        semantic_data = {
            "ok": sem_ok,
            "timeMs": sem_ms,
            "ast": ast_to_dict(ast),
            "dag": [{"id": f"n{n.num}", "op": n.label, "left": f"n{n.left}" if n.left else "—", "right": f"n{n.right}" if n.right else "—"} for n in dag.nodes],
            "dagReused": dag.reused_count,
            "symbols": [
                {
                    "name": s.name,
                    "kind": s.kind.upper(),
                    "type": f"({','.join(s.params)})->{s.data_type}" if s.kind == "function" else s.data_type,
                    "scope": s.scope_name,
                    "line": s.line,
                }
                for s in sem.symtab.history
            ],
            "notes": sem_notes,
            "errors": sem_errs,
            "sddS": s_steps,
            "sddPostfix": " ".join(s_post),
            "sddVal": s_val,
            "sddL": l_steps,
        }

        if sem_ok:
            t3 = time.perf_counter()
            tac_ins = TACGenerator().generate(ast)
            icg_ms = round((time.perf_counter() - t3) * 1000, 2)
            icg_data = {
                "timeMs": icg_ms,
                "tac": [ins.to_tac().strip() for ins in tac_ins],
                "quadruples": [
                    {
                        "index": i + 1,
                        "op": tac_ins[i].op,
                        "arg1": str(tac_ins[i].arg1) if tac_ins[i].arg1 is not None else "—",
                        "arg2": str(tac_ins[i].arg2) if tac_ins[i].arg2 is not None else "—",
                        "result": str(tac_ins[i].result) if tac_ins[i].result is not None else "—",
                    }
                    for i in range(len(tac_ins))
                ],
            }

            t4 = time.perf_counter()
            opt = CodeOptimizer()
            orig_tac, opt_tac, blocks, edges, report = opt.optimize(tac_ins)
            opt_ms = round((time.perf_counter() - t4) * 1000, 2)
            red_pct = round((1 - len(opt_tac) / max(1, len(orig_tac))) * 100)
            opt_data = {
                "timeMs": opt_ms,
                "blocks": [
                    {
                        "name": b.name,
                        "succs": edges.get(b.name, []),
                        "lines": [ins.to_tac().strip() for ins in b.instructions],
                    }
                    for b in blocks
                ],
                "passes": [{"name": name, "count": cnt} for name, cnt in report],
                "originalTac": [ins.to_tac().strip() for ins in orig_tac],
                "optimizedTac": [ins.to_tac().strip() for ins in opt_tac],
                "reductionPct": max(0, red_pct),
            }

            t5 = time.perf_counter()
            cg = TargetCodeGenerator()
            target_asm = cg.generate(opt_tac)
            dag_asm = DAGCodeGenerator().generate_from_dag(dag) if dag.nodes else []
            sim = TargetSimulator()
            outputs, regs, memory = sim.run(target_asm)
            tg_ms = round((time.perf_counter() - t5) * 1000, 2)

            seen_alloc = set()
            alloc_rows = []
            for v, r in cg.allocator.assignments:
                if (v, r) not in seen_alloc:
                    seen_alloc.add((v, r))
                    alloc_rows.append({"var": v, "reg": r})

            target_data = {
                "timeMs": tg_ms,
                "asm": [f"{ins.to_asm():<32} ; cost = {ins.cost}" if ins.op != "LABEL" else ins.to_asm() for ins in target_asm],
                "totalCost": total_code_cost(target_asm),
                "allocations": alloc_rows,
                "outputs": outputs,
                "regs": regs,
                "memory": memory,
                "dagAsm": [f"{ins.to_asm():<28} ; cost = {ins.cost}" for ins in dag_asm],
            }

    return {
        "ok": len(diagnostics) == 0,
        "diagnostics": diagnostics,
        "lexer": {
            "timeMs": lex_ms,
            "charCount": len(source_code),
            "lineCount": len(source_code.splitlines()),
            "invalidCount": invalid_count,
            "tokens": token_list,
        },
        "syntax": syntax_data,
        "semantic": semantic_data,
        "icg": icg_data,
        "optimizer": opt_data,
        "codegen": target_data,
    }


class CompilerHandler(BaseHTTPRequestHandler):
    def _send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self._send_json(200, {"ok": True})

    def _send_file(self, path, content_type, strip_tailwind=False):
        try:
            with open(path, "r", encoding="utf-8") as f:
                text = f.read()
            if strip_tailwind:
                text = text.replace('@import "tailwindcss";', "")
            body = text.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except OSError:
            self._send_json(404, {"error": "File not found"})

    def do_GET(self):
        base_dir = os.path.dirname(os.path.abspath(__file__))
        if self.path == "/api/health":
            self._send_json(200, {"status": "ok"})
        elif self.path in ("/", "/index.html"):
            self._send_file(os.path.join(base_dir, "frontend", "standalone.html"), "text/html; charset=utf-8")
        elif self.path == "/src/index.css":
            self._send_file(os.path.join(base_dir, "frontend", "src", "index.css"), "text/css; charset=utf-8", strip_tailwind=True)
        elif self.path == "/src/App.tsx":
            self._send_file(os.path.join(base_dir, "frontend", "src", "App.tsx"), "text/plain; charset=utf-8")
        else:
            self._send_json(404, {"error": "Not found"})

    def do_POST(self):
        if self.path != "/api/compile":
            self._send_json(404, {"error": "Not found"})
            return
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length).decode("utf-8")
        try:
            data = json.loads(raw) if raw else {}
            source = data.get("code", "")
            ll_lr_input = data.get("llLrInput", "a b")
            expr_input = data.get("exprInput", "a + b * c")
            sdd_expr = data.get("sddExpr", "2 + 3 * 4")
            sdd_decl = data.get("sddDecl", "INTEGER x, y, z")
            result = compile_source(source, ll_lr_input, expr_input, sdd_expr, sdd_decl)
            self._send_json(200, result)
        except Exception as exc:
            self._send_json(500, {"ok": False, "error": str(exc)})


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8000), CompilerHandler)
    print("MM Compiler API running at http://127.0.0.1:8000")
    server.serve_forever()
