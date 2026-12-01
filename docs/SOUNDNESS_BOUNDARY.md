# The Soundness Boundary — proven vs. certified vs. tested vs. attested vs. argued

> A logician or evaluator asks first not "does it work?" but *"on what
> does each guarantee rest?"* This page draws the line explicitly. Some claims
> stand **proven** (by Dau, on paper), some **certified** (a kernel that shares no
> code with the rule engine checks each step as it happens, and again when the
> record is read back), some **machine-verified** (a test that fails if the claim
> is false), some **attested at runtime** (checked at every boundary event, not just
> in CI), and some **argued** (careful prose, not machine-checked). It disposes gap
> **G8** of [STORM_DOCS_AUDIT.md](STORM_DOCS_AUDIT.md).
>
> **Rewritten 2026-11-28** at the close of the calculus-conformance arc
> ([specification](superpowers/specs/2026-11-25-calculus-conformance.md)). Every row
> about the calculus now names the test, the pinned file or the certificate it rests
> on. Three rows that named none were withdrawn, and the last section but one says
> which.

The whole project turns on one distinction. **Arisbe attests *correspondence*,
not *truth*.** A graph that passes the correspondence check (§3.3 of
[LINEAR_GRAPHICAL_CORRESPONDENCE](LINEAR_GRAPHICAL_CORRESPONDENCE.md)) says "this picture and this
proposition denote the same mathematical object," and says *nothing* about whether that
proposition holds true. A proposition earns truth separately, through the Agon
(testing) or a warranting chain. Keep that in view while reading the table. The guarantees below
concern *formation and lawful transformation*, not correctness of content.

## The five tiers

| Tier | What it means | If it's wrong… |
|---|---|---|
| **Proven** | A theorem of Frithjof Dau's *Mathematical Logic with Diagrams*, proved there on paper. Arisbe proves nothing; it holds its steps to the rules the theorem covers. | The book is wrong, or Arisbe's reading of a rule differs from the book's — which the next tier exists to catch, and a mechanization would settle. |
| **Certified** | A step checked by the kernel (`src/dau_kernel.py`) when it is made — may Dau's rule be applied here, and is this the result it licenses — with the verdict stored beside the step and checked again when the record is read. The kernel imports no engine code. | The step raises `CalculusViolation` and the caller gets no graph; a stored record the kernel rejects raises `CertificateRejected` on load. |
| **Machine-verified** | A property checked by a test that fails when the property fails. | A red test. |
| **Attested at runtime** | Checked at every boundary event in production, not only in CI — refused, not merely logged. | A `CorrespondenceViolation` / `Regime3Violation` raised at the save/load/apply boundary; the write aborts. |
| **Argued** | Established by careful prose and worked examples, not by a machine check. | A reader disagrees. The claim stands open to examination, and the docs invite it. |

A test examines; it does not prove. "Machine-verified" below always means *on the cases the
test reaches*, and each row says which.

## The matrix — the calculus

The figures of the full enumeration below were measured on 2026-11-30/12-01, on the tree this
page describes — the one that reads a merge by its edge (R27) — in one pass run as its two
halves, and are pinned in `tests/calculus_extent.json`. Against the tree before it, which two
passes measured and agreed on key for key, nothing moved but 147 merges that ran against their
edge and are refused now. The default run is pinned on the same tree (19,659 applied moves,
none rejected — `test_calculus_certify.py`).

