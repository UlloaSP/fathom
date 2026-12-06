"""Solución de referencia de ast-parsing."""
from __future__ import annotations

from typing import Iterator

from clingo import ast
from clingo.ast import AST, ASTType, UnaryOperator


def parse(program: str) -> list[AST]:
    statements: list[AST] = []
    ast.parse_string(program, statements.append)
    return statements


def walk(node: AST) -> Iterator[AST]:
    """Recorre en preorden todos los nodos AST que cuelgan de `node`."""
    yield node
    for key in node.child_keys:
        child = getattr(node, key)
        if child is None:
            continue
        if isinstance(child, AST):
            yield from walk(child)
        else:  # ASTSequence
            for item in child:
                yield from walk(item)


def statement_types(program: str) -> list[str]:
    return [stm.ast_type.name for stm in parse(program)]


def occurrences(program: str, name: str) -> list[tuple[int, int]]:
    found = []
    for stm in parse(program):
        for node in walk(stm):
            if node.ast_type != ASTType.SymbolicAtom:
                continue
            term = node.symbol
            if term.ast_type == ASTType.Function and term.name == name:
                begin = term.location.begin
                found.append((begin.line, begin.column))
    return sorted(found)


def _term_signatures(term: AST, prefix: str = "") -> list[str]:
    if term.ast_type == ASTType.Function:
        return [f"{prefix}{term.name}/{len(term.arguments)}"]
    if term.ast_type == ASTType.UnaryOperation and term.operator_type == UnaryOperator.Minus:
        return _term_signatures(term.argument, "-")
    if term.ast_type == ASTType.Pool:
        return [s for alt in term.arguments for s in _term_signatures(alt, prefix)]
    return []


def _collect(node: AST, where: str, out: dict[str, set[str]]) -> None:
    if node.ast_type == ASTType.SymbolicAtom:
        out[where].update(_term_signatures(node.symbol))
        return
    if node.ast_type == ASTType.ConditionalLiteral and where == "head":
        _collect(node.literal, "head", out)
        for cond in node.condition:
            _collect(cond, "body", out)
        return
    for key in node.child_keys:
        child = getattr(node, key)
        if child is None:
            continue
        for item in ([child] if isinstance(child, AST) else child):
            _collect(item, where, out)


def signatures(program: str) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {"head": set(), "body": set()}
    for stm in parse(program):
        if stm.ast_type != ASTType.Rule:
            continue
        _collect(stm.head, "head", out)
        for lit in stm.body:
            _collect(lit, "body", out)
    return out


def rule_variables(program: str) -> list[list[str]]:
    result = []
    for stm in parse(program):
        if stm.ast_type != ASTType.Rule:
            continue
        names = {n.name for n in walk(stm) if n.ast_type == ASTType.Variable}
        names.discard("_")
        result.append(sorted(names))
    return result
