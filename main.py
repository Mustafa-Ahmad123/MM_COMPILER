from compiler.lexer import Lexer

source = """
INTEGER age = 20;
FLOAT marks = 85.5;
BOOL eligible = TRUE;

IF (age >= 18 AND marks > 70) {
    OUTPUT("Eligible");
}

// Single-line comment

/* Multi-line
   comment */

CHARACTER grade = 'A';
"""

lexer = Lexer(source)

tokens = lexer.get_tokens()

for token in tokens:
    print(token)