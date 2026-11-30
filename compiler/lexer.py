from compiler.tokens import (
    Token,
    KEYWORDS,
    ARITHMETIC_OPERATORS,
    RELATIONAL_OPERATORS,
    ASSIGNMENT_OPERATORS,
    LOGICAL_OPERATORS,
    DELIMITERS
)


class Lexer:
    def __init__(self, source_code):
        self.source_code = source_code
        self.position = 0
        self.line = 1
        self.tokens = []
        self.errors = []   

    # Return the current character
    def current_char(self):
        if self.position < len(self.source_code):
            return self.source_code[self.position]

        return None


    # Move to the next character
    def advance(self):
        if self.current_char() == "\n":
            self.line += 1

        self.position += 1


    # Skip spaces, tabs, and newlines
    def skip_whitespace(self):
        while self.current_char() is not None and self.current_char().isspace():
            self.advance()


    # Recognize keywords, identifiers and logical operators
    def identifier(self):
        value = ""

        while self.current_char() is not None and (
            self.current_char().isalnum() or self.current_char() == "_"
        ):
            value += self.current_char()
            self.advance()

        if value in LOGICAL_OPERATORS:
            return Token("LOGICAL_OPERATOR", value, self.line)

        if value in ("TRUE", "FALSE"):
            return Token("BOOLEAN_LITERAL", value, self.line)

        if value in KEYWORDS:
            return Token("KEYWORD", value, self.line)

        return Token("IDENTIFIER", value, self.line)


    # Recognize integer and floating-point numbers
    def number(self):
        value = ""
        token_type = "INTEGER_LITERAL"

        while self.current_char() is not None and self.current_char().isdigit():
            value += self.current_char()
            self.advance()

        if self.current_char() == ".":
            token_type = "FLOAT_LITERAL"
            value += self.current_char()
            self.advance()

            if self.current_char() is None or not self.current_char().isdigit():
                return Token("INVALID", value, self.line)

            while self.current_char() is not None and self.current_char().isdigit():
                value += self.current_char()
                self.advance()

        # A number directly followed by letters (like 12abc) is invalid
        if self.current_char() is not None and (
            self.current_char().isalpha() or self.current_char() == "_"
        ):
            while self.current_char() is not None and (
                self.current_char().isalnum() or self.current_char() == "_"
            ):
                value += self.current_char()
                self.advance()

            return Token("INVALID", value, self.line)

        return Token(token_type, value, self.line)


    # Recognize string literals
    def string_literal(self):
        quote = self.current_char()
        value = ""

        self.advance()

        while self.current_char() is not None and self.current_char() != quote:
            if self.current_char() == "\n":
                return Token("INVALID", value, self.line)

            value += self.current_char()
            self.advance()

        if self.current_char() is None:
            return Token("INVALID", value, self.line)

        self.advance()

        return Token("STRING_LITERAL", value, self.line)


    # Recognize character literals
    def character_literal(self):
        self.advance()

        if self.current_char() is None or self.current_char() in ("'", "\n"):
            return Token("INVALID", "", self.line)

        value = self.current_char()
        self.advance()

        if self.current_char() != "'":
            return Token("INVALID", value, self.line)

        self.advance()

        return Token("CHARACTER_LITERAL", value, self.line)


    # Recognize operators
    def operator(self):
        char = self.current_char()
        next_char = ""

        if self.position + 1 < len(self.source_code):
            next_char = self.source_code[self.position + 1]

        operator_value = char + next_char

        # Two-character relational operators (>=, <=, ==, !=)
        if len(operator_value) == 2 and operator_value in RELATIONAL_OPERATORS:
            self.advance()
            self.advance()
            return Token("RELATIONAL_OPERATOR", operator_value, self.line)

        # One-character relational operators (>, <)
        if char in RELATIONAL_OPERATORS:
            self.advance()
            return Token("RELATIONAL_OPERATOR", char, self.line)

        if char in ARITHMETIC_OPERATORS:
            self.advance()
            return Token("ARITHMETIC_OPERATOR", char, self.line)

        if char in ASSIGNMENT_OPERATORS:
            self.advance()
            return Token("ASSIGNMENT", char, self.line)

        # Anything else (for example a lone '!') is invalid
        self.advance()
        return Token("INVALID", char, self.line)


    # Recognize delimiters
    def delimiter(self):
        char = self.current_char()

        if char in DELIMITERS:
            self.advance()
            return Token("DELIMITER", char, self.line)

        self.advance()
        return Token("INVALID", char, self.line)


    # Recognize and skip comments
    def comment(self):
        # Check the second character
        next_char = ""

        if self.position + 1 < len(self.source_code):
            next_char = self.source_code[self.position + 1]

        # Single-line comment: //
        if self.current_char() == "/" and next_char == "/":
            while self.current_char() is not None and self.current_char() != "\n":
                self.advance()

            return True

        # Multi-line comment: /* */
        if self.current_char() == "/" and next_char == "*":
            start_line = self.line
            self.advance()
            self.advance()

            while self.current_char() is not None:
                if (
                    self.current_char() == "*"
                    and self.position + 1 < len(self.source_code)
                    and self.source_code[self.position + 1] == "/"
                ):
                    self.advance()
                    self.advance()
                    return True

                self.advance()

            # Reached end of file without finding */
            self.tokens.append(Token("INVALID", "unterminated comment", start_line))
            self.errors.append(f"Line {start_line}: unterminated comment")
            return True

        return False


    # Generate tokens from complete source code
    def get_tokens(self):

        while self.current_char() is not None:

            # Skip whitespace
            if self.current_char().isspace():
                self.skip_whitespace()
                continue

            # Skip comments
            if self.comment():
                continue

            char = self.current_char()

            # Recognize identifiers and keywords
            if char.isalpha() or char == "_":
                token = self.identifier()

            # Recognize numbers
            elif char.isdigit():
                token = self.number()

            # Recognize string literals
            elif char == '"':
                token = self.string_literal()

            # Recognize character literals
            elif char == "'":
                token = self.character_literal()

            # Recognize operators
            elif char in "+-*/%><=!":
                token = self.operator()

            # Recognize delimiters
            elif char in "(){}[];,:":
                token = self.delimiter()

            # Handle invalid characters
            else:
                token = Token("INVALID", char, self.line)
                self.advance()

            # Record a readable message for every lexical error
            if token.token_type == "INVALID":
                self.errors.append(f"Line {token.line}: invalid token '{token.value}'")

            self.tokens.append(token)

        # Add EOF token at the end
        self.tokens.append(Token("EOF", "EOF", self.line))

        return self.tokens