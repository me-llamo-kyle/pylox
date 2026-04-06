#!/usr/bin/env python3

from dataclasses import dataclass
from token_type import TokenType, Token


class ErrorReporter:
    def __init__(self):
        self.had_error = False
        self.had_runtime_error = False

    def scan_error(self, line, message):
        self.report(line, "", message)
        self.had_error = True

    def parse_error(self, token: Token, message: str):
        location = (
            " at end" if token.token_type == TokenType.EOF else f" at '{token.lexeme}'"
        )
        self.report(token.line, location, message)
        self.had_error = True

    def runtime_error(self, err):
        location = (
            " at end"
            if err.token.token_type == TokenType.EOF
            else f" at '{err.token.lexeme}'"
        )
        self.report(err.token.line, location, err.message)
        self.had_runtime_error = True

    def report(self, line, where, message):
        print(f"[line {line}] Error{where}:\n{message}")


class BruhMomentReporter(ErrorReporter):
    def report(self, line, where, message):
        print(f"[line {line}] Bruh moment{where}:\n{message} (bruh)")


@dataclass
class LoxRuntimeError(RuntimeError):
    token: Token
    message: str