| Claim | Tier | Rests on | Where |
|---|---|---|---|
| **Dau's Beta calculus is sound**: what the rules derive from a graph, the graph entails | **Proven**, by Dau | Theorem 17.4 (Soundness of the Beta-Calculus); with constants, Theorem 24.11 | Dau, Ch. 17 and Ch. 24. No part of the proof is mechanized here |
| **Every inferential step Arisbe performs is one of Dau's rules or a recorded sequence of them** | **Certified** | One door to the rule engine; the kernel builds the result Dau's rule licenses, compares the graph that comes back with it, and the door raises on a rejection. Every rule the kernel judges is held to a built result since 2026-11-29 (`test_kernel_builds_ligature_results.py`); for six rules of Chapter 16 it was held to counts until then — see *Corrected 2026-11-29* | `calculus_certify.py` → `test_calculus_certify.py`; that no production call reaches the engine by another road → `test_certify_paths.py` |
| **A stored history's certificates hold of its stored graphs** | **Certified**, on load | `certificate_record.recheck` asks the kernel about each stored move; the re-check reaches no engine code | `test_certificate_record.py`, `test_chain_certificates.py`. In the corpus: 62 primitive steps, 10 derived and 34 neutral acts certified, 40 ampliative or extension steps outside the claim (`test_what_vouches_for_each_step_the_corpus_records`) |
| **The kernel consults no engine code** | **Machine-verified** | Its imports read at every depth; the five modules it loads pinned | `test_dau_kernel.py`; listed with line counts in [TRUSTED_BASE](TRUSTED_BASE.md) |
| **The engine applies no move Dau forbids and refuses none he allows** — on every candidate move the calculus suite reaches | **Machine-verified**, by enumeration | Every graph of up to four elements over a small fixed vocabulary, no two isomorphic (2,382), the corpus as used (133 graphs) and thirteen stress graphs: 952,827 candidate moves, 220,718 applied and lawful, 715,397 refused and unlawful, 16,712 on Arisbe's quotation apparatus or past a search budget and not judged, **none applied and unlawful, none refused and lawful**. The ledger of known departures holds no entry | `tests/calculus_ledger.json`, `tests/calculus_extent.json` → `test_calculus_refusal.py` (`-m exhaustive`) |
| **Each applied move yields the graph Dau's rule licenses, and that graph is an EGI** | **Machine-verified**, same enumeration | The result compared with the kernel's licensed form, up to isomorphism, for every rule the kernel judges | `test_calculus_structure.py` |
| **Each applied move keeps meaning in Dau's direction** — erasure and insertion one way, every other rule both ways | **Machine-verified**, over finite structures | An evaluator written from Dau's semantics, apart from the engine: of 221,082 applied moves, 113,792 checked on every structure of one to three elements, 104,795 on a seeded sample of them, 2,495 on graphs too large to evaluate and not checked | `tests/tarski.py` (validated by `test_tarski.py`) → `test_calculus_soundness.py` |
| **Each result the kernel licenses keeps meaning in Dau's direction** — the kernel walked alone, the engine left out | **Machine-verified**, over finite structures | For every move the kernel calls legal, each licensed result built by the kernel's own constructors and evaluated by the same evaluator: over the full enumeration 302,868 results — 153,897 on every structure of one to three elements, 146,430 by sample, 2,541 too large to evaluate — and in the default run 25,471 (16,858 on every structure of one and two elements, 5,825 by sample, 2,788 too large); none fails. Extension and rearrangement license unbounded families and are walked by a catalogue of shapes | `tests/kernel_semantics.py` → `test_kernel_semantics.py` |
| **A graph that is not an EGI cannot be built** — an edge outside its vertices' contexts (Def 12.5), one name at two arities (Def 12.6) | **Machine-verified** | The data model raises at construction | `test_calculus_legal.py::test_a_non_egi_source_cannot_be_built`, `test_alphabet_derivation.py`, `test_parsers_place_vertices_before_edges.py` |
| **Deiteration erases only a copy** — what one iteration could have inserted | **Machine-verified** | Hand-built look-alikes refused; the form that shares a line with its original performed only as a recorded sequence | `test_calculus_it_minus_controls.py`, `test_deiteration_of_a_joined_copy.py` |
| **An EGI translates faithfully to first-order logic** (one way, EGI → FOL) | **Machine-verified** | The translation compared with its source by Z3 | `egi_to_fol.py` → `test_egi_to_fol.py` (skipped where Z3 is absent) |

## The matrix — correspondence, the linear forms, the semantic game

