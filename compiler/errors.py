"""User-facing compiler diagnostics."""
class CompileError(Exception):
    phase: str
    recoverable = False

class SyntaxError_(CompileError):
    phase = "syntax"

class UnknownText(SyntaxError_):
    recoverable = True

class SemanticError(CompileError):
    phase = "semantic"
