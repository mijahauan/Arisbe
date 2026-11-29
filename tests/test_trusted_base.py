"""The trusted base is listed in one document with its line count
(calculus-conformance specification §8, criterion 3) — and the list is
generated, so this holds the document to the generator.

``docs/TRUSTED_BASE.md`` says what a reader has to trust to believe a
certificate. A figure there that nothing generates is a figure nobody is
keeping (CLAUDE.md, standing caution 8), so the tables come from
``tools/trusted_base.py``, which reads the kernel's imports, and this file
fails when the document and the tool disagree.
"""
import ast
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"

# Loaded by path: putting ``tools/`` on sys.path would let a tool shadow the
# ``src`` module of the same name for every test collected after this one.
_spec = importlib.util.spec_from_file_location("trusted_base", ROOT / "tools" / "trusted_base.py")
trusted_base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(trusted_base)

RULE_ENGINE = {
    "formal_transformation_rules", "rule_interaction", "ligature_manipulation_rules",
    "vertex_splitting_merging_rules", "proof_authoring", "derived_rules", "world_scroll",
    "calculus_certify", "subgraph_closure_validator",
}


def test_the_document_carries_the_tables_the_tool_generates():
    """Line counts, module lists and package versions on the page are today's."""
    assert trusted_base.in_document(trusted_base.DOCUMENT.read_text()) == trusted_base.tables()
    assert trusted_base.main(["--check"]) == 0


def test_the_kernel_s_ring_is_the_five_modules_the_kernel_test_pins():
    """``tests/test_dau_kernel.py`` pins what the kernel loads; the document
    must list that set and no other."""
    kernel_ring, _recheck = trusted_base.rings()
    assert kernel_ring == ["dau_kernel", "canonical_signature", "egi_core_dau", "egif_parser_dau",
                           "graph_isomorphism_engine", "hierarchical_index"]
    assert not set(kernel_ring) & RULE_ENGINE


def test_a_recheck_adds_three_modules_and_none_of_them_is_the_engine():
    _kernel, recheck_ring = trusted_base.rings()
    assert recheck_ring == ["act_classes", "certificate_record", "egi_io"]
    assert not set(recheck_ring) & RULE_ENGINE


def test_the_imports_left_unfollowed_are_legacy_record_s_alone():
    """``certificate_record`` reaches the engine in one function, which a
    re-check does not call. The tool leaves those imports out of the ring, and
    that is honest only while they stay inside ``legacy_record``."""
    left_out = trusted_base.NOT_FOLLOWED["certificate_record"]
    tree = ast.parse((SRC / "certificate_record.py").read_text())
    where = {}
    for func in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]:
        for node in ast.walk(func):
            names = set()
            if isinstance(node, ast.Import):
                names = {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = {node.module.split(".")[0]}
            for name in names & RULE_ENGINE:
                where.setdefault(name, set()).add(func.name)
    assert set(where) == left_out
    assert all(functions == {"legacy_record"} for functions in where.values()), where
    top, _inner, _outside = trusted_base.local_imports("certificate_record")
    assert not top & RULE_ENGINE


def test_every_module_listed_says_what_it_is_trusted_for():
    kernel_ring, recheck_ring = trusted_base.rings()
    assert set(kernel_ring + recheck_ring) == set(trusted_base.TRUSTED_FOR)


def test_lines_of_code_leave_out_blanks_comments_and_docstrings(tmp_path):
    source = tmp_path / "m.py"
    source.write_text('"""A module.\n\nTwo lines of prose.\n"""\n'
                      "import os  # a trailing comment still leaves a line of code\n"
                      "\n"
                      "# a comment\n"
                      "def f():\n"
                      '    """Says what f does."""\n'
                      "    return (os.sep,\n"
                      "            1)\n")
    assert trusted_base.count_lines(source) == (11, 4)


def test_the_comparison_bites_on_a_figure_changed_by_hand(tmp_path, capsys):
    """Its silence on the real document means something only if a doctored one fails."""
    text = trusted_base.DOCUMENT.read_text()
    generated = trusted_base.in_document(text)
    doctored = tmp_path / "TRUSTED_BASE.md"
    lines = generated.splitlines()
    row = next(i for i, line in enumerate(lines) if line.startswith("| `dau_kernel.py`"))
    cells = lines[row].split("|")
    cells[2] = " 1 "                                    # the kernel, one line long
    lines[row] = "|".join(cells)
    doctored.write_text(text.replace(generated, "\n".join(lines)))
    assert trusted_base.main(["--check", "--document", str(doctored)]) == 1
    assert "does not carry" in capsys.readouterr().out