| Claim | Tier | Rests on | Where |
|---|---|---|---|
| **The linear forms round-trip** (EGIF, CGIF, CLIF) | **Machine-verified**, corpus-wide | Of 147 round trips, 144 hold by `same_graph` and 3 by stable re-emission, which is weaker; nine more are refused as the second-order limit | the parser/generator pairs → `test_tomos_parsing.py` |
| **The drawing reads back to the same EGI** | **Machine-verified**, corpus-wide + human geometry | `read(render(egi)) == egi`, both layout engines | `eg_reader.py` → `test_eg_reader.py` |
| **Picture and proposition denote the same object** (§3.3, the central invariant) | **Attested at runtime** | `attest_correspondence` at every point that generates a drawing and at the three that serve a stored one. One exception: the collapsed overview attests the collapsed quotient (`attest_overview`), which is the right check for that view and is not the full one | `correspondence_attestation.py` → `test_correspondence_attestation.py`, `test_layout_service_attestation.py`, `test_overview_routes.py` |
| **What a rule produces can be drawn and read back** | **Machine-verified**, per rule | Each rule's results laid out, attested and read back from the drawing | the conformance arc's worked-case files, e.g. `test_edge_insertion.py`, `test_deiteration_of_a_joined_copy.py`; across the corpus for all six rules wherever a site exists, in `test_correspondence_invariant.py` — which for deiteration is one corpus graph |
| **Presentation edits never change meaning** (regime 3) | **Attested at runtime** | `Regime3Violation` raised on any boundary crossing | `presentation_ops.py` → `test_presentation_ops.py` |
| **Attestation does not depend on label placement luck** | **Machine-verified**, on the case that found it | Global, sibling-aware, id-independent label placement shared by renderer and attest (a run-5 finding, F1⁵) | `test_correspondence_attestation.py::test_long_adjacent_constants_attest_without_occlusion` |
| **The peel is sound open-world** (three-valued Kleene) | **Machine-verified** | UNKNOWN is an abstention, never a false guess | `semantic_game.py` → `test_semantic_game.py`; against the independent evaluator on every small graph → `test_calculus_differential.py` |
| **Materialization computes the least Herbrand model** (Horn fragment) | **Machine-verified** | Semi-naive fixpoint; non-Horn shapes skipped and reported | `model_materialization.py` → `test_model_materialization.py` |
| **A membrane never fabricates warrant** | **Argued** + partly machine-verified | Correspondence-not-truth: a resolved market/theory is low-warrant; the world's outcome is *data*, the calculus still decides | `resolving_membrane.py`, `MANIFEST_AND_MEANING.md`; `test_resolving_membrane.py` |
| **Fidelity to Peirce's intent** (three departures, with amendment) | **Argued** | Reasoned defense + adversarial self-examination | [FIDELITY_AND_DEPARTURES](FIDELITY_AND_DEPARTURES.md), [ADVERSARIAL_EXAMINATION](ADVERSARIAL_EXAMINATION.md) |
| **Modality needs no Gamma** | **Argued** + demonstrated | The diachronic DAG *is* the Kripke frame; ◇/□ read off trajectories | [MODALITY_WITHOUT_GAMMA](MODALITY_WITHOUT_GAMMA.md), [GAMMA_DEMONSTRATIONS](GAMMA_DEMONSTRATIONS.md) |

## The soundness claim, stated once

Between any two ampliative acts, the inferential steps of a certified history form a
derivation in Dau's calculus, each step checked by the kernel. By Dau's Theorem 17.4 the
later graph follows from the earlier.

The claim holds whatever the rule engine, the interaction protocol, the layout and the
interface do: a defect there yields a step the kernel rejects, for every rule the kernel
judges. It rests on one condition, that the kernel reads Dau's rules as Dau wrote them. Tests examine that condition — the rows
above — and the author ruled each place where Dau's text admits two readings
([specification](superpowers/specs/2026-11-25-calculus-conformance.md) §7). Nothing proves it.
[TRUSTED_BASE](TRUSTED_BASE.md) lists exactly what a reader must trust.

## What the tiers deliberately do **not** claim

- **Not truth.** §3.3 green ≠ "true." It means well-formed and faithfully drawn.
  (See [MANIFEST_AND_MEANING](MANIFEST_AND_MEANING.md): the blank sheet is the
  only unconditioned truth; everything else is posited at low warrant until it
  withstands the Agon.)
- **Not that the choices are right.** Admitting a fact, retracting one, proposing a law: these
  are ampliative acts. They carry no certificate, and the soundness claim runs *between* them.
