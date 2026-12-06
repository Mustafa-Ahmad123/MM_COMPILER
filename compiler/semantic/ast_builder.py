"""AST node definitions and AST builder for the MM language."""


class ASTNode:
    def __init__(self, line=0):
        self.line = line


class ProgramNode(ASTNode):
    def __init__(self, statements):
        super().__init__(1)
        self.statements = statements


class VarDeclNode(ASTNode):
    def __init__(self, var_type, name, init_expr=None, line=0):
        super().__init__(line)
        self.var_type = var_type
        self.name = name
        self.init_expr = init_expr


class ArrayDeclNode(ASTNode):
    def __init__(self, elem_type, name, size_expr, init_list=None, line=0):
        super().__init__(line)
        self.elem_type = elem_type
        self.name = name
        self.size_expr = size_expr
        self.init_list = init_list or []


class AssignNode(ASTNode):
    def __init__(self, target, value_expr, line=0):
        super().__init__(line)
        self.target = target
        self.value_expr = value_expr


class IfNode(ASTNode):
    def __init__(self, condition, then_block, else_block=None, line=0):
        super().__init__(line)
        self.condition = condition
        self.then_block = then_block
        self.else_block = else_block


class WhileNode(ASTNode):
    def __init__(self, condition, body, line=0):
        super().__init__(line)
        self.condition = condition
        self.body = body


class DoWhileNode(ASTNode):
    def __init__(self, body, condition, line=0):
        super().__init__(line)
        self.body = body
        self.condition = condition


class ForNode(ASTNode):
    def __init__(self, init_stmt, condition, update_stmt, body, line=0):
        super().__init__(line)
        self.init_stmt = init_stmt
        self.condition = condition
        self.update_stmt = update_stmt
        self.body = body


class SwitchNode(ASTNode):
    def __init__(self, expr, cases, default_stmts=None, line=0):
        super().__init__(line)
        self.expr = expr
        self.cases = cases
        self.default_stmts = default_stmts or []


class CaseNode(ASTNode):
    def __init__(self, literal, statements, line=0):
        super().__init__(line)
        self.literal = literal
        self.statements = statements


class FunctionNode(ASTNode):
    def __init__(self, return_type, name, params, body, line=0):
        super().__init__(line)
        self.return_type = return_type
        self.name = name
        self.params = params
        self.body = body


class ReturnNode(ASTNode):
    def __init__(self, expr=None, line=0):
        super().__init__(line)
        self.expr = expr


class InputNode(ASTNode):
    def __init__(self, target, line=0):
        super().__init__(line)
        self.target = target


class OutputNode(ASTNode):
    def __init__(self, args, line=0):
        super().__init__(line)
        self.args = args


class CallNode(ASTNode):
    def __init__(self, name, args, line=0):
        super().__init__(line)
        self.name = name
        self.args = args


class BlockNode(ASTNode):
    def __init__(self, statements, line=0):
        super().__init__(line)
        self.statements = statements


class BinaryOpNode(ASTNode):
    def __init__(self, op, left, right, line=0):
        super().__init__(line)
        self.op = op
        self.left = left
        self.right = right


class UnaryOpNode(ASTNode):
    def __init__(self, op, operand, line=0):
        super().__init__(line)
        self.op = op
        self.operand = operand


class LiteralNode(ASTNode):
    def __init__(self, literal_type, value, line=0):
        super().__init__(line)
        self.literal_type = literal_type
        self.value = value


class VarNode(ASTNode):
    def __init__(self, name, line=0):
        super().__init__(line)
        self.name = name


class ArrayAccessNode(ASTNode):
    def __init__(self, name, index_expr, line=0):
        super().__init__(line)
        self.name = name
        self.index_expr = index_expr


DATA_TYPES = ("INTEGER", "FLOAT", "CHARACTER", "STRING", "BOOL")
LITERAL_TYPES = (
    "INTEGER_LITERAL",
    "FLOAT_LITERAL",
    "STRING_LITERAL",
    "CHARACTER_LITERAL",
    "BOOLEAN_LITERAL",
)


