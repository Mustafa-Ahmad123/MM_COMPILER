# MM_COMPILER

A custom compiler for the **MM (UniLang)** programming language, built in Python. It processes source code through a complete front-end and middle-end compilation pipeline, translating high-level constructs into Three-Address Code (TAC).

## Features

- **Lexical Analysis:** Tokenizes keywords, identifiers, operators, and literals.
- **Syntax Analysis:** Parses source code and builds an Abstract Syntax Tree (AST).
- **Semantic Analysis:** Performs symbol table management, scope resolution, and type checking.
- **Intermediate Code Generation:** Generates Three-Address Code (TAC) supporting:
  - Variable and array declarations
  - Control-flow statements (`if`, `while`, `do-while`, `for`, `switch`)
  - Functions and function calls
  - Short-circuit Boolean evaluation

## Getting Started

### Prerequisites

- Python 3.8 or higher

### Usage

```bash
git clone [https://github.com/Mustafa-Ahmad123/MM_COMPILER.git](https://github.com/Mustafa-Ahmad123/MM_COMPILER.git)
cd MM_COMPILER
python main.py path/to/source_file.mm
MM_COMPILER/
├── lexer/          # Tokenizer and lexical rules
├── parser/         # Grammar rules and AST generation
├── semantic/       # Symbol table and type checking
├── codegen/        # Three-Address Code (TAC) generator
├── tests/          # Sample MM programs and test cases
└── README.md

