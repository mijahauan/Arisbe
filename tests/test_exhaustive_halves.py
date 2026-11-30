"""The exhaustive mode in two halves, and the extent file two processes may write.

``-m exhaustive`` is the calculus suite at full extent, in one process. Since
2026-11-30 (the author's instruction, "Split the exhaustive mode") it is also two
halves that share nothing and may run side by side:

  ``-m exhaustive_engine``   the engine's enumeration and the layers read from it
  ``-m exhaustive_kernel``   the kernel-only walk, the engine left out

A test marked ``exhaustive`` and in neither half would run under ``-m exhaustive``
and go quiet when the halves are run instead, so the partition is held here — by
what pytest selects, not by what the files appear to say. And two processes that
re-pin (``CALCULUS_EXTENT_WRITE=1``) write one JSON file, so the writer is held
too: no key lost, and no reader shown half a file.
"""
import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import calculus_ledger

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def _selected(marker_expression):
    """The test ids pytest selects under ``-m <expression>``, from a real collection."""
    out = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/", "--collect-only", "-q",
         "-p", "no:cacheprovider", "-m", marker_expression],
        cwd=ROOT, capture_output=True, text=True)
    ids = {line.strip() for line in out.stdout.splitlines() if "::" in line}
    assert ids or "deselected" in out.stdout, f"collection did not happen:\n{out.stdout[-800:]}\n{out.stderr[-800:]}"
    return ids


def test_the_two_halves_are_the_whole_and_share_no_test():
    whole = _selected("exhaustive")
    engine = _selected("exhaustive_engine")
    kernel = _selected("exhaustive_kernel")
    assert engine and kernel, "a half selects nothing"
    assert not (engine & kernel), f"in both halves: {sorted(engine & kernel)}"
    assert engine | kernel == whole, (
        f"exhaustive but in neither half: {sorted(whole - engine - kernel)}; "
        f"in a half but not exhaustive: {sorted((engine | kernel) - whole)}")


def test_the_kernel_half_is_the_kernel_only_walk():
    files = {test_id.split("::")[0] for test_id in _selected("exhaustive_kernel")}
    assert files == {"tests/test_kernel_semantics.py"}, files
    assert "tests/test_kernel_semantics.py" not in {
        test_id.split("::")[0] for test_id in _selected("exhaustive_engine")}


def test_the_default_run_still_selects_neither_half():
    default = _selected("not exhaustive")
    assert not (default & _selected("exhaustive"))


def test_both_half_markers_are_registered():
    text = (ROOT / "pyproject.toml").read_text()
    assert '"exhaustive_engine:' in text and '"exhaustive_kernel:' in text


_WRITER = textwrap.dedent("""
    import os, sys
    from pathlib import Path
    sys.path[:0] = [{tests!r}, {src!r}]
    import calculus_ledger
    calculus_ledger.EXTENT = Path(sys.argv[1])
    os.environ["CALCULUS_EXTENT_WRITE"] = "1"
    who, n = sys.argv[2], int(sys.argv[3])
    for i in range(n):
        calculus_ledger.assert_extent(f"{{who}}:{{i}}", {{"filler": list(range(400)), "i": i}})
""")

_READER = textwrap.dedent("""
    import json, sys, time
    from pathlib import Path
    path, stop = Path(sys.argv[1]), Path(sys.argv[2])
    bad = 0
    while not stop.exists():
        try:
            json.loads(path.read_text())
        except ValueError:
            bad += 1
    print(bad)
""")


def test_two_processes_writing_extents_lose_no_key_and_show_no_half_file(tmp_path):
    extent = tmp_path / "calculus_extent.json"
    extent.write_text(json.dumps({"kept": {"from": "before"}}) + "\n")
    stop = tmp_path / "stop"
    writer = _WRITER.format(tests=str(HERE), src=str(ROOT / "src"))
    writers, each = 4, 60
    reader = subprocess.Popen([sys.executable, "-c", _READER, str(extent), str(stop)],
                              stdout=subprocess.PIPE, text=True)
    procs = [subprocess.Popen([sys.executable, "-c", writer, str(extent), f"w{w}", str(each)])
             for w in range(writers)]
    for proc in procs:
        assert proc.wait(timeout=120) == 0
    stop.write_text("")
    half_files, _ = reader.communicate(timeout=30)
    pins = json.loads(extent.read_text())
    missing = [f"w{w}:{i}" for w in range(writers) for i in range(each) if f"w{w}:{i}" not in pins]
    assert not missing, f"{len(missing)} of {writers * each} keys lost, e.g. {missing[:5]}"
    assert pins["kept"] == {"from": "before"}
    assert int(half_files) == 0, f"a reader was shown a half-written file {half_files.strip()} time(s)"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["calculus_extent.json", "stop"], \
        "the writer left something beside the file"


def test_a_pin_written_is_the_pin_read_back(tmp_path, monkeypatch):
    extent = tmp_path / "calculus_extent.json"
    extent.write_text("{}\n")
    monkeypatch.setattr(calculus_ledger, "EXTENT", extent)
    monkeypatch.setenv("CALCULUS_EXTENT_WRITE", "1")
    calculus_ledger.assert_extent("b:key", {"n": 2})
    calculus_ledger.assert_extent("a:key", {"n": 1})
    assert extent.read_text() == json.dumps({"a:key": {"n": 1}, "b:key": {"n": 2}}, indent=1, sort_keys=True) + "\n"
    monkeypatch.delenv("CALCULUS_EXTENT_WRITE")
    calculus_ledger.assert_extent("a:key", {"n": 1})