class ASTBuilder:
    """Builds an Abstract Syntax Tree from a Lexer token stream."""

    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def current(self):
        return self.tokens[self.pos]

    def advance(self):
        tok = self.current()
        if tok.token_type != "EOF":
            self.pos += 1
        return tok

    def check(self, value):
        tok = self.current()
        if tok.token_type in ("STRING_LITERAL", "CHARACTER_LITERAL"):
            return False
        return tok.value == value

    def expect(self, token_type, value=None):
        tok = self.current()
        if tok.token_type == token_type and (value is None or tok.value == value):
            return self.advance()
        expected = value if value is not None else token_type
        raise SyntaxError(f"AST Error at Line {tok.line}: expected '{expected}', found '{tok.value}'")

    def at_end(self):
        return self.current().token_type == "EOF"

    def build(self):
        stmts = []
        while not self.at_end():
            stmts.append(self.parse_statement())
        return ProgramNode(stmts)

    def parse_statement(self):
        tok = self.current()
        if tok.token_type == "KEYWORD":
            if tok.value in DATA_TYPES:
                return self.parse_declaration()
            if tok.value == "FUNCTION":
                return self.parse_function()
            if tok.value == "IF":
                return self.parse_if()
            if tok.value == "WHILE":
                return self.parse_while()
            if tok.value == "DO":
                return self.parse_do_while()
            if tok.value == "FOR":
                return self.parse_for()
            if tok.value == "SWITCH":
                return self.parse_switch()
            if tok.value == "OUTPUT":
                return self.parse_output()
            if tok.value == "INPUT":
                return self.parse_input()
            if tok.value == "RETURN":
                return self.parse_return()
        if tok.token_type == "IDENTIFIER":
            return self.parse_assign_or_call()
        if self.check("{"):
            return self.parse_block()
        raise SyntaxError(f"AST Error at Line {tok.line}: unexpected token '{tok.value}'")

    def parse_declaration(self, expect_semi=True):
        type_tok = self.expect("KEYWORD")
        name_tok = self.expect("IDENTIFIER")

        if self.check("["):
            self.advance()
            size_expr = self.parse_expression()
            self.expect("DELIMITER", "]")
            init_list = []
            if self.check("="):
                self.advance()
                self.expect("DELIMITER", "{")
                init_list = self.parse_args()
                self.expect("DELIMITER", "}")
            if expect_semi:
                self.expect("DELIMITER", ";")
            return ArrayDeclNode(type_tok.value, name_tok.value, size_expr, init_list, type_tok.line)

        init_expr = None
        if self.check("="):
            self.advance()
            init_expr = self.parse_expression()
        if expect_semi:
            self.expect("DELIMITER", ";")
        return VarDeclNode(type_tok.value, name_tok.value, init_expr, type_tok.line)

    def parse_lvalue(self):
        name_tok = self.expect("IDENTIFIER")
        if self.check("["):
            self.advance()
            idx_expr = self.parse_expression()
            self.expect("DELIMITER", "]")
            return ArrayAccessNode(name_tok.value, idx_expr, name_tok.line)
        return VarNode(name_tok.value, name_tok.line)

    def parse_assign_or_call(self):
        next_tok = self.tokens[min(self.pos + 1, len(self.tokens) - 1)]
        if next_tok.token_type == "DELIMITER" and next_tok.value == "(":
            name_tok = self.advance()
            self.advance()
            args = [] if self.check(")") else self.parse_args()
            self.expect("DELIMITER", ")")
            self.expect("DELIMITER", ";")
            return CallNode(name_tok.value, args, name_tok.line)

        target = self.parse_lvalue()
        eq_tok = self.expect("ASSIGNMENT", "=")
        val = self.parse_expression()
        self.expect("DELIMITER", ";")
        return AssignNode(target, val, eq_tok.line)

    def parse_args(self):
        args = [self.parse_expression()]
        while self.check(","):
            self.advance()
            args.append(self.parse_expression())
        return args

    def parse_function(self):
        fn_tok = self.expect("KEYWORD", "FUNCTION")
        ret_tok = self.advance()
        name_tok = self.expect("IDENTIFIER")
        self.expect("DELIMITER", "(")
        params = []
        if not self.check(")"):
            p_type = self.expect("KEYWORD").value
            p_name = self.expect("IDENTIFIER").value
            params.append((p_type, p_name))
            while self.check(","):
                self.advance()
                p_type = self.expect("KEYWORD").value
                p_name = self.expect("IDENTIFIER").value
                params.append((p_type, p_name))
        self.expect("DELIMITER", ")")
        body = self.parse_block()
        return FunctionNode(ret_tok.value, name_tok.value, params, body, fn_tok.line)

    def parse_if(self):
        if_tok = self.expect("KEYWORD", "IF")
        self.expect("DELIMITER", "(")
        cond = self.parse_expression()
        self.expect("DELIMITER", ")")
        then_blk = self.parse_block()
        else_blk = None
        if self.check("ELSE"):
            self.advance()
            if self.check("IF"):
                else_blk = BlockNode([self.parse_if()], self.current().line)
            else:
                else_blk = self.parse_block()
        return IfNode(cond, then_blk, else_blk, if_tok.line)

    def parse_while(self):
        w_tok = self.expect("KEYWORD", "WHILE")
        self.expect("DELIMITER", "(")
        cond = self.parse_expression()
        self.expect("DELIMITER", ")")
        body = self.parse_block()
        return WhileNode(cond, body, w_tok.line)

    def parse_do_while(self):
        d_tok = self.expect("KEYWORD", "DO")
        body = self.parse_block()
        self.expect("KEYWORD", "WHILE")
        self.expect("DELIMITER", "(")
        cond = self.parse_expression()
        self.expect("DELIMITER", ")")
        self.expect("DELIMITER", ";")
        return DoWhileNode(body, cond, d_tok.line)

    def parse_for(self):
        f_tok = self.expect("KEYWORD", "FOR")
        self.expect("DELIMITER", "(")
        init_stmt = None
        if self.current().token_type == "KEYWORD" and self.current().value in DATA_TYPES:
            init_stmt = self.parse_declaration(expect_semi=False)
        elif not self.check(";"):
            target = self.parse_lvalue()
            eq_tok = self.expect("ASSIGNMENT", "=")
            val = self.parse_expression()
            init_stmt = AssignNode(target, val, eq_tok.line)
        self.expect("DELIMITER", ";")

        cond = None if self.check(";") else self.parse_expression()
        self.expect("DELIMITER", ";")

        upd_stmt = None
        if not self.check(")"):
            target = self.parse_lvalue()
            eq_tok = self.expect("ASSIGNMENT", "=")
            val = self.parse_expression()
            upd_stmt = AssignNode(target, val, eq_tok.line)
        self.expect("DELIMITER", ")")
        body = self.parse_block()
        return ForNode(init_stmt, cond, upd_stmt, body, f_tok.line)

    def parse_switch(self):
        sw_tok = self.expect("KEYWORD", "SWITCH")
        self.expect("DELIMITER", "(")
        expr = self.parse_expression()
        self.expect("DELIMITER", ")")
        self.expect("DELIMITER", "{")
        cases = []
        while self.check("CASE"):
            c_tok = self.advance()
            lit = self.parse_factor()
            self.expect("DELIMITER", ":")
            stmts = []
            while not self.at_end() and not self.check("CASE") and not self.check("DEFAULT") and not self.check("}"):
                stmts.append(self.parse_statement())
            cases.append(CaseNode(lit, stmts, c_tok.line))
        default_stmts = []
        if self.check("DEFAULT"):
            self.advance()
            self.expect("DELIMITER", ":")
            while not self.at_end() and not self.check("}"):
                default_stmts.append(self.parse_statement())
        self.expect("DELIMITER", "}")
        return SwitchNode(expr, cases, default_stmts, sw_tok.line)

    def parse_output(self):
        tok = self.expect("KEYWORD", "OUTPUT")
        self.expect("DELIMITER", "(")
        args = self.parse_args()
        self.expect("DELIMITER", ")")
        self.expect("DELIMITER", ";")
        return OutputNode(args, tok.line)

    def parse_input(self):
        tok = self.expect("KEYWORD", "INPUT")
        self.expect("DELIMITER", "(")
        target = self.parse_lvalue()
        self.expect("DELIMITER", ")")
        self.expect("DELIMITER", ";")
        return InputNode(target, tok.line)

    def parse_return(self):
        tok = self.expect("KEYWORD", "RETURN")
        expr = None if self.check(";") else self.parse_expression()
        self.expect("DELIMITER", ";")
        return ReturnNode(expr, tok.line)

    def parse_block(self):
        tok = self.expect("DELIMITER", "{")
        stmts = []
        while not self.at_end() and not self.check("}"):
            stmts.append(self.parse_statement())
        self.expect("DELIMITER", "}")
        return BlockNode(stmts, tok.line)

    def parse_expression(self):
        node = self.parse_and()
        while self.check("OR"):
            op = self.advance()
            node = BinaryOpNode("OR", node, self.parse_and(), op.line)
        return node

    def parse_and(self):
        node = self.parse_not()
        while self.check("AND"):
            op = self.advance()
            node = BinaryOpNode("AND", node, self.parse_not(), op.line)
        return node

    def parse_not(self):
        if self.check("NOT"):
            op = self.advance()
            return UnaryOpNode("NOT", self.parse_not(), op.line)
        return self.parse_relational()

    def parse_relational(self):
        node = self.parse_arith()
        if self.current().token_type == "RELATIONAL_OPERATOR":
            op = self.advance()
            node = BinaryOpNode(op.value, node, self.parse_arith(), op.line)
        return node

    def parse_arith(self):
        node = self.parse_term()
        while self.current().token_type == "ARITHMETIC_OPERATOR" and self.current().value in ("+", "-"):
            op = self.advance()
            node = BinaryOpNode(op.value, node, self.parse_term(), op.line)
        return node

    def parse_term(self):
        node = self.parse_factor()
        while self.current().token_type == "ARITHMETIC_OPERATOR" and self.current().value in ("*", "/", "%"):
            op = self.advance()
            node = BinaryOpNode(op.value, node, self.parse_factor(), op.line)
        return node

    def parse_factor(self):
        tok = self.current()
        if tok.token_type in LITERAL_TYPES:
            self.advance()
            return LiteralNode(tok.token_type, tok.value, tok.line)
        if tok.token_type == "IDENTIFIER":
            self.advance()
            if self.check("["):
                self.advance()
                idx_expr = self.parse_expression()
                self.expect("DELIMITER", "]")
                return ArrayAccessNode(tok.value, idx_expr, tok.line)
            if self.check("("):
                self.advance()
                args = [] if self.check(")") else self.parse_args()
                self.expect("DELIMITER", ")")
                return CallNode(tok.value, args, tok.line)
            return VarNode(tok.value, tok.line)
        if self.check("("):
            self.advance()
            expr = self.parse_expression()
            self.expect("DELIMITER", ")")
            return expr
        if tok.token_type == "ARITHMETIC_OPERATOR" and tok.value in ("+", "-"):
            op = self.advance()
            return UnaryOpNode(op.value, self.parse_factor(), op.line)
        raise SyntaxError(f"AST Error at Line {tok.line}: expected expression, found '{tok.value}'")


