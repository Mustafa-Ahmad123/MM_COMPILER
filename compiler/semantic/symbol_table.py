"""Symbol Table and nested Scope Management for MM."""


class Symbol:
    def __init__(self, name, data_type, kind="variable", scope_name="global", line=0, params=None):
        self.name = name
        self.data_type = data_type
        self.kind = kind            # 'variable', 'array', 'parameter', 'function'
        self.scope_name = scope_name
        self.line = line
        self.params = params or []  # list of param types for functions


class Scope:
    def __init__(self, name, parent=None):
        self.name = name
        self.parent = parent
        self.symbols = {}           # name -> Symbol or list[Symbol] (for overloaded functions)


class SymbolTable:
    """Manages nested lexical scopes and records all declared symbols for reporting."""

    def __init__(self):
        self.global_scope = Scope("global")
        self.current_scope = self.global_scope
        self.history = []

    def enter_scope(self, name):
        self.current_scope = Scope(name, parent=self.current_scope)

    def exit_scope(self):
        if self.current_scope.parent is not None:
            self.current_scope = self.current_scope.parent

    def declare(self, symbol):
        """Declare a variable/array/param or overloaded function in current scope."""
        existing = self.current_scope.symbols.get(symbol.name)

        if symbol.kind == "function":
            if existing is None:
                self.current_scope.symbols[symbol.name] = [symbol]
                self.history.append(symbol)
                return True, None
            if not isinstance(existing, list):
                return False, f"Semantic Error at Line {symbol.line}: '{symbol.name}' already declared as {existing.kind}"
            # Function overloading: allow same name only if parameter type list differs
            for fn in existing:
                if fn.params == symbol.params:
                    return False, (
                        f"Semantic Error at Line {symbol.line}: duplicate function "
                        f"'{symbol.name}({', '.join(symbol.params)})'"
                    )
            existing.append(symbol)
            self.history.append(symbol)
            return True, None

        if existing is not None:
            return False, (
                f"Semantic Error at Line {symbol.line}: redeclaration of "
                f"'{symbol.name}' in scope '{self.current_scope.name}'"
            )

        self.current_scope.symbols[symbol.name] = symbol
        self.history.append(symbol)
        return True, None

    def lookup(self, name):
        """Look up a symbol from innermost scope outward."""
        scope = self.current_scope
        while scope is not None:
            if name in scope.symbols:
                return scope.symbols[name]
            scope = scope.parent
        return None

    def format_table(self):
        lines = [f"  {'NAME':<14} | {'KIND':<10} | {'TYPE':<12} | {'SCOPE':<14} | LINE"]
        lines.append("  " + "-" * 64)
        for s in self.history:
            t_str = s.data_type
            if s.kind == "function":
                t_str = f"({','.join(s.params)})->{s.data_type}"
            lines.append(f"  {s.name:<14} | {s.kind:<10} | {t_str:<12} | {s.scope_name:<14} | {s.line}")
        return "\n".join(lines)