- **Not completeness of the model-checker.** The peel does *model-checking*, not
  inference. It decides truth-in-a-supplied-model, not validity. Validity over a
  theory needs a separate, narrower tool (`theory_query.entails`, sound + Horn-complete).
- **Not the web tier.** Auth, concurrency, and multi-tenancy stay out of scope by
  design — see [DEPLOYMENT_AND_MULTIUSER](DEPLOYMENT_AND_MULTIUSER.md).

## Withdrawn from this table (2026-11-28)

Each of these stood here as **machine-verified**. None names a test that can fail.

- **"Syntactic equivalence is decided correctly"** (Dau Ch. 20). The checker exists
  (`syntactic_equivalence_checker.py`). All nine tests of
  `test_chapter20_syntactic_equivalence.py` are listed in `tests/admission_ledger.json` as
  unable to fail.
- **"Semantic validation agrees with an SMT solver."** `z3_semantic_validator.py` and
  `chapter17_soundness_evaluation.py` exist; no test imports the first, and no production path
  calls either (`test_certify_paths.py::test_every_exemption_is_still_needed_and_still_true`). (Of the 24 tests in the one file that exercises the second, eight are ledgered
  as unable to fail.) What checks meaning is the row above that names `tests/tarski.py`.
- **"EG ↔ FOL are inter-translatable (Φ/Ψ)", both ways.** Dau proves it (Ch. 18). No test
  reaches `chapter18_fopl_translation.py`. The one-way bridge that is tested has its own row.

## Corrected 2026-11-29

Until that day this page's second row carried a caveat: for six rules of Dau's Chapter 16 —
moving a branch, extending, retracting and rearranging a ligature, splitting and merging a
vertex — the kernel built no result, and accepted a step whose counts of vertices and identity
edges came out right. Closing that found a step it had certified and should not have.

On `*x *y *u (= x y) ~[ (= x u) ]`, rearranging the ligature {x, y}, the engine joined `u` to
the ligature on the sheet, where the graph had said `x = u` only under the cut. The source
holds on a structure of two elements; the result holds on none. The kernel accepted the step.
The shape has six elements, the enumeration of small graphs stops at four, and neither the
corpus nor the stress graphs held it — so every figure in the rows above was true as measured
and none of them reached it.

The kernel now builds the licensed result of every rule it judges and rejects that step; the
engine rearranges the ligature named and no more; the shape stands in the stress tier
(`test_calculus_enum.py`), and the step is reproduced by hand in
`test_kernel_builds_ligature_results.py`. Looking past the bound on purpose then found a
lawful move the engine refused — a ligature beside a loop under a cut could be neither
retracted nor rearranged — fixed the same day and held in the same two files. A walk of every
identity-heavy graph of up to six elements, 3,023 of them, reports neither now
(`tests/calculus_hunt_chapter16.py`, run by hand and not part of the suite). No recorded history in the corpus held such a
step: its stored certificates name no rearrangement, extension, retraction or branch move, and
the splits and merges they do name re-check under the built results
(`test_chain_certificates.py`).

**And the kernel's comparison could stand without answering.** The second row says the kernel
compares the engine's graph with the result it built. Until the same day it compared one way,
by a search for an isomorphism (VF2), and on a model graph with eight empty cuts that nothing
tells apart the search did not finish in about one process in five — on two graphs that were
the same graph. Which process depended on freshly minted ids. No verdict was wrong; a step
simply went unjudged for as long as one waited, and a full run of the suite stood two hours in
it. The kernel now reads the names first: it checks, against the definition of an isomorphism,
the map that keeps every name the two graphs share, and asks the search only when that map
does not settle it (`test_kernel_same_graph_by_names.py`;
[specification](superpowers/specs/2026-11-25-calculus-conformance.md) §3.3p). The default
enumeration's figures did not move.

## What is still incomplete

- **The kernel's reading of Dau is examined, not proven.** A mechanization of Dau's
  definitions, semantics and soundness theorem, with a checker proved correct against them,
  would turn the one condition into a theorem. None exists.
