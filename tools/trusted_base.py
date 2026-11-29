"""The trusted base, generated (calculus-conformance directive, Phase 5; the
specification's section 8, criterion 3: "the trusted base is listed in one
document with its line count").

A certificate says the kernel checked a step. Believing it means trusting the
kernel and every module of this repository the kernel loads, and nothing else
here. This tool reads that set from the imports, counts its lines, and prints
the table ``docs/TRUSTED_BASE.md`` carries; ``--check`` fails when the table in
the document is not the one generated, so the figures there cannot drift from
the code (``tests/test_trusted_base.py`` runs the same comparison).

    uv run python tools/trusted_base.py            # print the tables
    uv run python tools/trusted_base.py --check    # exit 1 when the document differs
    uv run python tools/trusted_base.py --write    # rewrite the tables in the document

Two rings. The first is what a verdict rests on: the kernel and what it loads.
The second is what a re-check of a *stored* certificate adds: the module that
re-checks, the reader of stored graphs, and the table of act classes that
says which steps are asked.

Lines are counted two ways: every line of the file, and the lines that hold
code — not blank, not a comment, not part of a docstring.
"""
from __future__ import annotations

import argparse
import ast
import io
import sys
import tokenize
from pathlib import Path
from typing import Dict, List, Set, Tuple

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
DOCUMENT = ROOT / "docs" / "TRUSTED_BASE.md"
BEGIN, END = "<!-- trusted-base:generated:begin -->", "<!-- trusted-base:generated:end -->"

KERNEL = "dau_kernel"
# What re-checking a stored certificate adds to the kernel's ring. The loader
# that calls it (tomos_service.recheck_chain) is listed by function, below.
RECHECK = ("certificate_record", "egi_io", "act_classes")
# certificate_record.legacy_record is the one function there that reaches the
# engine: it replays a step recorded before certificates were. A re-check does
# not call it, and tests/test_certificate_record.py holds that.
NOT_FOLLOWED = {"certificate_record": {"calculus_certify", "derived_rules"}}

TRUSTED_FOR = {
    "dau_kernel": "Dau's rules as a judge of one step: may this rule be applied here, and "
                  "is this graph a result it licenses",
    "egi_core_dau": "the graph itself: what an EGI is (Def 12.1–12.7), refused at "
                    "construction when it is not one; the context order and polarity",
    "graph_isomorphism_engine": "`same_graph`, by which a result is held to a licensed one, "
                                "and the search for the original of a deiteration",
    "egif_parser_dau": "reading the EGIF an insertion names as its content (INS only)",
    "hierarchical_index": "the nesting levels every graph builds, which polarity is read from",
    "canonical_signature": "the colours the isomorphism search starts from",
    "certificate_record": "`recheck`: asking the kernel about each stored move on the stored "
                          "graphs, and that the moves join up (chain of custody)",
    "egi_io": "reading a stored graph back from JSON",
    "act_classes": "which recorded acts are inferences, and so which are asked",
}


def local_imports(module: str, src: Path = SRC) -> Tuple[Set[str], Set[str], Set[str]]:
    """What ``module`` imports: repository modules at module level, repository
    modules inside a function or class, and names from outside the repository."""
    local = {p.stem for p in src.glob("*.py")}
    tree = ast.parse((src / f"{module}.py").read_text())

    def named(node) -> Set[str]:
        if isinstance(node, ast.Import):
            return {a.name.split(".")[0] for a in node.names}
        if isinstance(node, ast.ImportFrom) and not node.level and node.module:
            return {node.module.split(".")[0]}
        return set()

    everywhere = set().union(*(named(n) for n in ast.walk(tree)))
    top: Set[str] = set()
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            top |= set().union(*(named(n) for n in ast.walk(node)))
    skipped = NOT_FOLLOWED.get(module, set())
    return top & local, ((everywhere - top) & local) - skipped, everywhere - local


def closure(roots, src: Path = SRC) -> Set[str]:
    """Every repository module reached from ``roots`` by an import, at module
    level or inside a function."""
    seen: Set[str] = set()
    stack = list(roots)
    while stack:
        module = stack.pop()
        if module in seen:
            continue
        seen.add(module)
        top, inner, _outside = local_imports(module, src)
        stack.extend(top | inner)
    return seen