def format_ast(node, indent=0):
    """Return a readable tree string for an AST node."""
    pad = "  " * indent
    if isinstance(node, ProgramNode):
        lines = [f"{pad}Program"]
        for s in node.statements:
            lines.append(format_ast(s, indent + 1))
        return "\n".join(lines)
    if isinstance(node, BlockNode):
        lines = [f"{pad}Block"]
        for s in node.statements:
            lines.append(format_ast(s, indent + 1))
        return "\n".join(lines)
    if isinstance(node, VarDeclNode):
        out = f"{pad}VarDecl({node.var_type} {node.name})"
        if node.init_expr is not None:
            out += "\n" + format_ast(node.init_expr, indent + 1)
        return out
    if isinstance(node, ArrayDeclNode):
        return f"{pad}ArrayDecl({node.elem_type} {node.name}[...])"
    if isinstance(node, AssignNode):
        return f"{pad}Assign\n{format_ast(node.target, indent + 1)}\n{format_ast(node.value_expr, indent + 1)}"
    if isinstance(node, IfNode):
        lines = [f"{pad}If", format_ast(node.condition, indent + 1), format_ast(node.then_block, indent + 1)]
        if node.else_block is not None:
            lines.append(f"{pad}Else")
            lines.append(format_ast(node.else_block, indent + 1))
        return "\n".join(lines)
    if isinstance(node, WhileNode):
        return f"{pad}While\n{format_ast(node.condition, indent + 1)}\n{format_ast(node.body, indent + 1)}"
    if isinstance(node, DoWhileNode):
        return f"{pad}DoWhile\n{format_ast(node.body, indent + 1)}\n{format_ast(node.condition, indent + 1)}"
    if isinstance(node, ForNode):
        return f"{pad}For\n{format_ast(node.body, indent + 1)}"
    if isinstance(node, SwitchNode):
        return f"{pad}Switch({len(node.cases)} cases)"
    if isinstance(node, FunctionNode):
        p_str = ", ".join(f"{t} {n}" for t, n in node.params)
        return f"{pad}Function({node.return_type} {node.name}({p_str}))\n{format_ast(node.body, indent + 1)}"
    if isinstance(node, ReturnNode):
        if node.expr is None:
            return f"{pad}Return(VOID)"
        return f"{pad}Return\n{format_ast(node.expr, indent + 1)}"
    if isinstance(node, OutputNode):
        lines = [f"{pad}Output"]
        for a in node.args:
            lines.append(format_ast(a, indent + 1))
        return "\n".join(lines)
    if isinstance(node, InputNode):
        return f"{pad}Input\n{format_ast(node.target, indent + 1)}"
    if isinstance(node, CallNode):
        lines = [f"{pad}Call({node.name})"]
        for a in node.args:
            lines.append(format_ast(a, indent + 1))
        return "\n".join(lines)
    if isinstance(node, BinaryOpNode):
        return f"{pad}BinOp({node.op})\n{format_ast(node.left, indent + 1)}\n{format_ast(node.right, indent + 1)}"
    if isinstance(node, UnaryOpNode):
        return f"{pad}UnaryOp({node.op})\n{format_ast(node.operand, indent + 1)}"
    if isinstance(node, LiteralNode):
        return f"{pad}Literal({node.value})"
    if isinstance(node, VarNode):
        return f"{pad}Var({node.name})"
    if isinstance(node, ArrayAccessNode):
        return f"{pad}ArrayAccess({node.name})\n{format_ast(node.index_expr, indent + 1)}"
    return f"{pad}{type(node).__name__}"
