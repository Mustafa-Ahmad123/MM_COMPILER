
# MM Language Reserved Words
KEYWORDS = {
    "INTEGER", "FLOAT", "CHARACTER", "STRING", "BOOL",
    "TRUE", "FALSE",
    "IF", "ELSE", "SWITCH", "CASE", "DEFAULT",
    "FOR", "WHILE", "DO",
    "FUNCTION", "RETURN", "VOID",
    "INPUT", "OUTPUT",
    "AND", "OR", "NOT"
}


# MM Language Token Types
TOKEN_TYPES = {
    "KEYWORD",
    "IDENTIFIER",
    "INTEGER_LITERAL",
    "FLOAT_LITERAL",
    "STRING_LITERAL",
    "CHARACTER_LITERAL",
    "BOOLEAN_LITERAL",
    "ARITHMETIC_OPERATOR",
    "RELATIONAL_OPERATOR",
    "LOGICAL_OPERATOR",
    "ASSIGNMENT",
    "DELIMITER",
    "COMMENT",
    "EOF",
    "INVALID"
}


# Token Class

class Token:
    def __init__(self, token_type, value, line):
        self.token_type = token_type
        self.value = value
        self.line = line

    def __repr__(self):
        return f"Token({self.token_type}, {self.value}, Line {self.line})"



# MM Language Operators

ARITHMETIC_OPERATORS = {
    "+", "-", "*", "/", "%"
}

RELATIONAL_OPERATORS = {
    ">", "<", ">=", "<=", "==", "!="
}

ASSIGNMENT_OPERATORS = {
    "="
}

LOGICAL_OPERATORS = {
    "AND", "OR", "NOT"
}

DELIMITERS = {
    "(", ")", "{", "}", "[", "]",
    ";", ",", ":"
}
