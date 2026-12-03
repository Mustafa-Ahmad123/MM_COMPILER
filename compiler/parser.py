DATA_TYPES = ("INTEGER", "FLOAT", "CHARACTER", "STRING", "BOOL")

LITERAL_TYPES = (
    "INTEGER_LITERAL",
    "FLOAT_LITERAL",
    "STRING_LITERAL",
    "CHARACTER_LITERAL",
    "BOOLEAN_LITERAL",
)

# Keywords that can start a statement 
STATEMENT_STARTERS = (
    "INTEGER", "FLOAT", "CHARACTER", "STRING", "BOOL",
    "IF", "SWITCH", "FOR", "WHILE", "DO",
    "RETURN", "BREAK", "INPUT", "OUTPUT", "FUNCTION",
)


class Parser:

    def __init__(self, tokens):
        self.tokens = tokens
        self.position = 0
        self.errors = []        # all syntax errors found

    # ------------------------------------------------------------
    # Helper functions
    # ------------------------------------------------------------

    # Get current token
    def current_token(self):
        return self.tokens[self.position]

    # Move to next token
    def advance(self):
        token = self.current_token()

        if token.token_type != "EOF":
            self.position += 1

        return token

    # Raise a syntax error with the line number and the token found
    def error(self, message):
        token = self.current_token()

        if token.token_type == "EOF":
            found = "end of file"
        else:
            found = f"'{token.value}'"

        raise SyntaxError(f"Syntax Error at Line {token.line}: {message} (found {found})")

    # Check expected token
    def expect(self, token_type, value=None, message=None):
        token = self.current_token()

        if token.token_type == token_type and (
            value is None or token.value == value
        ):
            return self.advance()

        if message is None:
            expected = value if value is not None else token_type
            message = f"expected '{expected}'"

        self.error(message)

    # Check current token value
    # (a string or character like "OR" or ';' is never a keyword or symbol)
    def check(self, value):
        token = self.current_token()

        if token.token_type in ("STRING_LITERAL", "CHARACTER_LITERAL"):
            return False

        return token.value == value

    # Is the current token a data type keyword?
    def is_type(self):
        token = self.current_token()
        return token.token_type == "KEYWORD" and token.value in DATA_TYPES

    # Is the current token the end of the file?
    def at_end(self):
        return self.current_token().token_type == "EOF"

    # After an error, skip tokens until a safe place to continue
    def synchronize(self):
        while not self.at_end():

            if self.check(";"):
                self.advance()
                return

            if self.check("}"):
                return

            token = self.current_token()

            if token.token_type == "KEYWORD" and token.value in STATEMENT_STARTERS:
                return

            self.advance()

    # Parse one statement; if it has an error, save the error and continue
    def parse_statement_safe(self, allow_function=False):
        start = self.position

        try:
            self.parse_statement(allow_function)
        except SyntaxError as error:
            self.errors.append(str(error))
            self.synchronize()

            # Make sure we always move forward (no infinite loop)
            if self.position == start:
                self.advance()

    # ------------------------------------------------------------
    # Program
    # ------------------------------------------------------------

    # Start parsing complete program. Returns True if there were no errors.
    def parse_program(self):

        while not self.at_end():
            self.parse_statement_safe(allow_function=True)

        if self.errors:
            print("=== SYNTAX ERRORS ===")
            for error in self.errors:
                print(error)
            return False

        print("Syntax Analysis Successful!")
        return True

    # ------------------------------------------------------------
    # Statements
    # ------------------------------------------------------------

    # Identify statement type
    def parse_statement(self, allow_function=False):

        token = self.current_token()

        if token.token_type == "KEYWORD":

            if token.value in DATA_TYPES:
                self.parse_declaration()

            elif token.value == "FUNCTION":
                # Functions are only allowed at the top level
                if not allow_function:
                    self.errors.append(
                        f"Syntax Error at Line {token.line}: "
                        f"functions can only be declared at the top level"
                    )
                self.parse_function()

            elif token.value == "IF":
                self.parse_if()

            elif token.value == "WHILE":
                self.parse_while()

            elif token.value == "DO":
                self.parse_do_while()

            elif token.value == "FOR":
                self.parse_for()

            elif token.value == "SWITCH":
                self.parse_switch()

            elif token.value == "OUTPUT":
                self.parse_output()

            elif token.value == "INPUT":
                self.parse_input()

            elif token.value == "RETURN":
                self.parse_return()

            elif token.value == "BREAK":
                self.advance()
                self.expect("DELIMITER", ";")

            else:
                self.error("unexpected keyword at the start of a statement")

        elif token.token_type == "IDENTIFIER":
            self.parse_assignment_or_function_call()

        elif token.token_type == "DELIMITER" and token.value == "{":
            self.parse_block()

        else:
            self.error("unexpected token at the start of a statement")

    # Variable declaration:  type name [ = expr ] ;
    # Array declaration:     type name [ size ] [ = { a, b, c } ] ;
    def parse_declaration(self, expect_semicolon=True):

        self.expect("KEYWORD")
        self.expect("IDENTIFIER", message="expected a variable name")

        # Array declaration
        if self.check("["):
            self.advance()
            self.parse_expression()
            self.expect("DELIMITER", "]")

        # Initialization
        if self.check("="):
            self.advance()

            # Array initialization: {1, 2, 3}
            if self.check("{"):
                self.advance()
                self.parse_arguments()
                self.expect("DELIMITER", "}")

            else:
                self.parse_expression()

        if expect_semicolon:
            self.expect("DELIMITER", ";")

    # lvalue -> IDENTIFIER | IDENTIFIER [ expr ]
    def parse_lvalue(self):

        self.expect("IDENTIFIER", message="expected a variable name")

        if self.check("["):
            self.advance()
            self.parse_expression()
            self.expect("DELIMITER", "]")

    # assignment without semicolon:  x = expr   or   arr[i] = expr
    def parse_simple_assignment(self):

        self.parse_lvalue()
        self.expect("ASSIGNMENT", "=", "expected '=' in assignment")
        self.parse_expression()

    # A statement that starts with a name: function call or assignment
    def parse_assignment_or_function_call(self):

        next_token = self.tokens[min(self.position + 1, len(self.tokens) - 1)]

        # Function call:  add(2, 3);
        if next_token.token_type == "DELIMITER" and next_token.value == "(":
            self.advance()      # function name
            self.advance()      # (

            if not self.check(")"):
                self.parse_arguments()

            self.expect("DELIMITER", ")")
            self.expect("DELIMITER", ";")
            return

        # Assignment:  x = 5;   or   arr[0] = 5;
        self.parse_simple_assignment()
        self.expect("DELIMITER", ";")

    # Function arguments
    def parse_arguments(self):

        self.parse_expression()

        while self.check(","):
            self.advance()
            self.parse_expression()

    # OUTPUT statement
    def parse_output(self):

        self.expect("KEYWORD", "OUTPUT")
        self.expect("DELIMITER", "(")
        self.parse_arguments()
        self.expect("DELIMITER", ")")
        self.expect("DELIMITER", ";")

    # INPUT statement:  INPUT(x);   or   INPUT(arr[0]);
    def parse_input(self):

        self.expect("KEYWORD", "INPUT")
        self.expect("DELIMITER", "(")
        self.parse_lvalue()
        self.expect("DELIMITER", ")")
        self.expect("DELIMITER", ";")

    # IF and ELSE statements
    def parse_if(self):

        self.expect("KEYWORD", "IF")
        self.expect("DELIMITER", "(")
        self.parse_expression()
        self.expect("DELIMITER", ")")

        self.parse_block()

        if self.check("ELSE"):
            self.advance()

            if self.check("IF"):
                self.parse_if()
            else:
                self.parse_block()

    # WHILE loop
    def parse_while(self):

        self.expect("KEYWORD", "WHILE")
        self.expect("DELIMITER", "(")
        self.parse_expression()
        self.expect("DELIMITER", ")")

        self.parse_block()

    # DO-WHILE loop
    def parse_do_while(self):

        self.expect("KEYWORD", "DO")
        self.parse_block()

        self.expect("KEYWORD", "WHILE", message="expected WHILE after the DO block")
        self.expect("DELIMITER", "(")
        self.parse_expression()
        self.expect("DELIMITER", ")")
        self.expect("DELIMITER", ";")

    # FOR loop:  FOR ( init ; condition ; update ) { ... }
    def parse_for(self):

        self.expect("KEYWORD", "FOR")
        self.expect("DELIMITER", "(")

        # Initialization
        if self.is_type():
            self.parse_declaration(expect_semicolon=False)
        elif not self.check(";"):
            self.parse_simple_assignment()

        self.expect("DELIMITER", ";")

        # Condition
        if not self.check(";"):
            self.parse_expression()

        self.expect("DELIMITER", ";")

        # Update
        if not self.check(")"):
            self.parse_simple_assignment()

        self.expect("DELIMITER", ")")
        self.parse_block()

    # SWITCH statement
    def parse_switch(self):

        self.expect("KEYWORD", "SWITCH")
        self.expect("DELIMITER", "(")
        self.parse_expression()
        self.expect("DELIMITER", ")")
        self.expect("DELIMITER", "{")

        while self.check("CASE"):
            self.advance()

            # allow negative numbers:  CASE -1:
            if self.check("-"):
                self.advance()

            self.parse_literal()
            self.expect("DELIMITER", ":")
            self.parse_case_statements()

        if self.check("DEFAULT"):
            self.advance()
            self.expect("DELIMITER", ":")
            self.parse_case_statements()

        self.expect("DELIMITER", "}", message="expected CASE, DEFAULT or '}' in switch")

    # Statements inside one CASE / DEFAULT (until the next CASE, DEFAULT or '}')
    def parse_case_statements(self):

        while (
            not self.at_end()
            and not self.check("CASE")
            and not self.check("DEFAULT")
            and not self.check("}")
        ):
            self.parse_statement_safe()

    # Function declaration
    def parse_function(self):

        self.expect("KEYWORD", "FUNCTION")

        # Return type
        token = self.current_token()

        if self.is_type() or (token.token_type == "KEYWORD" and token.value == "VOID"):
            self.advance()
        else:
            self.error("invalid function return type")

        self.expect("IDENTIFIER", message="expected a function name")
        self.expect("DELIMITER", "(")

        # Parameters
        if not self.check(")"):
            self.parse_parameters()

        self.expect("DELIMITER", ")")
        self.parse_block()

    # Function parameters:  type name, type name, ...
    def parse_parameters(self):

        self.parse_parameter()

        while self.check(","):
            self.advance()
            self.parse_parameter()

    def parse_parameter(self):

        if not self.is_type():
            self.error("expected a parameter type")

        self.advance()
        self.expect("IDENTIFIER", message="expected a parameter name")

    # RETURN statement
    def parse_return(self):

        self.expect("KEYWORD", "RETURN")

        if not self.check(";"):
            self.parse_expression()

        self.expect("DELIMITER", ";")

    # Code block { }
    def parse_block(self):

        self.expect("DELIMITER", "{")

        while not self.at_end() and not self.check("}"):
            self.parse_statement_safe()

        self.expect("DELIMITER", "}", message="missing closing '}' for the block")

    # ------------------------------------------------------------
    # Expressions (lowest precedence first)
    # OR -> AND -> NOT -> relational -> + - -> * / % -> factor
    # ------------------------------------------------------------

    # Logical OR
    def parse_expression(self):

        self.parse_logical_and()

        while self.check("OR"):
            self.advance()
            self.parse_logical_and()

    # Logical AND
    def parse_logical_and(self):

        self.parse_not()

        while self.check("AND"):
            self.advance()
            self.parse_not()

    # Logical NOT
    def parse_not(self):

        if self.check("NOT"):
            self.advance()
            self.parse_not()

        else:
            self.parse_relational()

    # Relational expressions
    def parse_relational(self):

        self.parse_arithmetic()

        if self.current_token().token_type == "RELATIONAL_OPERATOR":
            self.advance()
            self.parse_arithmetic()

    # Addition and subtraction
    def parse_arithmetic(self):

        self.parse_term()

        while (
            self.current_token().token_type == "ARITHMETIC_OPERATOR"
            and self.current_token().value in ("+", "-")
        ):
            self.advance()
            self.parse_term()

    # Multiplication, division and modulus
    def parse_term(self):

        self.parse_factor()

        while (
            self.current_token().token_type == "ARITHMETIC_OPERATOR"
            and self.current_token().value in ("*", "/", "%")
        ):
            self.advance()
            self.parse_factor()

    # Literals, identifiers, calls, array access and parentheses
    def parse_factor(self):

        token = self.current_token()

        if token.token_type in LITERAL_TYPES:
            self.advance()

        elif token.token_type == "IDENTIFIER":
            self.advance()

            # Array access:  arr[i]
            if self.check("["):
                self.advance()
                self.parse_expression()
                self.expect("DELIMITER", "]")

            # Function call:  add(1, 2)
            elif self.check("("):
                self.advance()

                if not self.check(")"):
                    self.parse_arguments()

                self.expect("DELIMITER", ")")

        elif self.check("("):
            self.advance()
            self.parse_expression()
            self.expect("DELIMITER", ")")

        elif token.token_type == "ARITHMETIC_OPERATOR" and token.value in ("+", "-"):
            self.advance()
            self.parse_factor()

        else:
            self.error("expected an expression")

    # Literal values for SWITCH CASE
    def parse_literal(self):

        if self.current_token().token_type in LITERAL_TYPES:
            self.advance()
        else:
            self.error("expected a literal value")