- **Two rules license a family the kernel cannot list.** An extension may add any connected
  network of fresh vertices and identity edges (Lemma 16.2), a rearrangement any connected
  ligature (Def 16.4). For these the kernel reads which member was made off the result, holds
  it to the lemma's conditions, builds it and compares. The kernel-only walk evaluates a
  catalogue of such members, not all of them.
- **A search can still stand.** Where the names two graphs share do not settle whether they
  are one graph — a result built apart from its source, more interchangeable fresh elements
  than are paired by hand, and every result the kernel is about to reject — the kernel
  searches, and a search over interchangeable elements may not finish. The engine's own
  searches are as they were. Nothing bounds them.
- **Five readings were taken in building the Chapter 16 results**, each on the strict side:
  which way a split's link runs, which identity edges a named ligature holds, that a
  rearrangement keeps each name as often as it stood, which vertex a retraction keeps, and
  that one application moves one hook. The author confirmed all five on 2026-11-30 (R26;
  [specification](superpowers/specs/2026-11-25-calculus-conformance.md) §3.3n). They remain
  readings: the third is stricter than Dau's "set of its labels" and refuses some
  rearrangements he allows.
- **The book was read in an earlier version until 2026-11-29.** Every citation here, in the
  kernel and in the tests is to Dau's version of 23 January 2008, the one on his own site
  (`docs/references/Dau_Mathematical_Logic_with_Diagrams.pdf`). The code was written to the
  version of 13 September 2006 (kept beside it), whose pages run about two later. The two were
  compared word by word over the passages the kernel implements
  ([specification](superpowers/specs/2026-11-25-calculus-conformance.md) §3.3o). They differ
  in substance at one place: the identity edge iteration adds between a copy and a vertex
  already in the target runs ν(e) = ((w, 1), (v, 2)) in 2006 and ((v, 2), (w, 1)) in 2008
  (p.164). The author ruled the 2008 form, strictly; the kernel and the engine build it since
  2026-11-29, the rule that turns an identity edge round (Def 12.14) was implemented for it,
  and the six stored certificates that held the 2006 link were made again
  (`test_identity_edge_orientation.py`, `test_regenerate_corpus_certificates.py`).
- **An edge on a line from outside is not iterated in one step (the author's ruling R21,
  2026-11-29).** Until then an iterated edge hooked to a line standing in a context *enclosing*
  its original's was copied onto that same line, and deiteration read it back so — Arisbe's
  reading, named as such, and not Dau's letter. A subgraph holds each vertex of its edges (Def
  12.10, p.132), so no subgraph of the inner context holds such an edge. The kernel now calls
  the one-step form illegal for IT+ and for IT−, and the engine and the protocol refuse it by
  name. `derived_rules.iterate_and_join` and `deiterate_joined` reach the same graphs by Dau's
  road (§25.2, p.288): a vertex is added to the ligature (Def 12.14, p.137, performed as the
  split that moves one hook), the subgraph that now holds its vertices is iterated or
  deiterated, and the added vertices are merged back, each step under its own certificate
  (`test_outer_line_by_expansion.py`). One stored corpus step had that shape, `barbara`'s
  deiteration; it was recorded again as the derived rule under rule version 3
  (`test_act_classes.py`, `test_regenerate_corpus_certificates.py`).
- **Two of Dau's rules have no entry point of their own**: adding a vertex to a ligature (Def
  12.14, p.137) and separating a constant from its vertex (Def 24.6, Def 24.10)
  (`test_calculus_rules.py` names the two). The first is what a split that moves one hook
  performs — Dau calls the split its generalization (p.175) — and is certified as a split. The
  second nothing performs and nothing certifies. The third of his rules for ligatures, turning
  an identity edge round, is performed and judged since 2026-11-29
  (`test_identity_edge_orientation.py`).
- **An identity edge is taken either way round in two places, by the author's ruling.** The
  second clause of iteration and the identity rule for constants each license their new edge
  in both orientations: Dau writes "an identity-edge between v and w" (p.162), and the
  constant rule's hypothesis is symmetric in v and w. A third place was conformed on
  2026-11-30 (R27): the merge reads its edge as Def 16.6 writes it, ν(e) = (v₁, v₂), and
  erases v₂ (p.174); a merge that would erase the vertex at the edge's first end is refused
  and names the turn (`test_merge_follows_its_edge.py`).
