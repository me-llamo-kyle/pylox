#!/usr/bin/env python3

import os
from functools import singledispatchmethod
from dataclasses import dataclass
from abc import ABC, abstractmethod
from time import time
from expr import *
from stmt import *
from token_type import TokenType, Token
from error_reporter import ErrorReporter, LoxRuntimeError
from environment import Environment
from lox_callable import LoxFunction, LoxReturn, LoxCallable
from std_lib import _std_lib
from lox_class import LoxClass, LoxInstance
from abstract_interpreter import AbstractInterpreter
from scanner import Scanner
from parser import Parser
from resolver import Resolver


class Interpreter(AbstractInterpreter):
    def __init__(
        self, error_reporter: ErrorReporter, environment: Environment | None = None
    ):
        self.error_reporter = error_reporter
        self.globals = Environment()
        # add native function(s) to globals
        for name, val in _std_lib.items():
            self.globals.define(name, val)
        self.environment = environment if environment is not None else self.globals
        self.locals = dict()

    def interpret(self, statements: list[Stmt | None]):
        try:
            for statement in statements:
                self.evaluate(statement)
        except LoxRuntimeError as err:
            self.error_reporter.runtime_error(err)

    @singledispatchmethod
    def evaluate(self, arg):
        raise NotImplementedError(f"Cannot evaluate argument of type {type(arg)}")

    @evaluate.register
    def _evaluate_none(self, arg: None):
        pass

    @evaluate.register
    def _evaluate_literal(self, expr: Literal):
        return expr.value

    @evaluate.register
    def _evaluate_grouping(self, expr: Grouping):
        return self.evaluate(expr.expr)

    @evaluate.register
    def _evaluate_unary(self, expr: Unary):
        right = self.evaluate(expr.right)

        match expr.operator.token_type:
            case TokenType.MINUS:
                self.check_number_operands(expr.operator, right)
                return -float(right)
            case TokenType.BANG:
                return not self.is_truthy(right)

    @evaluate.register
    def _evaluate_binary(self, expr: Binary):
        left = self.evaluate(expr.left)
        right = self.evaluate(expr.right)

        match expr.operator.token_type:
            case TokenType.MINUS:
                self.check_number_operands(expr.operator, left, right)
                return float(left) - float(right)
            case TokenType.STAR:
                self.check_number_operands(expr.operator, left, right)
                return float(left) * float(right)
            case TokenType.SLASH:
                self.check_number_operands(expr.operator, left, right)
                return float(left) / float(right)
            case TokenType.CARROT:
                self.check_number_operands(expr.operator, left, right)
                return float(left) ** float(right)
            case TokenType.PLUS:
                if isinstance(left, float) and isinstance(right, float):
                    return float(left) + float(
                        right
                    )  # The casting isn't necessary here, but better to be explicit
                if isinstance(left, str) and isinstance(right, str):
                    return str(left) + str(right)
                raise LoxRuntimeError(
                    expr.operator,
                    "Operands must either both be numbers or both be strings.",
                )
            case TokenType.GREATER:
                self.check_number_operands(expr.operator, left, right)
                return float(left) > float(right)
            case TokenType.GREATER_EQUAL:
                self.check_number_operands(expr.operator, left, right)
                return float(left) >= float(right)
            case TokenType.LESS:
                self.check_number_operands(expr.operator, left, right)
                return float(left) < float(right)
            case TokenType.LESS_EQUAL:
                self.check_number_operands(expr.operator, left, right)
                return float(left) <= float(right)
            case TokenType.BANG_EQUAL:
                return left != right
            case TokenType.EQUAL_EQUAL:
                return left == right

    @evaluate.register
    def _evaluate_logical(self, expr: Logical):
        left = self.evaluate(expr.left)
        if expr.operator.token_type == TokenType.OR and self.is_truthy(left):
            return left
        if expr.operator.token_type == TokenType.AND and not self.is_truthy(left):
            return left
        return self.evaluate(expr.right)

    @evaluate.register
    def _evaluate_set(self, expr: Set):
        obj = self.evaluate(expr.obj)
        if not isinstance(obj, LoxInstance):
            raise LoxRuntimeError(expr.name, "Only instances have fields.")
        value = self.evaluate(expr.value)
        obj.set(expr.name, value)
        return value

    @evaluate.register
    def _evaluate_this(self, expr: This):
        return self.look_up_variable(expr.keyword, expr)

    @evaluate.register
    def _evaluate_super(self, expr: Super):
        distance = self.locals[expr]
        superclass = self.environment.get_at(distance, "super")
        obj = self.environment.get_at(distance - 1, "this")
        method = superclass.find_method(expr.method.lexeme)
        if method is None:
            raise LoxRuntimeError(
                expr.method, f"Undefined property '{expr.method.lexeme}'."
            )
        return method.bind(obj)

    @evaluate.register
    def _evaluate_variable(self, expr: Variable):
        return self.look_up_variable(expr.name, expr)

    def look_up_variable(self, name: Token, expr: Expr) -> object:
        distance = self.locals.get(expr, None)
        if distance is not None:
            return self.environment.get_at(distance, name.lexeme)
        else:
            return self.globals.get(name)

    @evaluate.register
    def _evaluate_call(self, expr: Call):
        function = self.evaluate(expr.callee)
        arguments = [self.evaluate(arg) for arg in expr.arguments]
        if not isinstance(function, LoxCallable):
            raise LoxRuntimeError(
                expr.paren, "Can only call functions, methods, and classes."
            )
        if len(arguments) != function.arity:
            raise LoxRuntimeError(
                expr.paren,
                f"Expected {function.arity} arguments but got {len(arguments)}.",
            )

        result = function.call(self, arguments)
        # tail call optimization - basically trampolining
        while isinstance(result, TailCall):
            result = result.call(self)
        return result

    @evaluate.register
    def _evaluate_get(self, expr: Get):
        obj = self.evaluate(expr.obj)
        if isinstance(obj, LoxInstance):
            return obj.get(expr.name)
        raise LoxRuntimeError(expr.name, "Only instances have properties.")

    @evaluate.register
    def _evaluate_expression_stmt(self, stmt: ExpressionStmt):
        self.evaluate(stmt.expr)

    @evaluate.register
    def _evaluate_function(self, stmt: Function):
        function = LoxFunction(stmt, self.environment)
        self.environment.define(stmt.name.lexeme, function)

    @evaluate.register
    def _evaluate_print_stmt(self, stmt: PrintStmt):
        value = self.evaluate(stmt.expr)
        print(self.stringify(value))

    @evaluate.register
    def _evaluate_error(self, stmt: ErrorStmt):
        message = self.evaluate(stmt.message)
        raise LoxRuntimeError(stmt.keyword, self.stringify(message))

    # @evaluate.register
    # def _evaluate_import(self, stmt: Import):
    #     path = self.evaluate(stmt.path)
    #     if not isinstance(path, str):
    #         raise LoxRuntimeError(stmt.keyword, f"{path} not a valid file path.")
    #     try:
    #         f = open(path, "r")
    #     except:
    #         try:
    #             # Find file from relative path
    #             current_path = os.path.dirname(__file__)
    #             new_path = os.path.relpath(path)
    #             f = open(new_path, "r")
    #         except:
    #             raise LoxRuntimeError(stmt.keyword, f"File at {path} not found.")
    #     with f:
    #         contents = f.read()
    #     # Scan and parse new file
    #     # NOTE would it be easier to hang on to reference to parent Lox object after all?
    #     tokens = Scanner(contents, self.error_reporter).scan_tokens()
    #     # parse errors during import become runtime errors
    #     if self.error_reporter.had_error:
    #         raise LoxRuntimeError(stmt.keyword, f"Parse error while importing {path}.")
    #     statements = Parser(tokens, self.error_reporter, in_repl=False).parse()
    #     if self.error_reporter.had_error:
    #         raise LoxRuntimeError(stmt.keyword, f"Parse error while importing {path}.")
    #     # rewind environment to globals, then resolve & interpret
    #     # any lasting effects from running the new file will be saved in self.globals
    #     old_env = self.environment
    #     self.environment = self.globals
    #     resolver = Resolver(self, self.error_reporter)
    #     resolver.resolve(statements)
    #     if self.error_reporter.had_error:
    #         raise LoxRuntimeError(stmt.keyword, f"Parse error while importing {path}.")
    #     self.interpret(statements)
    #     self.environment = old_env

    @evaluate.register
    def _evaluate_block(self, stmt: Block):
        self.execute_block(stmt.statements, Environment(self.environment))

    def execute_block(self, statements: tuple[Stmt, ...], new_env: Environment) -> None:
        old_env = self.environment
        try:
            self.environment = new_env
            for stmt in statements:
                self.evaluate(stmt)
        finally:
            self.environment = old_env

    @evaluate.register
    def _evaluate_class(self, stmt: Class):
        superclass = None
        if stmt.superclass is not None:
            superclass = self.evaluate(stmt.superclass)
            if not isinstance(superclass, LoxClass):
                raise LoxRuntimeError(
                    stmt.superclass.name, "Superclass must be a class."
                )
        self.environment.define(stmt.name.lexeme, None)
        if superclass is not None:
            self.environment = Environment(self.environment)
            self.environment.define("super", superclass)
        methods = {}
        for method in stmt.methods:
            func = LoxFunction(method, self.environment, method.name.lexeme == "init")
            methods[method.name.lexeme] = func
        klass = LoxClass(stmt.name.lexeme, superclass, methods)
        if superclass is not None:
            self.environment = self.environment.enclosing
        self.environment.assign(stmt.name, klass)

    @evaluate.register
    def _evaluate_if_stmt(self, stmt: IfStmt):
        if self.is_truthy(self.evaluate(stmt.clause)):
            self.evaluate(stmt.then_branch)
        elif stmt.else_branch is not None:
            self.evaluate(stmt.else_branch)

    @evaluate.register
    def _evaluate_while_stmt(self, stmt: WhileStmt):
        while self.is_truthy(self.evaluate(stmt.condition)):
            self.evaluate(stmt.body)

    @evaluate.register
    def _evaluate_return(self, stmt: Return):
        if stmt.value is None:
            value = None
        elif isinstance(stmt.value, Call):
            # you have a tail call - trampoline it upwards
            value = self.tail_call(stmt.value)
        else:
            value = self.evaluate(stmt.value)
        raise LoxReturn(value)

    def tail_call(self, expr: Call) -> TailCall:
        function = self.evaluate(expr.callee)
        arguments = [self.evaluate(arg) for arg in expr.arguments]
        if not isinstance(function, LoxCallable):
            raise LoxRuntimeError(
                expr.paren, "Can only call functions, methods, and classes."
            )
        if len(arguments) != function.arity:
            raise LoxRuntimeError(
                expr.paren,
                f"Expected {function.arity} arguments but got {len(arguments)}.",
            )
        return TailCall(function, arguments)

    @evaluate.register
    def _evaluate_var(self, stmt: Var):
        if stmt.initializer is None:
            value = None
        else:
            value = self.evaluate(stmt.initializer)
        self.environment.define(stmt.name.lexeme, value)

    @evaluate.register
    def _evaluate_assign(self, expr: Assign):
        value = self.evaluate(expr.value)
        distance = self.locals.get(expr, None)
        if distance is not None:
            self.environment.assign_at(distance, expr.name, value)
        else:
            self.globals.assign(expr.name, value)
        return value

    def resolve(self, expr: Expr, depth: int):
        self.locals[expr] = depth

    def is_truthy(self, arg) -> bool:
        # In Lox, nil is falsey, everything else is truthy
        if arg is None:
            return False
        if isinstance(arg, bool):
            return arg
        return True

    def check_number_operands(self, operator: Token, *operands):
        if all(isinstance(operator, float) for operator in operands):
            return
        if len(operands) == 1:
            message = "Operator must be a number."
        else:
            message = "Operands must all be numbers."
        raise LoxRuntimeError(operator, message)

    def stringify(self, arg):
        if arg is None:
            return "nil"
        if arg is True:
            return "true"
        if arg is False:
            return "false"
        if isinstance(arg, float):
            result = str(arg)
            if result.endswith(".0"):
                result = result[:-2]
            return result
        return arg


# Class for designating tail calls
@dataclass
class TailCall:
    func: LoxCallable
    args: list

    def call(self, interpreter: Interpreter):
        return self.func.call(interpreter, self.args)
