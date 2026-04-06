#!/usr/bin/env python3
import sys

from scanner import Scanner
from token_type import Token, TokenType
from parser import Parser
from ast_printer import ast_printer
from interpreter import Interpreter
from error_reporter import ErrorReporter, BruhMomentReporter
from resolver import Resolver


class Lox:
    def __init__(self, error_reporter: ErrorReporter | None = None):
        if error_reporter is None:
            self.error_reporter = ErrorReporter()
        else:
            self.error_reporter = error_reporter
        self.interpreter = Interpreter(self.error_reporter)

    def __call__(self, argvs: list):
        if "-b" in argvs:
            self.error_reporter = BruhMomentReporter()
            self.interpreter.error_reporter = BruhMomentReporter()
            argvs.remove("-b")
        if len(argvs) > 2:
            print("Usage: python pylox.py [script]")
            sys.exit(64)
        elif len(argvs) == 2:
            self.run_file(argvs[1])
        else:
            self.run_prompt()

    def run_file(self, path):
        with open(path, "r") as f:
            contents = f.read()

        self.run(contents, in_repl=False)

        if self.error_reporter.had_error:
            sys.exit(65)
        if self.error_reporter.had_runtime_error:
            sys.exit(70)

    def run_prompt(self):
        while True:
            try:
                line = input("> ")
                self.run(line, in_repl=True)
                self.error_reporter.had_error = False
            except EOFError:
                break

    def run(self, source: str, in_repl=False):
        scanner = Scanner(source, self.error_reporter)
        tokens = scanner.scan_tokens()
        parser = Parser(tokens, self.error_reporter, in_repl=in_repl)
        statements = parser.parse()
        # Stop if there was a parse error
        if self.error_reporter.had_error:
            return
        resolver = Resolver(self.interpreter, self.error_reporter)
        resolver.resolve(statements)
        # Stop if there was a resolution error
        if self.error_reporter.had_error:
            return

        self.interpreter.interpret(statements)


def main():
    Lox()(sys.argv)


if __name__ == "__main__":
    main()