def count_lines(path: Path) -> Tuple[int, int]:
    """(every line, lines of code). A line of code holds a token that is not a
    comment and does not belong to a docstring."""
    text = path.read_text()
    docstrings: Set[int] = set()
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = node.body
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
                    and isinstance(body[0].value.value, str):
                docstrings.update(range(body[0].lineno, body[0].end_lineno + 1))
    skip = {tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT,
            tokenize.ENCODING, tokenize.ENDMARKER}
    code: Set[int] = set()
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type not in skip:
            code.update(range(tok.start[0], tok.end[0] + 1))
    return len(text.splitlines()), len(code - docstrings)


def rings(src: Path = SRC) -> Tuple[List[str], List[str]]:
    kernel_ring = closure([KERNEL], src)
    recheck_ring = closure(RECHECK, src) - kernel_ring
    order = lambda names: sorted(names, key=lambda n: (n != KERNEL, n))  # noqa: E731
    return order(kernel_ring), order(recheck_ring)


def outside(modules, src: Path = SRC) -> Dict[str, List[str]]:
    """Each name from outside the repository, with the trusted modules that import it."""
    found: Dict[str, List[str]] = {}
    for module in modules:
        for name in sorted(local_imports(module, src)[2] - {"__future__"}):
            found.setdefault(name, []).append(module)
    return dict(sorted(found.items()))


def _stdlib(name: str) -> bool:
    return name in sys.stdlib_module_names


def _version(name: str) -> str:
    from importlib import metadata
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return "?"


def tables(src: Path = SRC) -> str:
    kernel_ring, recheck_ring = rings(src)
    lines: List[str] = []

    def ring(title: str, modules: List[str]) -> None:
        lines.append(f"**{title}**")
        lines.append("")
        lines.append("| Module | Lines | Lines of code | Trusted for |")
        lines.append("|---|---:|---:|---|")
        total = code = 0
        for module in modules:
            n, c = count_lines(src / f"{module}.py")
            total, code = total + n, code + c
            lines.append(f"| `{module}.py` | {n:,} | {c:,} | {TRUSTED_FOR[module]} |")
        lines.append(f"| **{len(modules)} modules** | **{total:,}** | **{code:,}** | |")
        lines.append("")

    ring("The kernel and what it loads", kernel_ring)
    ring("What re-checking a stored certificate adds", recheck_ring)
    names = outside(kernel_ring + recheck_ring, src)
    third = {n: users for n, users in names.items() if not _stdlib(n)}
    std = sorted(n for n in names if _stdlib(n))
    lines.append("**From outside the repository**")
    lines.append("")
    lines.append("| Package | Version measured | Imported by |")
    lines.append("|---|---|---|")
    for name, users in third.items():
        lines.append(f"| `{name}` | {_version(name)} | {', '.join(f'`{u}`' for u in users)} |")
    lines.append("")
    lines.append("Python's standard library, by module: " + ", ".join(f"`{n}`" for n in std) + ".")
    return "\n".join(lines)


def in_document(text: str) -> str:
    start, end = text.index(BEGIN) + len(BEGIN), text.index(END)
    return text[start:end].strip("\n")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--src", type=Path, default=SRC)
    parser.add_argument("--document", type=Path, default=DOCUMENT)
    args = parser.parse_args(argv)
    generated = tables(args.src)
    if args.write:
        text = args.document.read_text()
        start, end = text.index(BEGIN) + len(BEGIN), text.index(END)
        args.document.write_text(text[:start] + "\n" + generated + "\n" + text[end:])
        print(f"wrote the tables in {args.document}")
        return 0
    if args.check:
        if in_document(args.document.read_text()) != generated:
            print(f"{args.document} does not carry the tables this tool generates; "
                  f"run it with --write")
            return 1
        print("the document carries the generated tables")
        return 0
    print(generated)
    return 0


if __name__ == "__main__":
    sys.exit(main())
