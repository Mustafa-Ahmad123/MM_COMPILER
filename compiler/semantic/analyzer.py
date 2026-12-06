"""Semantic Analyzer for MM: scope management, type checking, overloading, and error detection."""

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
from compiler.semantic.symbol_table import Symbol, SymbolTable
from compiler.semantic.type_system import (
    LITERAL_TO_TYPE,
    can_convert,
    resolve_binary_op,
    resolve_unary_op,
)


class SemanticAnalyzer:
    """Walks an MM AST to perform symbol table management and semantic checks."""

    def __init__(self):
        self.symtab = SymbolTable()
        self.errors = []
        self.notes = []
        self.current_return_type = None

    def analyze(self, program_node):
        self.visit(program_node)
        return len(self.errors) == 0, self.errors, self.notes

    def visit(self, node):
        if isinstance(node, ProgramNode):
            for s in node.statements:
                self.visit(s)
            return None

        if isinstance(node, BlockNode):
            self.symtab.enter_scope("block")
            for s in node.statements:
                self.visit(s)
            self.symtab.exit_scope()
            return None

        if isinstance(node, VarDeclNode):
            return self._visit_var_decl(node)

        if isinstance(node, ArrayDeclNode):
            return self._visit_array_decl(node)

        if isinstance(node, AssignNode):
            return self._visit_assign(node)

        if isinstance(node, FunctionNode):
            return self._visit_function(node)

        if isinstance(node, ReturnNode):
            return self._visit_return(node)

        if isinstance(node, IfNode):
            cond_type = self.eval_expr(node.condition)
            if cond_type is not None and cond_type != "BOOL":
                self.errors.append(
                    f"Semantic Error at Line {node.line}: IF condition must be BOOL, got '{cond_type}'"
                )
            self.symtab.enter_scope("if")
            for s in node.then_block.statements:
                self.visit(s)
            self.symtab.exit_scope()
            if node.else_block is not None:
                self.symtab.enter_scope("else")
                for s in node.else_block.statements:
                    self.visit(s)
                self.symtab.exit_scope()
            return None

        if isinstance(node, WhileNode):
            cond_type = self.eval_expr(node.condition)
            if cond_type is not None and cond_type != "BOOL":
                self.errors.append(
                    f"Semantic Error at Line {node.line}: WHILE condition must be BOOL, got '{cond_type}'"
                )
            self.symtab.enter_scope("while")
            for s in node.body.statements:
                self.visit(s)
            self.symtab.exit_scope()
            return None

        if isinstance(node, DoWhileNode):
            self.symtab.enter_scope("do-while")
            for s in node.body.statements:
                self.visit(s)
            self.symtab.exit_scope()
            cond_type = self.eval_expr(node.condition)
            if cond_type is not None and cond_type != "BOOL":
                self.errors.append(
                    f"Semantic Error at Line {node.line}: DO-WHILE condition must be BOOL, got '{cond_type}'"
                )
            return None

        if isinstance(node, ForNode):
            self.symtab.enter_scope("for")
            if node.init_stmt is not None:
                self.visit(node.init_stmt)
            if node.condition is not None:
                cond_type = self.eval_expr(node.condition)
                if cond_type is not None and cond_type != "BOOL":
                    self.errors.append(
                        f"Semantic Error at Line {node.line}: FOR condition must be BOOL, got '{cond_type}'"
                    )
            if node.update_stmt is not None:
                self.visit(node.update_stmt)
            for s in node.body.statements:
                self.visit(s)
            self.symtab.exit_scope()
            return None

        if isinstance(node, SwitchNode):
            sw_type = self.eval_expr(node.expr)
            for c in node.cases:
                case_type = self.eval_expr(c.literal)
                if sw_type and case_type and sw_type != case_type:
                    self.errors.append(
                        f"Semantic Error at Line {c.line}: CASE type '{case_type}' does not match SWITCH '{sw_type}'"
                    )
                for s in c.statements:
                    self.visit(s)
            for s in node.default_stmts:
                self.visit(s)
            return None

        if isinstance(node, OutputNode):
            for arg in node.args:
                self.eval_expr(arg)
            return None

        if isinstance(node, InputNode):
            self.eval_expr(node.target)
            return None

        if isinstance(node, CallNode):
            self.eval_expr(node)
            return None

        return None

    def _visit_var_decl(self, node):
        sym = Symbol(
            node.name,
            node.var_type,
            kind="variable",
            scope_name=self.symtab.current_scope.name,
            line=node.line,
        )
        ok, err = self.symtab.declare(sym)
        if not ok:
            self.errors.append(err)

        if node.init_expr is not None:
            init_type = self.eval_expr(node.init_expr)
            if init_type is not None:
                conv_ok, conv_msg = can_convert(init_type, node.var_type)
                if not conv_ok:
                    self.errors.append(
                        f"Semantic Error at Line {node.line}: cannot initialize "
                        f"{node.var_type} '{node.name}' with '{init_type}'"
                    )
                elif conv_msg is not None:
                    self.notes.append(f"Line {node.line}: {conv_msg} for '{node.name}'")

    def _visit_array_decl(self, node):
        size_type = self.eval_expr(node.size_expr)
        if size_type is not None and size_type != "INTEGER":
            self.errors.append(
                f"Semantic Error at Line {node.line}: array size must be INTEGER, got '{size_type}'"
            )
        sym = Symbol(
            node.name,
            f"{node.elem_type}[]",
            kind="array",
            scope_name=self.symtab.current_scope.name,
            line=node.line,
        )
        ok, err = self.symtab.declare(sym)
        if not ok:
            self.errors.append(err)
        for item in node.init_list:
            it_type = self.eval_expr(item)
            if it_type is not None:
                conv_ok, _ = can_convert(it_type, node.elem_type)
                if not conv_ok:
                    self.errors.append(
                        f"Semantic Error at Line {node.line}: array element '{it_type}' incompatible with '{node.elem_type}'"
                    )

    def _visit_assign(self, node):
        target_type = self.eval_expr(node.target)
        val_type = self.eval_expr(node.value_expr)
        if target_type is not None and val_type is not None:
            conv_ok, conv_msg = can_convert(val_type, target_type)
            if not conv_ok:
                self.errors.append(
                    f"Semantic Error at Line {node.line}: cannot assign '{val_type}' to '{target_type}'"
                )
            elif conv_msg is not None:
                self.notes.append(f"Line {node.line}: {conv_msg} in assignment")

    def _visit_function(self, node):
        param_types = [t for t, _ in node.params]
        fn_sym = Symbol(
            node.name,
            node.return_type,
            kind="function",
            scope_name=self.symtab.current_scope.name,
            line=node.line,
            params=param_types,
        )
        ok, err = self.symtab.declare(fn_sym)
        if not ok:
            self.errors.append(err)

        prev_ret = self.current_return_type
        self.current_return_type = node.return_type
        self.symtab.enter_scope(f"fn:{node.name}")

        for p_type, p_name in node.params:
            p_sym = Symbol(p_name, p_type, kind="parameter", scope_name=f"fn:{node.name}", line=node.line)
            p_ok, p_err = self.symtab.declare(p_sym)
            if not p_ok:
                self.errors.append(p_err)

        for s in node.body.statements:
            self.visit(s)

        self.symtab.exit_scope()
        self.current_return_type = prev_ret

    def _visit_return(self, node):
        if self.current_return_type is None:
            self.errors.append(f"Semantic Error at Line {node.line}: RETURN used outside a function")
            return
        if node.expr is None:
            if self.current_return_type != "VOID":
                self.errors.append(
                    f"Semantic Error at Line {node.line}: expected RETURN value of type '{self.current_return_type}'"
                )
            return
        ret_type = self.eval_expr(node.expr)
        if ret_type is not None:
            conv_ok, conv_msg = can_convert(ret_type, self.current_return_type)
            if not conv_ok:
                self.errors.append(
                    f"Semantic Error at Line {node.line}: RETURN type '{ret_type}' "
                    f"incompatible with '{self.current_return_type}'"
                )
            elif conv_msg is not None:
                self.notes.append(f"Line {node.line}: {conv_msg} in RETURN")

    def eval_expr(self, expr):
        if isinstance(expr, LiteralNode):
            return LITERAL_TO_TYPE.get(expr.literal_type)

        if isinstance(expr, VarNode):
            sym = self.symtab.lookup(expr.name)
            if sym is None:
                self.errors.append(f"Semantic Error at Line {expr.line}: undeclared variable '{expr.name}'")
                return None
            if isinstance(sym, list):
                self.errors.append(f"Semantic Error at Line {expr.line}: '{expr.name}' is a function, not a variable")
                return None
            return sym.data_type

        if isinstance(expr, ArrayAccessNode):
            sym = self.symtab.lookup(expr.name)
            if sym is None:
                self.errors.append(f"Semantic Error at Line {expr.line}: undeclared array '{expr.name}'")
                return None
            idx_type = self.eval_expr(expr.index_expr)
            if idx_type is not None and idx_type != "INTEGER":
                self.errors.append(
                    f"Semantic Error at Line {expr.line}: array index must be INTEGER, got '{idx_type}'"
                )
            return sym.data_type[:-2] if sym.data_type.endswith("[]") else sym.data_type

        if isinstance(expr, UnaryOpNode):
            op_type = self.eval_expr(expr.operand)
            res_type, err = resolve_unary_op(expr.op, op_type)
            if err is not None:
                self.errors.append(f"Semantic Error at Line {expr.line}: {err}")
            return res_type

        if isinstance(expr, BinaryOpNode):
            l_type = self.eval_expr(expr.left)
            r_type = self.eval_expr(expr.right)
            res_type, info = resolve_binary_op(expr.op, l_type, r_type)
            if res_type is None and info is not None:
                self.errors.append(f"Semantic Error at Line {expr.line}: {info}")
            elif info is not None:
                self.notes.append(f"Line {expr.line}: {info}")
            return res_type

        if isinstance(expr, CallNode):
            return self._eval_call(expr)

        return None

    def _eval_call(self, node):
        entry = self.symtab.lookup(node.name)
        if entry is None:
            self.errors.append(f"Semantic Error at Line {node.line}: undeclared function '{node.name}'")
            return None
        if not isinstance(entry, list):
            self.errors.append(f"Semantic Error at Line {node.line}: '{node.name}' is not a function")
            return None

        arg_types = [self.eval_expr(a) for a in node.args]

        # Match exact or convertible overloaded signature
        for fn in entry:
            if len(fn.params) != len(arg_types):
                continue
            matched = True
            for k in range(len(arg_types)):
                if arg_types[k] is None:
                    continue
                ok, _ = can_convert(arg_types[k], fn.params[k])
                if not ok:
                    matched = False
                    break
            if matched:
                if len(entry) > 1:
                    self.notes.append(
                        f"Line {node.line}: resolved overloaded call '{node.name}({', '.join(fn.params)})'"
                    )
                return fn.data_type

        self.errors.append(
            f"Semantic Error at Line {node.line}: no matching overload for "
            f"'{node.name}({', '.join(str(t) for t in arg_types)})'"
        )
        return None
