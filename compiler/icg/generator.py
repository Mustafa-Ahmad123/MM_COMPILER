"""Three-Address Code (TAC) generator walking the MM AST."""

from compiler.icg.tac import TACInstruction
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


class TACGenerator:
    """Translates an MM AST into Three-Address Code (TAC)."""

    def __init__(self):
        self.instructions = []
        self.temp_count = 0
        self.label_count = 0

    def new_temp(self):
        self.temp_count += 1
        return f"t{self.temp_count}"

    def new_label(self, prefix="L"):
        self.label_count += 1
        return f"{prefix}{self.label_count}"

    def emit(self, op, arg1=None, arg2=None, result=None):
        self.instructions.append(TACInstruction(op, arg1, arg2, result))

    def generate(self, program_node):
        self.visit(program_node)
        return self.instructions

    def visit(self, node):
        if isinstance(node, ProgramNode):
            for s in node.statements:
                self.visit(s)
            return None

        if isinstance(node, BlockNode):
            for s in node.statements:
                self.visit(s)
            return None

        if isinstance(node, VarDeclNode):
            self.emit("DECL", node.var_type, None, node.name)
            if node.init_expr is not None:
                val = self.gen_expr(node.init_expr)
                self.emit("=", val, None, node.name)
            return None

        if isinstance(node, ArrayDeclNode):
            size_val = self.gen_expr(node.size_expr)
            self.emit("ARRAY_DECL", node.elem_type, size_val, node.name)
            for idx in range(len(node.init_list)):
                elem_val = self.gen_expr(node.init_list[idx])
                self.emit("[]=", str(idx), elem_val, node.name)
            return None

        if isinstance(node, AssignNode):
            val = self.gen_expr(node.value_expr)
            if isinstance(node.target, VarNode):
                self.emit("=", val, None, node.target.name)
            elif isinstance(node.target, ArrayAccessNode):
                idx_val = self.gen_expr(node.target.index_expr)
                self.emit("[]=", idx_val, val, node.target.name)
            return None

        if isinstance(node, IfNode):
            cond_val = self.gen_expr(node.condition)
            if node.else_block is None:
                end_lbl = self.new_label("L_END")
                self.emit("IF_FALSE", cond_val, None, end_lbl)
                self.visit(node.then_block)
                self.emit("LABEL", None, None, end_lbl)
            else:
                else_lbl = self.new_label("L_ELSE")
                end_lbl = self.new_label("L_END")
                self.emit("IF_FALSE", cond_val, None, else_lbl)
                self.visit(node.then_block)
                self.emit("GOTO", None, None, end_lbl)
                self.emit("LABEL", None, None, else_lbl)
                self.visit(node.else_block)
                self.emit("LABEL", None, None, end_lbl)
            return None

        if isinstance(node, WhileNode):
            start_lbl = self.new_label("L_WHILE")
            end_lbl = self.new_label("L_END")
            self.emit("LABEL", None, None, start_lbl)
            cond_val = self.gen_expr(node.condition)
            self.emit("IF_FALSE", cond_val, None, end_lbl)
            self.visit(node.body)
            self.emit("GOTO", None, None, start_lbl)
            self.emit("LABEL", None, None, end_lbl)
            return None

        if isinstance(node, DoWhileNode):
            start_lbl = self.new_label("L_DO")
            self.emit("LABEL", None, None, start_lbl)
            self.visit(node.body)
            cond_val = self.gen_expr(node.condition)
            self.emit("IF_TRUE", cond_val, None, start_lbl)
            return None

        if isinstance(node, ForNode):
            if node.init_stmt is not None:
                self.visit(node.init_stmt)
            start_lbl = self.new_label("L_FOR")
            end_lbl = self.new_label("L_END")
            self.emit("LABEL", None, None, start_lbl)
            if node.condition is not None:
                cond_val = self.gen_expr(node.condition)
                self.emit("IF_FALSE", cond_val, None, end_lbl)
            self.visit(node.body)
            if node.update_stmt is not None:
                self.visit(node.update_stmt)
            self.emit("GOTO", None, None, start_lbl)
            self.emit("LABEL", None, None, end_lbl)
            return None

        if isinstance(node, SwitchNode):
            sw_val = self.gen_expr(node.expr)
            end_lbl = self.new_label("L_SW_END")
            for c in node.cases:
                next_lbl = self.new_label("L_CASE_NEXT")
                case_val = self.gen_expr(c.literal)
                cmp_temp = self.new_temp()
                self.emit("==", sw_val, case_val, cmp_temp)
                self.emit("IF_FALSE", cmp_temp, None, next_lbl)
                for s in c.statements:
                    self.visit(s)
                self.emit("GOTO", None, None, end_lbl)
                self.emit("LABEL", None, None, next_lbl)
            for s in node.default_stmts:
                self.visit(s)
            self.emit("LABEL", None, None, end_lbl)
            return None

        if isinstance(node, FunctionNode):
            self.emit("FUNC_BEGIN", node.return_type, None, node.name)
            for p_type, p_name in node.params:
                self.emit("PARAM_DECL", p_type, None, p_name)
            self.visit(node.body)
            self.emit("FUNC_END", None, None, node.name)
            return None

        if isinstance(node, ReturnNode):
            if node.expr is None:
                self.emit("RETURN", None, None, None)
            else:
                val = self.gen_expr(node.expr)
                self.emit("RETURN", val, None, None)
            return None

        if isinstance(node, OutputNode):
            for a in node.args:
                val = self.gen_expr(a)
                self.emit("OUTPUT", val, None, None)
            return None

        if isinstance(node, InputNode):
            if isinstance(node.target, VarNode):
                self.emit("INPUT", None, None, node.target.name)
            elif isinstance(node.target, ArrayAccessNode):
                t = self.new_temp()
                self.emit("INPUT", None, None, t)
                idx_val = self.gen_expr(node.target.index_expr)
                self.emit("[]=", idx_val, t, node.target.name)
            return None

        if isinstance(node, CallNode):
            self.gen_expr(node)
            return None

        return None

    def gen_expr(self, expr):
        if isinstance(expr, LiteralNode):
            if expr.literal_type == "STRING_LITERAL":
                return f'"{expr.value}"'
            if expr.literal_type == "CHARACTER_LITERAL":
                return f"'{expr.value}'"
            return str(expr.value)

        if isinstance(expr, VarNode):
            return expr.name

        if isinstance(expr, ArrayAccessNode):
            idx_val = self.gen_expr(expr.index_expr)
            t = self.new_temp()
            self.emit("=[]", expr.name, idx_val, t)
            return t

        if isinstance(expr, UnaryOpNode):
            sub = self.gen_expr(expr.operand)
            t = self.new_temp()
            op = expr.op if expr.op == "NOT" else f"u{expr.op}"
            self.emit(op, sub, None, t)
            return t

        if isinstance(expr, BinaryOpNode):
            l_val = self.gen_expr(expr.left)
            r_val = self.gen_expr(expr.right)
            t = self.new_temp()
            self.emit(expr.op, l_val, r_val, t)
            return t

        if isinstance(expr, CallNode):
            arg_vals = [self.gen_expr(a) for a in expr.args]
            for v in arg_vals:
                self.emit("PARAM", v, None, None)
            t = self.new_temp()
            self.emit("CALL", expr.name, len(arg_vals), t)
            return t

        return "0"
