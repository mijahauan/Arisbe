"""A hunt past tier A for the six Chapter 16 rules (not collected; run by hand).

Tier A stops at four elements, and both defects found on 2026-11-29 needed
more: a rearrangement that joined a line to a ligature outside a cut (six
elements) and a retraction refused for a loop under a cut (five). This walks
every graph of up to N elements over an identity-heavy vocabulary — ``=`` and
one unary relation, up to three generic lines and one constant, at most one
cut — and, for moving a branch, extending, retracting and rearranging a
ligature, splitting and merging, puts every candidate move through the suite's
three layers (engine against kernel, result against licensed form, meaning
against the evaluator) and evaluates every result the kernel licenses on its
own. It prints each disagreement and the counts.

    ARISBE_CERTIFY=observe uv run python tests/calculus_hunt_chapter16.py 5    # 757 graphs, under a minute
    ARISBE_CERTIFY=observe uv run python tests/calculus_hunt_chapter16.py 6    # 3,023 graphs, about four minutes

Run on 2026-11-29 after both fixes: no disagreement at 5 or at 6. Run at 6
with that day's kernel against the engine as it stood before them
(``src/ligature_manipulation_rules.py`` at ``718fe7b``) it reports both: 32
rearrangements UNSOUND, 322 whose result differs from the licensed one, and
304 retractions and rearrangements refused though lawful.
"""
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src"), str(HERE)]
from collections import Counter
from calculus_enum import Bounds, tier_a
from calculus_rules import moves
from calculus_apply import apply_move
from calculus_layers import LAYERS
from calculus_run import MODES, Record
from dau_kernel import legal
import kernel_semantics
from egif_generator_dau import generate_egif

N = int(sys.argv[1]) if len(sys.argv) > 1 else 5
bounds = Bounds(max_cuts=1, max_edges=3, max_generics=3, constants=("a",), max_constant_spots=1,
                max_elements=N, relations=(("=", 2), ("P", 1)))
RULES6 = ("MOVE_BRANCHES", "EXTEND_LIGATURE", "RETRACT_LIGATURE", "REARRANGE_LIGATURE",
          "SPLIT_VERTEX", "MERGE_VERTICES")
t0 = time.time()
graphs = tier_a(bounds).graphs
print(len(graphs), "graphs", round(time.time() - t0, 1), "s", flush=True)
sem = MODES["exhaustive"].sem
counts, shown = Counter(), Counter()
for gname, g in graphs:
    cache = {"_sem": sem}
    for rule in RULES6:
        for m in moves(rule, g, "A"):
            verdict, why = legal(g, m)
            out = apply_move(g, m)
            rec = Record("A", gname, g, m, f"{gname}|{rule}", out, verdict, why)
            for lname, check in LAYERS.items():
                label, detail = check(rec, cache)
                counts[f"{lname}:{label}"] += 1
                if detail is not None:
                    kind = f"{lname}:{rule}:{detail[:40]}"
                    shown[kind] += 1
                    if shown[kind] <= 2:
                        try: text = generate_egif(g)
                        except Exception as exc: text = f"<{exc}>"
                        print("DISAGREE", lname, rule, "|", text, "| sel", len(m.selection), "|", detail[:200], flush=True)
            if verdict is True:
                built, missing = kernel_semantics.forms(g, m)
                for reason in missing:
                    counts[f"kernel:{rule}:{reason}"] += 1
                for h in built:
                    r2 = Record("A", gname, g, m, "k", type(out)(True, h, ""), True, why)
                    label, detail = LAYERS["soundness"](r2, cache)
                    counts[f"kernel:{label}"] += 1
                    if detail is not None:
                        shown[f"kernel:{rule}"] += 1
                        if shown[f"kernel:{rule}"] <= 2:
                            print("KERNEL-UNSOUND", rule, "|", generate_egif(g), "|", detail[:200], flush=True)
print("disagreements:", dict(shown))
for k in sorted(counts):
    if not k.split(":")[1].startswith("not"):
        print(" ", k, counts[k])
print(round(time.time() - t0, 1), "s")
