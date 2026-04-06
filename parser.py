#!/usr/bin/env python3
import os
from expr import *
from stmt import *
from token_type import TokenType, Token
from scanner import Scanner
from error_reporter import ErrorReporter


class Parser:
    def __init__(
        self, tokens: list[Token], error_reporter: ErrorReporter, in_repl: bool = False
    ) -> None:
        self.tokens = tokens
        self.error_reporter = error_reporter
        self.in_repl = in_repl
        self.current = 0

    def parse(self) -> list[Stmt | None]:
        statements = []

        while not self.at_end():
            statements.append(self.declaration())

        return statements

    def declaration(self) -> Stmt | None:
        try:
            if self.matches(TokenType.CLASS):
                return self.class_declaration()
            if self.matches(TokenType.FUN):
                return self.function("function")
            if self.matches(TokenType.VAR):
                return self.var_declaration()
            return self.statement()
        except ParseError as err:
            self.synchronize()

    def class_declaration(self) -> Class:
        name = self.consume(TokenType.IDENTIFIER, "Expect class name.")
        if self.matches(TokenType.LESS):
            self.consume(TokenType.IDENTIFIER, "Expect superclass name.")
            superclass = Variable(self.previous())
        else:
            superclass = None
        self.consume(TokenType.LEFT_BRACE, "Expect '{' before class body.")
        methods = []
        while self.peek().token_type != TokenType.RIGHT_BRACE and not self.at_end():
            methods.append(self.function("method"))
        self.consume(TokenType.RIGHT_BRACE, "Expect '}' after class body.")
        return Class(name, superclass, tuple(methods))

    def function(self, kind: str) -> Function:
        name = self.consume(TokenType.IDENTIFIER, f"Expect {kind} name.")
        self.consume(TokenType.LEFT_PAREN, f"Expect '(' after {kind} name.")
        parameters = []
        if self.peek().token_type != TokenType.RIGHT_PAREN:
            # do while loop
            while True:
                if len(parameters) >= 255:
                    self.error(
                        self.peek(), "Can't have more than 255 parameters! (bruh)"
                    )
                parameters.append(
                    self.consume(TokenType.IDENTIFIER, "Expect parameter name.")
                )
                if not self.matches(TokenType.COMMA):
                    break
        self.consume(TokenType.RIGHT_PAREN, "Expect ')' after parameters.")
        self.consume(TokenType.LEFT_BRACE, "Expect '{' before " + kind + " body.")
        body = self.block()
        return Function(name, parameters, body)

    def var_declaration(self) -> Var:
        name = self.consume(TokenType.IDENTIFIER, "Expected variable name.")

        initializer = None
        if self.matches(TokenType.EQUAL):
            initializer = self.expression()

        self.consume(TokenType.SEMICOLON, "Expected ';' after variable declaration.")
        return Var(name, initializer)

    def statement(self) -> Stmt:
        if self.matches(TokenType.PRINT):
            return self.print_statement()
        if self.matches(TokenType.LEFT_BRACE):
            return Block(self.block())
        if self.matches(TokenType.IF):
            return self.if_statement()
        if self.matches(TokenType.WHILE):
            return self.while_statement()
        if self.matches(TokenType.FOR):
            return self.for_statement()
        if self.matches(TokenType.RETURN):
            return self.return_statement()
        if self.matches(TokenType.IMPORT):
            return self.import_statement()
        if self.matches(TokenType.ERROR):
            return self.error_statement()
        return self.expression_statement()

    def print_statement(self) -> PrintStmt:
        value = self.expression()
        self.consume(TokenType.SEMICOLON, "Expected ';' after expression")
        return PrintStmt(value)

    def block(self) -> tuple[Stmt, ...]:
        statements = []
        while self.peek().token_type != TokenType.RIGHT_BRACE and not self.at_end():
            statements.append(self.declaration())
        self.consume(TokenType.RIGHT_BRACE, "Expect '}' after block.")
        return tuple(statements)

    def expression_statement(self) -> ExpressionStmt | PrintStmt:
        value = self.expression()
        if not self.in_repl:
            # In a file every line must end with a ;
            self.consume(TokenType.SEMICOLON, "Expected ';' after expression.")
            return ExpressionStmt(value)
        if self.matches(TokenType.SEMICOLON):
            # In REPL semicolon supresses output
            return ExpressionStmt(value)
        # Otherwise in REPL print the value of a bare expression
        return PrintStmt(value)

    def if_statement(self) -> IfStmt:
        self.consume(TokenType.LEFT_PAREN, "Expected '(' after if.")
        clause = self.expression()
        self.consume(TokenType.RIGHT_PAREN, "Expected ')' after clause.")
        then_branch = self.statement()
        if self.matches(TokenType.ELSE):
            else_branch = self.statement()
        else:
            else_branch = None
        return IfStmt(clause, then_branch, else_branch)

    def while_statement(self) -> WhileStmt:
        self.consume(TokenType.LEFT_PAREN, "Expected '(' after while.")
        condition = self.expression()
        self.consume(TokenType.RIGHT_PAREN, "Expected ')' after condition.")
        body = self.statement()
        return WhileStmt(condition, body)

    def for_statement(self) -> Stmt:
        self.consume(TokenType.LEFT_PAREN, "Expected '(' after while.")
        # initializer
        if self.matches(TokenType.SEMICOLON):
            initializer = None
        elif self.matches(TokenType.VAR):
            initializer = self.var_declaration()
        else:
            initializer = self.expression_statement()
        # condition
        if self.peek().token_type == TokenType.SEMICOLON:
            condition = None
        else:
            condition = self.expression()
        self.consume(TokenType.SEMICOLON, "Expected ';' after loop condition.")
        # increment
        if self.peek().token_type == TokenType.RIGHT_PAREN:
            increment = None
        else:
            increment = self.expression()
        self.consume(TokenType.RIGHT_PAREN, "Expected ')' after for loop clauses.")
        # body
        body = self.statement()

        # de-sugar
        if increment is not None:
            body = Block((body, ExpressionStmt(increment)))
        if condition is None:
            condition = Literal(True)
        body = WhileStmt(condition, body)
        if initializer is not None:
            body = Block((initializer, body))
        return body

    def return_statement(self) -> Return:
        keyword = self.previous()
        if self.matches(TokenType.SEMICOLON):
            value = None
        else:
            value = self.expression()
            self.consume(TokenType.SEMICOLON, "Expected ';' after return value.")
        return Return(keyword, value)

    def import_statement(self):
        path = self.consume(TokenType.STRING, "Expected literal string after import.")
        self.consume(TokenType.SEMICOLON, "Expected ';' after import statement.")
        # open file at given path
        try:
            current_path = os.path.dirname(__file__)
            file_path = os.path.relpath(path.literal, current_path)
            with open(file_path, "r") as f:
                contents = f.read()
        except:
            self.error_reporter.parse_error(path, "Could not read from given path.")
        # scan contents (ignoring EOF in other file)
        scanner = Scanner(contents, self.error_reporter)
        new_tokens = scanner.scan_tokens(ignore_eof=True)
        # add new tokens into current tokens to be parsed
        for new_token in reversed(new_tokens):
            self.tokens.insert(self.current, new_token)

    def error_statement(self) -> ErrorStmt:
        keyword = self.previous()
        message = self.expression()
        self.consume(TokenType.SEMICOLON, "Expected ';' after error statement.")
        return ErrorStmt(keyword, message)

    def expression(self) -> Expr:
        return self.assignment()

    def assignment(self) -> Expr:
        # left hand side - the value (r-value)
        expr = self.or_expr()

        # if there is an =, get the rhs value
        if self.matches(TokenType.EQUAL):
            equals = self.previous()
            # right hand side - may be another assignment
            value = self.assignment()

            # get the name (l-value) of the lhs variable
            if isinstance(expr, Variable):
                name = expr.name
                return Assign(name, value)
            elif isinstance(expr, Get):
                return Set(expr.obj, expr.name, value)

            # error if lhs is not a variable
            self.error(equals, "Invalid assignment target.")

        # if there is no =, just return the value of expr
        return expr

    def or_expr(self) -> Expr:
        expr = self.and_expr()

        while self.matches(TokenType.OR):
            operator = self.previous()
            right = self.and_expr()
            expr = Logical(expr, operator, right)

        return expr

    def and_expr(self) -> Expr:
        expr = self.equality()

        while self.matches(TokenType.AND):
            operator = self.previous()
            right = self.equality()
            expr = Logical(expr, operator, right)

        return expr

    def equality(self) -> Expr:
        expr = self.comparison()

        while self.matches(TokenType.EQUAL_EQUAL, TokenType.BANG_EQUAL):
            operator = self.previous()
            right = self.comparison()
            expr = Binary(expr, operator, right)

        return expr

    def comparison(self) -> Expr:
        expr = self.term()

        while self.matches(
            TokenType.LESS_EQUAL,
            TokenType.LESS,
            TokenType.GREATER_EQUAL,
            TokenType.GREATER,
        ):
            operator = self.previous()
            right = self.term()
            expr = Binary(expr, operator, right)

        return expr

    def term(self) -> Expr:
        expr = self.factor()

        while self.matches(TokenType.PLUS, TokenType.MINUS):
            operator = self.previous()
            right = self.factor()
            expr = Binary(expr, operator, right)

        return expr

    def factor(self) -> Expr:
        expr = self.power()

        while self.matches(TokenType.STAR, TokenType.SLASH):
            operator = self.previous()
            right = self.power()
            expr = Binary(expr, operator, right)

        return expr

    def power(self) -> Expr:
        expr = self.unary()

        while self.matches(TokenType.CARROT):
            operator = self.previous()
            right = self.unary()
            expr = Binary(expr, operator, right)

        return expr

    def unary(self) -> Expr:
        if self.matches(TokenType.BANG, TokenType.MINUS):
            operator = self.previous()
            right = self.unary()
            return Unary(operator, right)

        return self.call()

    def call(self) -> Expr:
        expr = self.primary()
        while True:
            if self.matches(TokenType.LEFT_PAREN):
                expr = self.finish_call(expr)
            elif self.matches(TokenType.DOT):
                name = self.consume(
                    TokenType.IDENTIFIER, "Expect property name after '.'."
                )
                expr = Get(expr, name)
            else:
                break
        return expr

    def finish_call(self, callee: Expr) -> Call:
        arguments = []
        if self.peek().token_type != TokenType.RIGHT_PAREN:
            # Do while loop
            while True:
                if len(arguments) >= 255:
                    self.error(
                        self.peek(), "Can't have more than 255 arguments! (bruh)"
                    )
                arguments.append(self.expression())
                if not self.matches(TokenType.COMMA):
                    break
        arguments = tuple(arguments)
        paren = self.consume(TokenType.RIGHT_PAREN, "Expect ')' after arguments.")
        return Call(callee, paren, arguments)

    def primary(self) -> Expr:
        if self.matches(TokenType.FALSE):
            return Literal(False)
        if self.matches(TokenType.TRUE):
            return Literal(True)
        if self.matches(TokenType.NIL):
            return Literal(None)
        if self.matches(TokenType.NUMBER, TokenType.STRING):
            return Literal(self.previous().literal)
        if self.matches(TokenType.SUPER):
            keyword = self.previous()
            self.consume(TokenType.DOT, "Expect '.' after 'super'.")
            method = self.consume(
                TokenType.IDENTIFIER, "Expect superclass method name."
            )
            return Super(keyword, method)
        if self.matches(TokenType.THIS):
            return This(self.previous())
        if self.matches(TokenType.IDENTIFIER):
            return Variable(self.previous())
        if self.matches(TokenType.LEFT_PAREN):
            expr = self.expression()
            self.consume(TokenType.RIGHT_PAREN, "Expected ')' after expression.")
            return Grouping(expr)

        raise self.error(self.peek(), "Expected expression.")

    def peek(self) -> Token:
        return self.tokens[self.current]

    def matches(self, *token_types: TokenType) -> bool:
        if self.at_end():
            return False
        if self.peek().token_type in token_types:
            self.advance()
            return True
        return False

    def at_end(self) -> bool:
        return self.peek().token_type == TokenType.EOF

    def advance(self) -> Token:
        out = self.peek()
        if not self.at_end():
            self.current += 1
        return out

    def previous(self) -> Token:
        return self.tokens[self.current - 1]

    def consume(self, token_type: TokenType, message: str) -> Token:
        if self.matches(token_type):
            return self.previous()

        raise self.error(self.peek(), message)

    def error(self, token: Token, message: str) -> ParseError:
        self.error_reporter.parse_error(token, message)
        return ParseError()

    def synchronize(self):
        self.advance()

        while not self.at_end():
            if self.previous().token_type == TokenType.EOF:
                return
            if self.peek().token_type in (
                TokenType.CLASS,
                TokenType.FUN,
                TokenType.VAR,
                TokenType.FOR,
                TokenType.IF,
                TokenType.WHILE,
                TokenType.PRINT,
                TokenType.RETURN,
            ):
                return
            self.advance()


class ParseError(Exception):
    pass