- **The quotation extension is not Dau's.** The kernel declines to judge a move on the
  quotation apparatus: 12,070 candidate moves in the enumeration, and 4,636 more on graphs
  that bear a quotation. A step of that kind is stored as *unjudged*, named, and never counted
  as certified. The argument that the extension is conservative over Beta is prose.
- **Meaning is checked on finite structures**, of one to three elements, and by sample where
  the vocabulary makes the full set too large. 2,495 applied moves stand on graphs too large to
  evaluate at all.
- **The corpus is reached within a budget.** On its larger graphs the suite evaluates a seeded
  share of the candidate moves and counts the rest (`tests/calculus_extent.json`, `skipped`).
  A deiteration on a graph of more than 64 elements is counted and not attempted — 239 of
  them — because the engine's search for an original does not always finish there.
- **Completeness is not claimed.** A certificate says a step that was made is lawful, not that
  every lawful step can be made. The workshop offers neither of the two derived rules that
  extend a line into a cut or deiterate ink hooked onto its original's line; a reader there
  cannot today deiterate `(P "a")` in a cut against `(P "a")` on the sheet.
- **The language is not held fixed.** Dau's rules keep the alphabet; an insertion here may
  bring a new relation name, and no Universe of Discourse records its language.
- **One route stores no certificate.** `POST /api/transform/apply` keeps an undo stack and
  not a chain; its steps are checked and enforced, and the verdicts are not kept.
- **The run archive predates all of this.** Its 65,677 recorded steps carry no certificate,
  and 7,176 of the 67,980 states they name do not load under today's data model.

## What an external re-checker would need (prospect R1)

What would a skeptical third party need in order to check Arisbe's claims without trusting
its test suite? Three things. The first two exist; the third exists in part.

1. **A prover-agnostic contract** stating the properties precisely, so a
   third party could check a different implementation against the same spec. →
   [CORRESPONDENCE_CONTRACT.md](CORRESPONDENCE_CONTRACT.md) (the contract properties P1–P5, the six
   test shapes of LINEAR_GRAPHICAL_CORRESPONDENCE §7, the failure taxonomy, the tomos dataset card,
   MIT-licensed).
2. **A callable referee** that reduces every claim to a re-checkable calculus
   artifact. → the **MCP verifier** (`check_egif` / `peel` / `apply_rule` /
   `validate_step` / `attest`), content-addressed so ids stay stable across
   parses. See [MCP_VERIFIER.md](MCP_VERIFIER.md). *The LLM (or any external
   agent) argues; the calculus decides.*
3. **Proof certificates.** Each recorded inference now stores its certificate: the moves it
   amounts to, the graph between each two, and the kernel's verdict. Re-checking one takes the
   kernel and the modules it loads and nothing else of Arisbe's
   ([TRUSTED_BASE](TRUSTED_BASE.md) gives the line counts). What remains open: that checker is
   still Arisbe's own code, in Python. A second implementation, or a checker verified in a
   proof assistant, would let a stranger confirm a history without reading ours.

The summary runs this way. **Dau proved the calculus sound; a kernel that shares no code with
the engine checks every inferential step against Dau's rules and stores what it found;
correspondence is attested at every boundary; the philosophy is argued in the open.** What
a stranger must still take on trust is the kernel's reading of the book — a few thousand lines,
listed, examined by test, and not yet proved.

---
*Related:* [TRUSTED_BASE](TRUSTED_BASE.md) · [CAPABILITY_MAP](CAPABILITY_MAP.md) ·
[CORRESPONDENCE_CONTRACT](CORRESPONDENCE_CONTRACT.md) ·
[MCP_VERIFIER](MCP_VERIFIER.md) · [LINEAR_GRAPHICAL_CORRESPONDENCE](LINEAR_GRAPHICAL_CORRESPONDENCE.md) (the §3.3 contract) ·
[FIDELITY_AND_DEPARTURES](FIDELITY_AND_DEPARTURES.md).
