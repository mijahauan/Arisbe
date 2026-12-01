# Calculus conformance and certified soundness

**Date:** 2026-11-25 · **Status:** Phases 0–2 built 2026-11-25 (§3.1 note, §3.3a, §3.3b); Phase 3 items 1, 2, 3 and 4 built 2026-11-26 (§3.3c, §3.3d, §3.3e, §3.3f) and items 5, 6, 7 and 8 2026-11-27 (§3.3g, §3.3h, §3.3i, §3.3j) and items 9 and 10 2026-11-28 (§3.3k, §3.3l), R13's conformance the same day (§3.3m); R2 ruled 2026-11-25 · **Rulings:** R1, R3–R8 ruled 2026-11-25, R7 amended the same day (CONSTANT_IDENTITY in scope, §4.4), R9 (chain of custody) and R10 (act classes) added, R2 ruled — every reading confirmed, with option A for the IT+ expansion (§7, §7a); R11 (IT+ reusing an unnamed vertex) and R12 (IT+ iterates a selection as named) ruled 2026-11-26. R13 (a deiteration that shares a line with its original) ruled 2026-11-28, "conform", and built the same day (§3.3m); Phase 4 built 2026-11-28 (§5a) and the corpus regenerated (§5b), on the rulings R14–R17 of that day; Phase 5 measured and checked 2026-11-29 (§8a); the first limit closed and the Dau letter revised the same day (§3.3n, §8b, §8c). **Ruled 2026-11-29 and built the same day: Dau's version of 23 January 2008 governs, and iteration's identity edge is conformed to it (R18–R20, §3.3o). What that left open is settled:** R11's clause 5 conformed by expansion (R21, §3.3q); the kernel's comparison by names kept (R22, §3.3p); the five readings of the Chapter 16 results confirmed (R26, §3.3n); of three places that took an identity edge either way, the merge conformed and the other two kept (R27). **The arc was closed by the author on 2026-11-30 and its last build merged on 2026-12-01 (§7b).** The Dau letter stays held, and eight things are carried out of the arc unruled (`tasks/todo.md` item 14)
**Companions:** [2026-11-11-reassessment.md](2026-11-11-reassessment.md) ·
[2026-09-10-calculus-property-suite-design.md](2026-09-10-calculus-property-suite-design.md) ·
`tests/calculus_ledger.json` · `tests/calculus_rules.py` · `tests/calculus_expected.py`

> **How this was written.** Drafted by Claude (Opus, claude.ai session linked to this checkout) at
> HEAD `655a88c`, from the ledger's own recorded reasons and measurements, the engine source and the
> suite's oracle modules. Every Dau citation below is the one the ledger or the code already
> carries; **none was re-read from the book for this document.** The seven PROVISIONAL readings are
> exactly where that matters, and they are the author's to confirm against Dau (§7). Treat every
> file:line claim as a claim until the implementing session reproduces it (standing caution 5).

---

## 1. What the author ruled (2026-11-25)

1. **Conform or annotate.** Every place the engine differs from Dau's calculus is either brought
   into conformance or annotated precisely — how, where, and why it differs.
2. **Provably sound, by certificate.** Every applied inferential move carries a derivation
   certificate — the sequence of Dau's primitive rule applications it amounts to — checked at
   runtime by an independent kernel. Soundness of every recorded history then follows from Dau's
   soundness theorem plus the correctness of a small, auditable kernel. A full mechanization (Lean
   or Coq) is the later, stronger step (§9); the certificate format is its interface.
3. **Fused steps become discrete steps.** Where the engine performs two of Dau's steps as one, it
   will perform them as two, each recorded. A convenience that wants the fused effect becomes a
   named derived rule whose record holds the discrete steps — never an opaque primitive.
4. **No outreach until this is done** (§8 defines done).

## 2. Where the calculus stands

The ledger holds 17 entries. They are of three kinds, and the distinction governs everything below.

**Truth-losing moves: none known.** The unsound moves September found (iteration, deiteration, the
ligature rules) were fixed in September. The one soundness-layer entry,
`vertex-era-erases-a-line-not-an-equivalence`, records a move that is sound but one-way where Dau's
vertex rule is an equivalence: G ⊨ G′ on all 1,910 exhaustive moves, G′ ⊭ G.

**The engine performs a move other than the one named: seven entries.** Three are classed SEVERE
in the refusal layer (`dc-plus-ignores-target`, `era-auto-closes-a-vertex-selection`,
`vertex-era-erases-a-line-with-its-edges`), three DIFFERS in the structure layer
(`era-also-erases-the-vertex-it-isolates`, `it-plus-auto-closes-a-vertex-selection`,
`it-plus-reuses-a-selected-vertex-in-a-deeper-context`), and the soundness entry above. In every
measured case the move performed is Dau-licensed or equivalent to a Dau derivation; in none is it
the move named. These seven are exactly the ledger's PROVISIONAL entries — the readings awaiting the
author. (The 2026-11-11 consistency audit counted eight; the ledger holds seven.)

**The engine refuses what Dau allows: ten entries,** plus five rules with no entry point at all
(`ORIENT_IDENTITY`, `LIGATURE_VERTEX`, `CONSTANT_IDENTITY`, `CONSTANT_EXISTENCE`,
`SEPARATE_CONSTANT`). These make the engine incomplete, never unsound.

The evidence for all of this is the bounded exhaustive suite (2,382 tier-A graphs, 133 tier-B, 10
tier-S) and semantic checks at domain sizes 1–2. That is strong evidence and not a proof — which is
what §3 supplies.

## 3. The certificate architecture

### 3.1 The kernel

Promote the suite's oracle into `src/dau_kernel.py`: `legal()` and its helpers (`expand`, `tops`,
`theta`, the copy search behind `_it_minus`) from `tests/calculus_rules.py`; the licensed results
(`acceptable`, the reference constructors `remove`, `insert`, `double_cut`, `erase_double_cut`,
`add_vertex`, `iterate`) and `postconditions` from `tests/calculus_expected.py`. The tests then
import the kernel rather than owning it.

The property that made the oracle worth having must survive the move, and it must be enforced by a
test, not by prose: **the kernel imports no engine module.** Its permitted imports are the data
model (`egi_core_dau`), `eg_navigation.same_graph`, and `egif_parser_dau` (for INS content only).
Those four modules are the **trusted base**. The rule engine, the interaction protocol, the closure
analyser, the ligature engine, the layout and the UI are outside it.

> **Measured in Phase 1 (2026-11-25): the three named modules are not closed under import, so the
> trusted base is larger than this paragraph says.** Read from the imports by
> `tests/test_dau_kernel.py`, which pins the result:
>
> - *loaded when the kernel is imported:* `presentation_ops` and `layout_dto`, because
>   `eg_navigation` imports them at its top — so "the layout is outside it" does not hold of the
>   layout's data types;
> - *reached by calls the kernel makes:* `hierarchical_index` (every graph builds one) and
>   `graph_isomorphism_engine` with `canonical_signature` — `same_graph` is that engine's verdict,
>   so it is where "the result is a licensed one" is decided. `formal_transformation_rules` and
>   `rule_interaction` import that same isomorphism engine, so the judge and the judged share it;
> - *reachable through functions the kernel does not call:* `subgraph_closure_validator` (the
>   closure analyser, from `eg_navigation`) and `render_geometry` (from `presentation_ops`).
>
> No rule-engine module is in that closure, and the same test holds that. Whether the kernel should
> take `same_graph` by a shorter road (from `graph_isomorphism_engine` directly, shedding
> `eg_navigation`, `presentation_ops`, `layout_dto`, `render_geometry` and the closure analyser) is
> the author's ruling; Phase 1 moved the oracle unchanged and did not take it.
>
> **Ruled 2026-11-25: yes.** The kernel asks `graph_isomorphism_engine` directly. Its permitted
> imports are now `egi_core_dau`, `graph_isomorphism_engine` and `egif_parser_dau`, and the
> **trusted base is five modules of this repository**: those three, `hierarchical_index` and
> `canonical_signature` (both imported inside functions), with `networkx` and `frozendict` from
> outside it. This supersedes the paragraph above the note where the two differ. The judge and
> the judged still share the isomorphism engine; that is disclosed, not removed. Phase 5's
> trusted-base document lists these five.

### 3.2 The certificate

A certificate is a list of primitive steps `(rule, selection, target, content, hooks)`, each
applied to the graph the previous one produced. The kernel accepts step *i* iff
`legal(gᵢ, stepᵢ)` holds **and** `gᵢ₊₁` is `same_graph` to one of the kernel's licensed results
for that step (for the four ligature rules, split and merge, where no licensed result is built:
iff `postconditions(gᵢ, stepᵢ, gᵢ₊₁)` is empty). A primitive move's certificate has one step; a
derived rule's has its expansion. The rule named in each step is the Dau rule, by its table name —
so erasing an isolated *constant* vertex names `CONSTANT_EXISTENCE` (Def 24.10), not `VERTEX_ERA`.

**Chain of custody (R9, ruled 2026-11-25).** Each step of a stored certificate is issued on the
graph the previous step vouched for, and the first on the recorded source state; the last
vouches for the recorded result. A certificate whose steps are each acceptable but do not join up
is rejected. Phase 2 found why this has to be said: discharge and universal instantiation each
change the graph *between* two accepted steps (§3.3b, departures 2 and 3), and a check of one
engine call at a time cannot see that.

### 3.3 One choke point

Every path that changes a graph by inference goes through one function —
`certify(g, act) -> (g′, certificate)` — which raises `CalculusViolation` (modelled on
`CorrespondenceViolation`, `src/correspondence_attestation.py:50`) when the kernel rejects a step.
Today the calculus is reached from at least `rule_interaction.apply_interaction`,
`FormalTransformationEngine.apply_rule`, `LigatureManipulationEngine.apply_rule`, the split/merge
classes, `proof_authoring.apply_rule`, `derived_rules`, `world_scroll`, `model_acts`,
`contest_context` and `endoporeutic_game`. The implementing session enumerates them all (graphify
`path`, then grep) and routes each through `certify`; a test asserts that no engine entry point is
reachable from a route or a UoD writer except through it.

The certificate is stored with the step in the UoD's history. On load, certificates are re-checked
by the kernel. Engine replay (`proof_authoring.replay_step`) stays as a reproducibility check; it is
no longer the soundness evidence, because it trusts the engine it replays.

*Built 2026-11-28 (Phase 4): §5a says what the door raises on, what is stored with a step and
how it is re-checked.*

### 3.3a The map of paths (Phase 0, 2026-11-25)

> **How this was made.** At HEAD `af3abb5`, whose code is `655a88c`'s. The knowledge graph was
> asked first and gave a thin answer: it holds the `calls` edges for plain function calls and
> misses method calls such as `_engine.apply_rule(...)`, so `routes/transformations.py` — a
> production route straight into the engine — was absent from its list. The map below comes from
> an AST scan of every call in `src/` and `tools/` that names an
> engine entry point, repeated one level up for the wrappers, then read at each site. Line numbers
> are from that scan. Three findings were reproduced by hand on small graphs and say so; the rest
> are read, not run.

**Where a rule's transformation is performed.** Four modules, and nothing else in `src/`
subclasses `FormalTransformationRule`:

| Module | What it holds |
|---|---|
| `formal_transformation_rules.py` | seven rule classes (DC+, DC−, INS, ERA, IT+, IT−, HEAVY_DOT) and `FormalTransformationEngine` |
| `rule_interaction.py` | six interactions (the protocol), `insert_from_egif`, `apply_interaction` |
| `ligature_manipulation_rules.py` | four rule classes and `LigatureManipulationEngine` |
| `vertex_splitting_merging_rules.py` | `VertexSplittingRule`, `VertexMergingRule` |

**The five ways in.** Everything outside those four modules reaches them by one of these:

| # | Way in | Who calls it |
|---|---|---|
| 1 | **The protocol** — `apply_interaction` → `RuleInteraction.apply` → the rule's `apply_transformation` (INS → `insert_from_egif`) | `proof_authoring.apply_rule` (`:75–99`); the workshop route `POST /ergasterion/sessions/{id}/apply` (`routes/ergasterion.py:1448–1467`); its dry run `rule-check` (`:1583–1591`) |
| 2 | **The engine** — `FormalTransformationEngine.apply_rule`, which builds a context and calls the rule with no protocol step | `POST /api/transform/apply` (`routes/transformations.py:248`, the six rules; HEAVY_DOT is not offered); `derived_rules.universal_generalization` (`:265`, HEAVY_DOT only) |
| 3 | **A rule class directly** — `rule.apply_transformation(context)` | `EndoporeuticGame.apply_move` (`endoporeutic_game.py:345`; INS by `insert_from_egif`, `:333`), behind its own permission check, reached from `POST /agon/games/{id}/move`. Also two evaluators, `chapter17_soundness_evaluation.py:142` and `z3_semantic_validator.py:324`, which nothing imports but each other |
| 4 | **The unchecked split and merge** — `VertexMergingRule()._apply_vertex_merge`, `VertexSplittingRule()._apply_vertex_split`, the private operations that perform the change and check nothing | `derived_rules.py:93`, `:144` (merge), `:194` (split); `world_scroll.py:494` (merge). The *checked* entry points — `merge_vertices` and the two `apply_transformation`s — have no caller in `src/` |
| 5 | **The ligature engine** — `LigatureManipulationEngine.apply_rule` | nobody in `src/` or `tools/`. Its four rules run only under `tests/calculus_apply.py` |

**What the calculus suite drives, against that list.** `tests/calculus_apply.py` reaches the six
rules, INS_EDGE and VERTEX_ERA by way 1, VERTEX_INS by way 2, the ligature rules by way 5, split
by the unchecked private operation and merge by the checked `merge_vertices`. So ways 2 and 3 for
the six rules, and the unchecked merge of way 4, are in production and outside the suite. The
ledger's entries describe way 1.

**The wrappers over `proof_authoring.apply_rule`.** Every one of these goes through way 1:

| Wrapper | Rules it applies | Its own callers |
|---|---|---|
| `ProofChain.apply` (`proof_authoring.py:231`) | any of the six, recorded as a `ChainStep` | `agon_evolution.run` (`:662`, `:668`), `revision_episode.exhibit_conflict` (`:151–177`); 23 scripts in `tools/` build chains through `ProofChain` (22 `build_*.py` and `run_vault_v0.py`) |
| `replay_step` (`:113`) | the step's recorded rule | `composition_ops.verify_chain_replay` only — which no module in `src/` calls |
| `contest_context` — `open_arena`, `posit`, `carry_in` | DC+, INS, IT+ | `world_scroll.wrap_m`, `wrap_state`, `withdraw_and_resupply`; `deliberate` |
| `world_scroll` — `enlarge_m`, `retract_from_m`, `entertain_episode`, `discharge_episode`, `abandon_episode`, `withdraw_and_resupply` | INS · ERA · DC+ IT+ INS · IT− IT− DC− · ERA · ERA DC+ INS | `m_steps` (the eight step recorders), `model_revision.revise_with_disposition_recorded`, `live_runner` (`:479`, `:667`), `oracle_notes.bank_answer`, `notion_provenance`, `west_coordinator` |
| `derived_rules` — `universal_instantiation`, `instantiate_to_lines`, `existential_generalization`, `universal_generalization` | IT+ · (none) · ERA · DC+ IT+, each with way 2 or way 4 beside it | `revision_episode` (`:147`, `:160`); `tools/build_barbara_chain.py`, `tools/build_group_identity_chain.py` |
| `model_acts` — `relinquish`, `admit_by_discharge` | ERA · IT− DC− | none in `src/` |
| `mcp_verifier.apply_rule`, `validate_step` | any of the six, on a graph parsed from text; stateless | `mcp_server` (two tools) |

**Where a changed graph is written down.** Four stores, each with its own record shape:

- `ProofChain` → `TransformationChain` → `TomosService.save_uod_with_chain`, called from
  `live_runner.py:685`, `web_api/services/agonothetes.py:293` and `:474`, and the tools above.
  `ProofChain.apply_derived` records whatever graph a caller's function returns, under whatever
  name the caller gives; its callers are `m_steps`, `agon_evolution` (`REVISE_M`,
  `REVISE_M(sibling)`, `DECAY`), `revision_episode` (`UI`), `quotation_overlay` (`QUOTE`, twice),
  `oracle_notes` (`BANK_TO_M`), `alternative_trace` and `alternative_survey` (identity steps).
- The workshop session — `ErgasterionSessionManager.add_step`, from the apply route and from
  `define-fold`, `define-unfold`, `fix-drawing`, `fix-graph`, `fix-chain` and `compose`.
- The viewer session — `session_manager.update_session`, from `/api/transform/apply`.
- `EGITransformationHistory.add_transformation`, from the game engine (`endoporeutic_game.py:358`).

**No stored chain is replayed when it is loaded.** `replay_step` has the one caller named above,
and nothing in `src/` calls that. Phase 4's "certificates are re-checked on load" is therefore a
new check, with no existing one to strengthen.

**Graph changes that name no rule.** These build the next graph with the data model's own
constructors, or by re-parsing text, and no engine entry point sees them:

| Site | What it does | How it is recorded |
|---|---|---|
| `derived_rules.py:91`, `:142` | scribes an identity edge with `with_edge(…, "=")`, then the unchecked merge. `instantiate_to_lines` first checks the area is negative; `universal_instantiation` checks nothing about the area | inside a `UI` step, or the caller's name |
| `world_scroll._join_admitted_individuals` (`:488–495`), run by every `enlarge_m` | moves the standing constant's vertex outward, scribes `=`, collapses the pair with the unchecked merge. The module says of the collapse that it "is *not* a Def 16.6 merge" and is "not a rule of Dau's" | derivation `["INS"]` |
| `world_scroll.discharge_episode` (`:738`) | `normalize_constants` after the three rule applications | derivation `["IT-", "IT-", "DC-"]` |
| `world_scroll.wrap_state` (`:364–367`) | re-houses a sheet-level M structurally; says so, and asks callers to record `earned: false` | caller's |
| `model_revision` — `assert_fact`, `add_rule` (re-parse of the joined text); `retract_subgraph`, `retract_atom`, `retract_relation` (`without_element`) | the sheet-level fallback for a model not resident in the world-scroll | derivation `[]` |
| `model_acts.assert_into`; `relinquish`'s fallback | juxtaposition onto the sheet; structural removal where ERA's closure refuses | an `Act` with `is_rule=False` |
| `live_runner.py:479` and `:667` | re-supplies a law and decays stale atoms on the model carried between segments | no chain step; the segment digest |
| `definitions.fold`, `expand_at`; `reference_node`; `schema` (all through `eg_splice`) | replaces a subgraph by a defined relation's spot, or the reverse | `definition.fold` / `definition.unfold` steps in the workshop |
| `quotation_overlay` (`:374–500`) | builds and removes the quotation apparatus | `QUOTE` |
| `composition_ops` | regime-1 drafting — not inference, listed so the choke-point test can exempt it by name | `compose.*` |

Two modules infer without changing any recorded graph — `model_materialization` (the Horn closure)
and `theory_query` — and are outside Dau's calculus altogether. They are named here so the
choke-point test does not have to discover them.

**What the corpus records.** 35 chains hold 146 steps (counted from `tomos/**/chain.jsonl`):
PEEL 27 · ADMIT_TO_M 26 · ERA 17 · DC+ 16 · INS 12 · IT− 8 · DC− 8 · QUOTE 5 · REVISE_M 5 ·
IT+ 5 · UI 4 · TRACE_ALTERNATIVES 4 · RETRACT_FROM_M 2 · and one each of ENTERTAIN,
DISCHARGE_TO_M, FOLD_NUMERAL, SURVEY_THIN_SPOTS, SURVEY_BRANCHES, PROPOSE, EXHIBIT. The 80
steps that are not one of the six all carry `derived: true`. 43 of them also carry a
`derivation` — a list of rule names, with no selections or targets, so it cannot be re-applied.
The 4 UI steps carry none.

**Five things this map found that the sections around it do not yet say.** Each is for the author;
none is resolved here.

1. **Two web routes apply the same rule by different ways in, and they disagree.** Reproduced: on
   `(P *x) ~[ (Q *y) ]`, DC+ of the `P` edge with the cut as its spot is *applied* by way 1 (the
   spot ignored — the ledger's `dc-plus-ignores-target`) and *refused* by way 2 ("Selected subgraph
   contains elements not in target area"). On `(P *x) (Q x)`, ERA of the vertex alone gives the
   blank sheet by both. Phase 2's gate — the kernel rejects exactly what the ledger describes and
   nothing else — is a statement about way 1. Ways 2 and 3 have never been measured, so rejections
   there are to be expected and are not, by themselves, the surprise that gate asks to be told about.
   **Closed:** the ERA case by item 4 (§3.3f), where both ways now refuse the vertex named
   alone, and the DC+ case by item 5 (§3.3g), where both refuse the mismatched spot.
2. **DISCHARGE_TO_M does a fourth thing its derivation does not name.** Reproduced: discharging
   `(flies "Rex")` against a cell holding `(bird "Rex")` records `IT-, IT-, DC-`, and then
   `normalize_constants` turns two `Rex` vertices into one — the result is not `same_graph` to
   what the three rules produced. §3.4 classes DISCHARGE_TO_M as inferential-derived, "every step
   kernel-checked". The link between the two vertices is Dau's CONSTANT_IDENTITY, which §4.4
   schedules after this arc; the collapse is, in the module's own words, not Dau's at all. As
   written, §3.4 and §4.4 cannot both hold for this act.
   **Ruled 2026-11-25: CONSTANT_IDENTITY is brought into this arc (R7 as amended, §4.4), and the
   normalisation becomes a recorded expansion.** "Not Dau's at all" was this map's reading of the
   module's docstring before the book was opened; §4.4 now quotes the rule and gives the expansion
   it appears to license.
3. **ADMIT_TO_M's `["INS"]` is likewise not the whole move.** Reproduced: admitting
   `(white "Rex")` beside `(bird "Rex")` by `enlarge_m` yields one `Rex` vertex, moved out of its
   cell to the residence's area; the bare INS yields two, and the two results are not
   `same_graph`. §3.4 asks no certificate of an ampliative act, so nothing breaks — but the
   recorded derivation is one of the things §1's "conform or annotate" covers.
4. **The classification §3.4 adopts is not all in `proof_character.py`.** That module names the six
   rules, the ampliative set, `PEEL`, `QUOTE`, `TRACE_ALTERNATIVES`, `ENTERTAIN`,
   `DISCHARGE_TO_M` and `ABANDON_EPISODE`. It does not mention `UI`, `PROPOSE`, either `SURVEY_*`
   or `EXHIBIT`, and it puts `QUOTE` among the neutral acts where §3.4 makes it an extension.
   Names the code can record that §3.4's table does not list: `EXHIBIT`, `REVISE_M(sibling)`,
   `definition.fold`, `definition.unfold`, `compose.*`, `chain.fix`. Phase 2 has a table to build,
   not one to inherit.
5. **Production merges by the operation that checks nothing.** The three production merge sites and
   the one split use the private `_apply_*` operations; the suite's `MERGE_VERTICES` measures the
   checked `merge_vertices`, which production never calls. Whatever R2 settles about the IT+ split,
   `universal_instantiation`'s join is today an unchecked edge plus an unchecked merge.

### 3.3b What observe mode found (Phase 2, 2026-11-25)

`src/calculus_certify.py` is the door. Every call site in §3.3a's table now goes through it, and
`tests/test_certify_paths.py` fails on a call that performs a rule from anywhere else. The door
wraps the engine from outside, so no calculus-map module was edited. Certificates are computed
and checked; a rejection is counted and nothing is raised.

**The gate holds over the calculus suite.** In the default run 13,257 moves are applied. The
kernel accepts 9,273, rejects 3,869 and leaves 115 unjudged. The rejected instances are exactly
those on which a layer records a SEVERE, DIFFERS or NOT AN EQUIVALENCE failure — every one of them
ledgered — and the 3,869 are the refusal layer's 3,070 SEVERE plus the structure layer's 799
DIFFERS, move for move (`tests/test_calculus_certify.py`). Four rules carry all of them: DC+ 2,542,
ERA 578, IT+ 514, VERTEX_ERA 235. Those per-rule counts are pinned, and each Phase 3 family's gate
is its row falling to zero. All 115 unjudged are the quotation extension (§6): 100 moves that
touch the apparatus and 15 iterations on a quotation-bearing graph, where `legal()` abstains. An
unjudged step is not a certified one.

**The corpus's primitive steps are already conformant.** All 66 of them (DC+ 16, DC− 8, ERA 17,
INS 12, IT+ 5, IT− 8) replay from their recorded source state to their recorded result, and the
kernel accepts each as the Dau move it is recorded as (`tests/test_certify_departures.py`). None
is one of the fused moves the ledger describes. §5 expected the 17 ERA and 5 IT+ steps to need a
legacy expansion; as recorded, they do not. What the kernel cannot check in the corpus is its six
derived inferences (4 UI, ENTERTAIN, DISCHARGE_TO_M), none of which carries an expansion with
selections and targets (`tests/test_act_classes.py`).

**What production's own paths produce.** The whole suite was run with the door in place and its
log on, which records for each certificate the kernel did not accept the caller that asked for the
move. 36,685 certificates: 21,345 accepted, 15,224 rejected, 115 unjudged, and one kernel crash
planted by a test. Outside the calculus suite's own moves, 11,315 were not accepted, and two
callers in `src/` account for all but ten of them: `world_scroll._join_admitted_individuals`
(11,101) and `world_scroll.retract_from_m` (204). The remaining ten come from test code, the MCP
verifier's tests and one dry run.

**Four departures on production's own paths.** The directive: "Any other rejection is a finding:
stop and report it." The ledger describes the suite's moves; these are on roads the suite does
not take. Each is reproduced and pinned by name in `tests/test_certify_departures.py`
(`KNOWN_DEPARTURES`), the counterpart for production paths of the calculus ledger. The first is
a rejection no ledger entry describes; the second and third are gaps no certificate sees; the
fourth is a ledger entry met on a production caller:

1. **`admit-joins-a-named-vertex`** — the one true rejection. `world_scroll._join_admitted_individuals`
   merges the newly admitted constant's vertex into the standing one by the unchecked merge.
   Def 16.6 erases v₂ and Def 24.10 erases no name, so the kernel rejects it — every time a fact
   about a known individual is admitted. The licensed road is CONSTANT_IDENTITY then a merge (§4.4).
2. **`discharge-normalises-constants-unrecorded`** — not a rejection but a gap: the discharge's
   three steps are each certified and accepted, and the graph it returns is not the graph the last
   certificate vouched for. This is the named entry §4.4 said Phase 2 owed.
3. **`ui-scribes-its-identity-edge-by-no-rule`** — the same kind of gap.
   `derived_rules.universal_instantiation` iterates (accepted), adds the joining identity edge with
   the data model's own `with_edge`, then merges (accepted). The edge between the two certificates
   is named by no rule and checked by nothing. `instantiate_to_lines` does the same.
4. **`retract-leans-on-era-erasing-the-vertex-it-isolates`** — `world_scroll.retract_from_m`
   erases an atom by naming its edge alone and relies on ERA also taking the vertex the erasure
   isolates. That is the ledger's own `era-also-erases-the-vertex-it-isolates`. It matters for
   Phase 3 item 2: once ERA removes the edge only, retraction must name the vertex's erasure as
   its own step, or the individual is left standing in the model.
   **Retired 2026-11-26 (§3.3d):** it does.

Departures 2 and 3 show what one certificate per engine call cannot see: a change made *between*
calls. Phase 4's stored certificates need a chain of custody — each certificate issued on the
graph the previous one vouched for — or these pass unseen.

**The two ways in still disagree, and now by certificate.** DC+ of nothing at a spot is an empty
double cut through the protocol and a cut round the whole area through the engine; each is
certified as the move it is. DC+ of an edge with another area as its spot is applied by the
protocol and rejected by the kernel, and refused by the engine outright (§3.3a, finding 1).

**Every recorded act has a class** (`src/act_classes.py`, §3.4's table name for name). Of the
corpus's 146 steps: 66 inferential primitive, 35 ampliative, 34 neutral, 6 inferential derived,
5 extension. Six recordable names were in §3.4's table nowhere — `EXHIBIT`, `REVISE_M(sibling)`,
`definition.fold`, `definition.unfold`, `chain.fix` and everything under `compose.` — and were
held as unruled until the author classed them the same day (R10; §3.4's table now carries them).

### 3.3c What Phase 3 item 1 built (2026-11-26)

The directive's first family: VERTEX_ERA as its own entry point, CONSTANT_EXISTENCE and
CONSTANT_IDENTITY as a kernel judgement and an entry point each, and the constant normalisation
as a recorded expansion. Figures below are from `tests/calculus_extent.json`,
`tests/test_calculus_certify.py` and one full-suite run with `ARISBE_CERTIFY_LOG` set.

**The kernel judges both constant rules** (`dau_kernel._constant_existence`,
`_constant_identity`), and its vertex rule now declines a constant vertex, which belongs to the
Existence of Constants rule. Its merge accepts a named v₂ only when v₁ carries the same name
(R2's second Chapter 24 reading). The engine has three new rules — `VertexErasureRule`,
`ConstantExistenceRule`, `ConstantIdentityRule` in `formal_transformation_rules` — reached by the
engine way and by `POST /api/transform/apply`. They are not in the `RuleInteraction` protocol.

**Three ledger entries are retired; fourteen remain.** `vertex-era-positive-only`,
`vertex-era-erases-a-line-with-its-edges` and `vertex-era-erases-a-line-not-an-equivalence`.
Read from the pinned diff, exhaustive mode: `VERTEX_ERA:applied/illegal` gone in every tier
(A 2,426, B 205, S 4), `A:VERTEX_ERA:refused/legal` gone (324), and the soundness layer's
`VERTEX_ERA:failed` gone (A 1,888, B 22, S 2). Neither constant rule has an `applied/illegal`,
`refused/legal` or `failed` cell in any tier. In the default run the kernel now accepts 10,798 of
14,546 applied moves, rejects 3,634 and leaves 114 unjudged; VERTEX_ERA's rejected row went from
235 to none. DC+ 2,542, ERA 578 and IT+ 514 are unchanged and are the next families'.

**Coverage of CONSTANT_IDENTITY is thin in the corpus tier, and the extent says so.** Tier A
applies it 540 times in exhaustive mode. Tier B applies it once; 161,453 of its candidate moves
are skipped by budget.

**The normalisation is now the expansion §4.4 describes**, performed by
`derived_rules.join_constant_lines` with every step certified: the hub is the member standing at
the least common area of the members' contexts, or a fresh vertex put there by
CONSTANT_EXISTENCE; each other member is linked to it by CONSTANT_IDENTITY and merged into it by
the checked merge. `world_scroll.discharge_episode` and the admission join both use it and both
record its steps in the derivation, so a discharge's derivation now reads
IT−, …, DC−, then the join's rules. On the fixtures compared, the graph is `same_graph` to the
one `vertex_scope.normalize_constants` reached, and the corpus's stored chains still replay to
their recorded states. Their stored derivations keep the short form until Phase 4 regenerates
them. `normalize_constants` has no caller left in `src/` or `tools/`.

**Two of the four departures are retired** — `admit-joins-a-named-vertex` and
`discharge-normalises-constants-unrecorded`. Outside the calculus suite the full suite's
non-accepted certificates fell from 11,315 to 218; `_join_admitted_individuals` issued 11,101 of
the former and none of the latter. 204 of the 218 are `retract_from_m` (item 2's family).

**Three differences in behaviour, each pinned by a test:**
1. When the members sit in sibling cells the survivor is the fresh vertex, so no standing
   vertex id survives the join.
2. A quoted mention of an individual keeps its own line; the old normaliser merged it with the
   asserted one.
3. An admission's derivation is no longer `["INS"]` alone when it joins a known individual.

**Cost.** The kernel's checks took 404 s across 59,397 certificates in the full-suite run; the
slowest single check was 1.06 s, a CONSTANT_IDENTITY judgement on a 152-element graph. The
default calculus run takes about 134 s, past the two-minute budget. The exhaustive pass took
3 h 01 min, sharing the machine with the full suite for its first hour.

### 3.3d What Phase 3 item 2 built (2026-11-26)

The directive's second family: ERA of an edge removes the edge and nothing else. Figures below
are from `tests/calculus_extent.json`, `tests/test_calculus_certify.py`, one full-suite run with
`ARISBE_CERTIFY_LOG` set and one exhaustive pass, both on the same frozen tree.

**The closure no longer adds a vertex to a selected edge.**
`SubgraphClosureValidator.analyze_closure` takes `edges_alone`: a selected edge requires none of
its vertices, which is Def 15.2's V^(e) := V (p.165). `ErasureRule`, `ERAInteraction`, the ERA
branch of `validate_for_rule` and the two web routes pass it. A vertex the erasure leaves without
edges stays on the sheet. An edge named together with its vertex still goes as one closed
subgraph, because the selection names it.

**Two ledger entries are retired; twelve remain.** `era-also-erases-the-vertex-it-isolates`
(structure, DIFFERS; 285 default instances, 5,860 exhaustive) and
`era-closure-drags-a-quoting-name` (refusal, INCOMPLETE; 6 default, 18 exhaustive). A structure
DIFFERS failure has no extent key of its own, so the first is proved by its instances: all 285
default-mode keys were re-run and none fails, and both the default and the exhaustive structure
layers pass against a ledger that no longer holds the entry, where a surviving failure would be
reported as new. The second is read from the pinned diff: `B:ERA:refused/legal` 6 → gone in the
default run and 1,536 → 1,518 in the exhaustive one, with `applied/legal` up by the same 6 and 18.
No `failed` cell appeared in the soundness layer; `B:ERA:sampled` rose by the newly applied moves.
In the default run the kernel now accepts 11,089 of 14,552 applied moves, rejects 3,349 and leaves
114 unjudged. ERA's rejected row went from 578 to 293.

**ERA's rejected row does not reach zero in this family, and one pinned count rose.** The 293 are
`era-auto-closes-a-vertex-selection`, which is item 4's. That entry's exhaustive count went from
9,891 to 9,911. The twenty are moves on `forcing_forces` and `swan_third_tense` that name a vertex
whose edge reaches a quoting name. The old closure added the quoting name, and the quotation guard
then refused the whole move: a correct refusal for an unrelated reason. With the name no longer
added, the engine auto-closes these selections and applies them like every other move in the
entry (`B:ERA:applied/illegal` 972 → 992, `refused/illegal` 11,929 → 11,909). Each was identified
by running the old closure beside the new one over every tier-B exhaustive ERA move: 20 moves the
kernel judges illegal and 18 it judges legal changed from refused to applied, and no move changed
the other way. One of that shape is held as a test in `tests/test_edge_erasure.py` and is to be
replaced by the refusal when item 4 lands. The exhaustive pass itself reported the rise as its
one failure (9 passed, 1 failed). The count was re-pinned with the reason in the entry, and the
exhaustive refusal and structure layers were then re-run alone against the re-pinned ledger: no
problem in either, and the refusal extent equals its pin (358 s). The whole pass was not re-run;
the soundness layer does not read that count.

**Three callers leaned on the old closure and now name the vertex's erasure as its own step.**
`derived_rules.erase_if_isolated` erases a vertex left without edges in the stated area by
VERTEX_ERA, or by CONSTANT_EXISTENCE when it carries a name, through the door.
`world_scroll.retract_from_m` calls it for each argument of the atom it erased, so a retraction's
derivation reads `["ERA"]` when the individual is still held elsewhere and
`["ERA", "CONSTANT_EXISTENCE"]` or `["ERA", "VERTEX_ERA"]` when the atom was its last.
`derived_rules.existential_generalization` calls it after erasing the identity edge and returns
the graph it returned before. The induction proofs' premise erasures, in test code, erase the
lines they leave by VERTEX_ERA.

**One departure is left of the four.** `retract-leans-on-era-erasing-the-vertex-it-isolates` is
retired and held as a positive test. Outside the calculus suite the full suite's non-accepted
certificates fell from 218 to 7, and `retract_from_m` issued 204 of the former and none of the
latter. The seven are three tests that reproduce a known departure on purpose, one workshop dry
run, and three unjudged steps of `entertain_episode` and `discharge_episode` on quotation-bearing
graphs. `ui-scribes-its-identity-edge-by-no-rule` remains. *(Retired 2026-11-28, with Phase 4: §5a.)*

**The gate's correspondence clause.** `tests/test_edge_erasure.py` erases each positive-context
edge of four graphs, lays the result out with ELK, attests it and reads it back from the drawing;
every vertex an erasure leaves draws and re-reads. Two corpus graphs the erasure correspondence
tests could not reach before are reached now: `swan_third_tense` and `forcing_forces` skipped
`test_transformation_invariance_era` and its exhaustive twin because ERA was refused on the edge
attached to a quoting name. Four skips became four passes.

**Cost.** The kernel's checks took 386 s across 59,667 certificates in the full-suite run's main
process; the slowest single check was 3.10 s, a CONSTANT_IDENTITY judgement on a 156-element
graph, on a machine shared with the exhaustive pass. The exhaustive pass took 2 h 58 min, sharing
the machine with the full suite for its first hour.

### 3.3e What Phase 3 item 3 built (2026-11-26)

The directive's third family: IT+ copies every vertex, and the join back to the original is a
derived rule with recorded steps. Built on the author's rulings R2 (option A), R8 and R11. Figures
below are from `tests/calculus_extent.json`, `tests/test_calculus_certify.py`, one full-suite run
with `ARISBE_CERTIFY_LOG` set and one exhaustive pass, both on the same frozen tree.

**One IT+ step has one licensed result.** The kernel's `expected` for IT+ is the copy of the
subgraph the selection generates, every vertex of it included (Def 15.2, p.166:
V′ := V×{1} ∪ V0×{2}). The form in which the copy reused a vertex of the selection's own context
is no longer accepted as one step, and the kernel's enumeration of per-vertex choices is gone.

**Two kernel judgements are new.**
- `ITERATE_VERTEX`, the second iteration clause (p.164): for a vertex v and a cut c with
  c ≤ ctx(v), a new vertex w in c and an identity edge between v and w. It is an equivalence, and
  the kernel accepts the edge scribed either way round. The sheet is not a target.
- IT+ with links. `Move.links` carries pairs (v, w): v a vertex of the subgraph standing in the
  selection's context, w a vertex already in the target with wΘv (p.166, the sets W_v). Each link
  adds an identity edge ν = (w, copy of v) in the target. Θ is reflexive (Def 15.1), so for a
  same-context target w may be v itself.

**The engine performs both.** `IterationRule` copies every vertex of the subgraph that stands in
the source area: the vertices named, and each vertex there that a copied edge reaches, edges inside
a copied cut included. It does so for a same-context and a deeper target alike. An isolated vertex
named alone is copied; before this the engine reported success and inserted nothing.
`TransformationContext.links` and `apply_rule(..., links=)` carry the links.
`VertexIterationRule` is the engine's `ITERATE_VERTEX`, reached by `apply_rule` only:
`POST /api/transform/apply` answers `UNKNOWN_RULE` for the name (tried 2026-11-26), the
`RuleInteraction` protocol has no such interaction, and neither web route passes links.

**The fused move survives as a derived rule.** `derived_rules.iterate_and_join` performs, through
the door, for each vertex v to be joined: into a deeper context, ITERATE_VERTEX (giving w), IT+
with the copy linked to w, MERGE of w into the copy, MERGE of the copy into v; into the same
context, IT+ with the copy linked to v and one MERGE. That is the four-step expansion of §7a,
with the two merges in the order that also works for a constant (the generic w is merged into the
named copy, never the reverse). The hand-built expansion in `tests/test_conformance_expansions.py`
merges in the other order and reaches the same graph for a generic line; the test holds both.
`act_classes` knows `ITERATE_AND_JOIN` as a derived inference.

**Four callers leaned on the reuse and now call the derived rule.**
`derived_rules.universal_instantiation` and `universal_generalization`,
`world_scroll.entertain_episode` and `contest_context.carry_in`. An episode's derivation is
longer by the recorded steps and reaches the graph it reached before; the corpus polarity gate
and the replay of the corpus's primitive steps pass unchanged.

**Universal instantiation, checked for a double join.** It does not join twice. The risk ran the
other way: with IT+ copying every vertex, a constant on the sheet that the universal's body
mentions would have been copied with the cut, leaving one name on two lines. Starting from
`iterate_and_join` joins each such copy back. A test holds the case
(`(K "a") (M "s") ~[ (M *x) ~[ (R x "a") ] ] ~[ ]`: the instance keeps `"a"` on one line).

**One ledger entry is retired; eleven remain.**
`it-plus-reuses-a-selected-vertex-in-a-deeper-context` (structure, DIFFERS; 116 default
instances, 1,903 exhaustive). A structure DIFFERS failure has no extent key of its own, so it is
proved by its instances: all 116 default-mode keys were re-run and none fails, and the default
and exhaustive structure layers pass against a ledger without the entry, where a surviving
failure would be reported as new. One instance is reproduced by hand in
`tests/test_iteration_copies_every_vertex.py`.

**The pinned diff, read key by key.** In both modes only IT+ and ITERATE_VERTEX keys moved. No
`failed` cell appeared in the soundness layer and no `applied/illegal` cell in the refusal layer.
- ITERATE_VERTEX, exhaustive: applied and legal A 1,893 · B 897 · S 16; refused and illegal
  A 4,398 · B 4,215 · S 12; no cell in which the engine and the kernel disagree. Every judged
  result is `exact`.
- IT+ grew because the suite now also generates linked iterations (`IT+:linked`: 82,536 tier-A
  moves, 18,746 tier-B, 1,392 tier-S in exhaustive mode, with 202,505 tier-B candidates skipped
  by budget). `applied/legal`, exhaustive:
  A 29,550 → 75,814 · B 5,124 → 8,114 · S 318 → 1,076.
- `IT+:refused/legal` rose: A 5,037 → 5,217 · B 1,925 → 2,127 · S 355 → 359, 386 in all. See
  the next paragraph.

**One pinned count rose, and it is an existing entry's.**
`it-plus-refuses-a-cut-named-with-its-contents` went from 507 to 511 default keys and from 7,154
to 7,540 exhaustive ones. The 386 are linked iterations of a cut named together with its
contents, refused by the engine's own way in: `IterationRule._find_source_area` takes the area
holding the most named elements, which for such a selection is the cut's interior. It is the
input-form restriction the entry already describes, met on a road the suite did not take before.
Item 6 (the named-with-contents normaliser) removes it. It was classified, not fixed.

**IT+'s rejected row does not reach zero in this family.** In the default run the kernel accepts
14,089 of 17,456 applied moves, rejects 3,225 and leaves 142 unjudged. IT+'s rejected row went
from 514 to 390. The 390 are `it-plus-auto-closes-a-vertex-selection`, which is item 4's. The
total grew by 2,904 applied moves (linked iteration and the second clause); none of them is
rejected.

**One stale listing went with the regeneration.** `dc-plus-ignores-target` lists 2,478 default
instances, not 2,479. The adjudication script regenerates the list, and one key
(`B|forcing_forces:current|DC+|5c5a57ff3f51`) was no longer produced. It was not being evaluated
at HEAD, at item 1's commit or before Phase 3 began, and a listed default instance that is never
evaluated does not fail the check. A listing dropped, not a failure repaired.

**Annotated, not conformed: a vertex in an enclosing context.** An edge of the subgraph hooked to
a vertex that stands *outside* the selection's context, in one enclosing it, is copied onto that
same vertex. By Def 12.10 (p.134) such an edge belongs to no subgraph of its own context (V_e ⊆ V0
fails), so Dau's iteration does not speak of it; joining a fresh copy of the outer vertex back
would need LIGATURE_VERTEX, which nothing implements. The kernel and `IterationRule` name this as
Arisbe's reading in their docstrings. Point 5 of the implementing session's reading of R11 (§7).

**Not built, and the author's to weigh.**
- The workshop's IT+ now copies the line. The join is reachable from code only; no UI affordance
  and no web route for ITERATE_AND_JOIN, ITERATE_VERTEX or a linked IT+ was built.
- `proof_character` does not know the two new names and reads them as opaque (it rides with Q3,
  the depth measure).
- The last production departure, `ui-scribes-its-identity-edge-by-no-rule`, stands until item 9
  gives INS_EDGE an entry point. Item 3 did not bring that forward. *(Item 9 gave it one and
  did not use it; the departure was retired on 2026-11-28, with Phase 4: §5a.)*
- The IT− mirror (a deiteration whose candidate shares a line with its original) is untouched
  and goes to the author with measurements at item 7.
- Stored corpus derivations keep the short `DC+ · IT+ · INS` for an entertained episode. They
  replay to their recorded states; Phase 4 regenerates them, after asking.

**The gate's correspondence clause.** `tests/test_iteration_copies_every_vertex.py` lays out with
ELK, attests and reads back from the drawing the states the new steps produce: a copied line, a
line extended by the second clause, a linked copy, and the joined result.

**Outside the calculus suite** the full suite's non-accepted certificates number nine, from
seven: the hand reproduction of the reused IT+ is no longer one (the test now holds the engine's
copy accepted and builds the fused graph by hand), two are the held test item 2 added after its
measurement, and one is an unjudged ITERATE_VERTEX of `entertain_episode` on a quotation-bearing
graph, beside the unjudged IT+ already there.

**Cost.** The kernel's checks took 460 s across 62,837 certificates in the full-suite run's main
process; the slowest single check was 2.80 s, a CONSTANT_IDENTITY judgement on a 157-element
graph. The full suite took 63 min and the exhaustive pass 3 h 46 min, sharing the machine for the
first hour; the exhaustive pass is longer than item 2's 2 h 58 min, and it evaluates 45,369
more maps-bearing structure records (130,063 → 175,432).

### 3.3f What Phase 3 item 4 built (2026-11-26)

The directive's fourth family: enlarged selections. A vertex named without all its edges used to
be enlarged to the closed subgraph it generates, by ERA and by IT+ alike, and the larger move was
performed under the name of the smaller. Built on the author's rulings R3 (ERA refuses and offers
the closure) and R12 (IT+ iterates the selection as named and offers the closure). Figures below
are from `tests/calculus_extent.json`, `tests/test_calculus_certify.py`, one full-suite run with
`ARISBE_CERTIFY_LOG` set and one exhaustive pass, both on the same frozen tree.

**The analyser says what it added.** `SubgraphClosureValidator.analyze_closure` still computes the
closure. Its result now carries `enlargement`: the closure minus what the selection names, where a
cut names its whole contents (Def 12.10, p.134) and, for an erasure, an edge names nothing but
itself (`edges_alone`, §3.3d). Three helpers go with it: `named_by` (the selection and the contents
of its cuts), `proposed_selection` (the closure's outermost elements, or nothing when they do not
stand in one area) and `describe_enlargement` (the refusal's wording: which vertex is named
without which edges, and what to add).

**ERA refuses an enlarged selection and offers the closure.** `ErasureRule` and `ERAInteraction`
refuse when the enlargement is not empty, by both ways in, and the refusal carries the proposal:
`StepResult.proposed_selection` in the protocol, `proposed_selection` in the workshop route's
error, the wording in the engine route's. Naming the proposal is then the move, and it is the move
recorded. When the closure reaches into another context no proposal is made, and the refusal says
to erase the edges first.

**IT+ iterates what is named.** `ITPlusInteraction` no longer closes its selection. A vertex named
without its edges is copied as a vertex (Def 15.2, p.166, copies a subgraph that need not be
closed); an edge still brings the vertices it is hooked to, as item 3 built. The closure is
offered as an alternative when it would add an edge, and is never taken unasked.

**The workshop shows both.** `POST /ergasterion/.../preview-closure` takes the rule. For ERA it
answers that the selection is refused as named, with the enlargement and the proposal; for IT+
that it is iterated as named, with the proposal. The page's note under the selection reads, for
ERA, "not a closed sub-graph: N element(s) on the selected line are not named", and for IT+
"copied as named (an edge brings its lines) · the dashed edges are not copied"; each ends in a
link that selects the closed subgraph. Checked in a browser on `sowa_cat_on_mat`, both rules: the
note, the link, and for ERA the refusal followed by the applied erasure of the three elements.
The older viewer (`js/main.js`) expanded an ERA selection to its closure before sending it; it no
longer does.

**Two ledger entries are retired; nine remain,** all in the refusal layer.
- `era-auto-closes-a-vertex-selection` (refusal, SEVERE; 284 default instances, 9,911 distinct
  exhaustive keys). Proved by its extent key: `ERA:applied/illegal` is gone from the pinned diff
  in every tier and both modes — default A 243 · S 50; exhaustive A 9,392 · B 992 · S 50, which
  is 10,434 moves — and `ERA:refused/illegal` rose by exactly those figures. Reproduced by hand in
  `tests/test_edge_erasure.py`, by both ways in.
- `it-plus-auto-closes-a-vertex-selection` (structure, DIFFERS; 381 default instances, 10,802
  exhaustive). A structure DIFFERS failure has no extent key of its own, so it is proved by its
  instances: all 381 default keys were re-run and none fails, and the default and exhaustive
  structure layers pass against a ledger without the entry, where a surviving failure would be
  reported as new. Reproduced by hand in `tests/test_iteration_copies_every_vertex.py`.
The nine that remain kept their instance lists and exhaustive counts unchanged.

**The pinned diff, read key by key.** In both modes only ERA and IT+ keys moved, with their
`not:…:refused` complements and the count of maps-bearing records. No `failed` cell appeared in
the soundness layer, no `applied/illegal` cell in the refusal layer, and no `refused/legal` cell
changed.
- ERA, exhaustive: the 10,434 moves left the soundness layer (A 11,186 → 7,622 checked
  exhaustively and 12,312 → 6,484 sampled; B 881 → 635, 2,109 → 1,394, and 273 → 240 too large to
  check) and the structure layer's `illegal` cells (A 1,237 and 8,155 with maps; B 137 and 855;
  S 39 and 11).
- Two more tier-B erasures went from applied to refused: on `peirce_law_commentary`, each of the
  two vertices of its `cites` edge named alone. The kernel does not judge them (a
  proposition-sorted name), so they sat in `B:ERA:egi-only:maps` (5 → 3) and in no refusal cell.
  They are the same enlargement, refused with the same offer.
- IT+: 12 default and 32 exhaustive tier-B moves went from applied to refused
  (`B:IT+:egi-only:maps` 35 → 23 and 157 → 125). See the quotation guard below. Nothing else of
  IT+'s moved: an iteration that used to be enlarged is still applied, and now produces the
  licensed result.

**The rejected rows of ERA and IT+ are at zero.** In the default run the kernel accepts 14,479 of
17,151 applied moves, rejects 2,542 and leaves 130 unjudged (17,456 / 14,089 / 3,225 / 142 before).
ERA's 293 rejected moves are now refused and no longer applied; IT+'s 390 are accepted. Every
remaining rejection is DC+'s, which is item 5's.

**An unsound erasure was reachable, and is closed.** At item 3's commit, ERA of the line alone on
`(P *x) ~[ (Q x) ]`, by the engine's own way in and by `POST /api/transform/apply`, returned
success and `~[ ]`: the closure reached into the negative cut and took `(Q x)` out of it, which no
erasure licenses. The protocol way refused the same selection for an unrelated reason, which is
why the calculus suite, whose ERA goes by the protocol, showed no soundness failure. Both ways
refuse it now, and a route test and an engine test hold it.

**A hole item 3 left in the quotation guard, found here and closed.** Item 3 made IT+ copy every
vertex a copied edge reaches, and left `IterationRule`'s quotation guard judging the selection
only. An edge on a quoting name could therefore be iterated, and the quoting name was copied
without its oval: a second proposition-sorted vertex that quotes nothing. At item 3's commit the
default run did this 12 times, all linked iterations by the engine's way on `forcing_forces` (8)
and `swan_third_tense` (4). The kernel abstains on IT± over a quotation-bearing graph, so the
moves were unjudged and nothing reported them; iterating as named then exposed the same hole on
the protocol's way. The guard now judges what will be copied — the selection and the vertices its
edges bring — and those moves are refused (the 12 and 32 above). One consequence outside the
calculus suite: the correspondence suite's exhaustive IT+ sweep skips `forcing_forces` ("no IT+
site accepted"), where at item 3 it passed on those unlawful copies; the sweep reaches 28 of the
52 UoDs, from 29.

**Observed, not changed: a sorted name with no oval is still copied.** On
`peirce_law_commentary` 16 default-run IT+ moves (8 linked, 8 not) copy a proposition-sorted name
that has no oval — a mention of another UoD — together with its sort. It is not the apparatus the
guard protects, the kernel does not judge the moves, and before item 3 the vertex was reused, not
copied. Whether such a name may be copied is the author's to say.

**Tests that leaned on the closure.** Nine were passing because of it and were rewritten: the
held test item 2 left in `test_edge_erasure.py` (now the refusal, as planned); the dry-run test
of `test_certify_paths.py` and three examples in `test_calculus_certify.py`, which used the
auto-closed erasure as their example of a kernel rejection and now use a stand-in that depends on
no engine defect; the whole-unit erasure of `test_rules_second_order.py`, which now names the edge
on the quoting name; two of `test_properties_rule_reversibility.py`; and
`test_rule_interaction.py`'s `test_iterate_source_auto_closes`.

**Not built, and the author's to weigh.**
- The IT− closure. `ITMinusInteraction` still closes its selection (`allow_expansion=True`,
  `for_erasure=True`). No ledger entry names it and it was not measured here; it goes with item 7.
- The workshop's "closes to N" note for the rules other than ERA and IT+ is unchanged.
- The offer is made in the workshop only. The engine route's refusal carries the wording and not
  a structured proposal.

**Outside the calculus suite** the full suite's non-accepted certificates number nine, as before,
differently made up: the two held erasures are gone with the test that held them, and two unjudged
iterations come from the new guard test, which iterates the neighbour of an edge on a quoting
name.

**Cost.** The kernel's checks took 433 s across 62,557 certificates in the full-suite run's main
process; the slowest single check was 4.63 s, a protocol INS on an 89-element graph. The full
suite took 62 min and the exhaustive pass 3 h 34 min, sharing the machine for the first hour; the
exhaustive pass evaluates 9,055 fewer maps-bearing structure records (175,432 → 166,377).

### 3.3g What Phase 3 item 5 built (2026-11-27)

The directive's fifth family: DC+ and its spot. Given a subject and a spot that was not the
subject's own area, the protocol ignored the spot and inserted the double cut in the subject's
area. Built on §4.2's resolution (refuse) and the author's ruling R4 (the no-argument default is
kept and recorded with what it enclosed). Figures below are from `tests/calculus_extent.json`,
`tests/test_calculus_certify.py`, one full-suite run with `ARISBE_CERTIFY_LOG` set and one
exhaustive pass, both on the same frozen tree.

**A spot that is not the subject's area is refused.** Dau Def 15.2 (p.164) inserts a double cut in
the context whose contents it encloses. `DCPlusInteraction`'s spot step now refuses a spot that
differs from the area its subject stands in, and the refusal names both areas and says what to do
instead ("Leave the spot out, or select …"). A spot equal to the subject's area changes nothing; a
spot with no subject is still an empty double cut there. The workshop's apply route and its dry
run answer `RULE_PRECONDITION_FAILED` with `step_id: select_area`. Checked in a browser on
`sowa_cat_on_mat`: a DC+ applied, then a second with the new cut as its spot refused with the
message and nothing changed.

**A step that is given and found invalid refuses the move.** Found while building the refusal, and
the same family: the move performed was not the move named. `DCPlusInteraction` is the only
interaction with optional steps, and `RuleInteraction.apply` asked only whether the *required*
steps were valid. So a DC+ subject the protocol had itself found invalid — standing in two areas,
or naming an element that does not exist — was dropped, and the rule was applied to what was left:
an empty double cut at the spot, or, with no spot, the whole sheet wrapped. An unknown spot was
dropped the same way. The workshop route did this for a user; the calculus suite never saw it,
because its driver asserts every step and reads an invalid one as a refusal. `apply` now refuses
when any step that was given is invalid, and both workshop routes stop at the first invalid step,
optional or not. No other interaction has an optional step, so nothing else changes behaviour.

**R4: the default is kept, and the recorded step names what it enclosed.** With neither subject
nor spot DC+ still wraps the whole sheet. The certificate already named the enclosed selection
(`calculus_certify.name_move`); the recorded chain step did not. `dc_plus_default_enclosure` says
what such a move encloses, and `ProofChain.apply` and the workshop's apply route add it to the
step's parameters as `enclosed_elements` (the empty list on a blank sheet). A step that names its
subject or its spot records those and nothing more. Replay ignores the key. The corpus's 16
recorded DC+ steps are untouched: two of them are the default (`peirce_law`,
`theorem_praeclarum`) and carry no `enclosed_elements`; all 16 replay to their recorded states and
are accepted, as before. Phase 4 regenerates them, after asking.

**One ledger entry is retired; eight remain,** all in the refusal layer.
`dc-plus-ignores-target` (refusal, SEVERE; 2,478 default instances, 22,366 distinct exhaustive
keys). Proved by its extent key: `DC+:applied/illegal` is gone from the pinned diff in every tier
and both modes — default A 465 · B 1,906 · S 171, which is 2,542 moves; exhaustive A 8,149 · B 14,688 · S 171, which is 23,008 moves —
and `DC+:refused/illegal` rose by exactly those figures. All 2,478 default instances were re-run
and none fails. Reproduced by hand in `tests/test_double_cut_spot.py`, where the kernel judges the
move illegal and the protocol refuses it. The eight that remain kept their instance lists and
exhaustive counts unchanged.

**The pinned diff, read key by key.** In both modes only DC+ keys moved, with their
`not:DC+:refused` complements and the count of maps-bearing records. No `failed` cell appeared in
the soundness layer, no `applied/illegal` cell in the refusal layer, and no `refused/legal` cell
changed.
- Default: the 2,542 moves left the soundness layer and the structure layer's `illegal` cells
  (A 176 and 289 with maps; B 737 and 1,169; S 90 and 81).
- Sixty-eight more went from applied to refused in the default run: DC+ with a mismatched spot on
  a quotation-bearing graph, which the kernel does not judge (`B:DC+:egi-only:maps` 77 → 10,
  `S:DC+:egi-only:maps` 2 → 1). They are the same move, refused for the same reason.
- Exhaustive: the same shape at full extent. The 23,008 moves left the soundness layer and the
  structure layer's `illegal` cells (A 1,940 and 6,209 with maps; B 5,890 and 8,798; S 90 and
  81), and 193 unjudged moves on quotation-bearing graphs went from applied to refused with
  them (`B:DC+:egi-only:maps` 215 → 23, `S:DC+:egi-only:maps` 2 → 1). Of the 23,201 records
  that left the soundness layer, 11,819 had been checked over every structure, 10,084 sampled
  and 1,298 were too large to evaluate.

**The kernel rejects nothing in the default run.** It accepts 14,479 of 14,541 applied moves and
leaves 62 unjudged (17,151 / 14,479 / 2,542 / 130 before): the 2,542 rejected moves and the 68
unjudged ones are refused and no longer applied. `CERTIFIED_DEFAULT` has no `rejected` row. That
left Phase 2's gate comparing two empty sets on every run, so its bite is now held separately:
`test_the_gate_bites_on_a_departure_built_by_hand` rebuilds the retired departure by hand, shows
that the kernel rejects it and the refusal layer scores it SEVERE, and that the gate's comparison
is quiet only when both say so.

**The two web routes agree.** §3.3a's first finding was that the workshop route applied a DC+ with
a mismatched spot and `POST /api/transform/apply` refused it. Both refuse it now, and
`tests/test_certify_paths.py` holds the agreement where it held the disagreement. (The same
finding's ERA case was closed by item 4.) One difference remains and is not a departure: named a
target and no subject, the engine's own way wraps the whole contents of the target, where the
protocol inserts an empty double cut there. Each is a double-cut insertion, and the certificate
names the selection actually enclosed and is accepted.

**Tests that leaned on the defect.** `test_the_two_web_routes_disagree_and_the_certificates_say_so`
recorded the defect and is replaced by the agreement. Three in `test_calculus_certify.py` assumed
the default run holds rejections (a non-empty comparison, a `rejected` status among the tallies,
and the pinned rows) and were reworked as above. One route test's dry run had been producing a
rejected certificate unnoticed — a DC+ naming an unknown element, dropped and applied as a
whole-sheet wrap — and now produces a refusal.

**Not built, and the author's to weigh.**
- The engine way's convention above (a target with no subject wraps the target's contents).
- The stored default steps without `enclosed_elements`, until Phase 4.
- The refusal of an invalid given step is the base class's, so it holds for any interaction that
  later gains an optional step.

**The gate's correspondence clause.** `tests/test_double_cut_spot.py` lays out with ELK, attests
and reads back from the drawing each form DC+ still performs: a subject on the sheet, a subject in
a cut with its own area as the spot, an empty double cut in a cut and on the sheet, and the
whole-sheet default.

**Outside the calculus suite** the full suite's non-accepted certificates number seven, from nine:
the two that are gone were DC+ rejections, the dry run above and the test of the two routes.

**Cost.** The kernel's checks took 387 s across 59,949 certificates in the full-suite run's main
process; the slowest single check was 1.39 s, a CONSTANT_IDENTITY judgement on a 190-element
graph. The full suite took 61 min and the exhaustive pass 2 h 59 min, on a machine shared throughout —
with each other for the first hour and with item 6's pre-checks after it; the exhaustive pass
evaluates 15,281 fewer maps-bearing structure records.

### 3.3h What Phase 3 item 6 built (2026-11-27)

The directive's sixth family: a cut named together with what is in it. Four rules refused such a
selection through the protocol — DC+, ERA, IT+ and IT− — though it names exactly what the cut
alone names. Built on §4.3's resolution (normalise). Figures below are from
`tests/calculus_extent.json`, `tests/test_calculus_certify.py`, one full-suite run with
`ARISBE_CERTIFY_LOG` set and one exhaustive pass, both on the same frozen tree.

**A cut names everything in it.** Dau Def 12.10 (p.134): a subgraph that contains a cut contains
the whole area of that cut, and of every cut inside it. So `{c}` and `{c, x}` with `x` anywhere
inside `c` are one subgraph named twice. `subgraph_closure_validator.top_elements` returns a
selection without what its own cuts already bring, and every rule that takes a subgraph now reads
its selection through it:
- the protocol's `DCPlusInteraction`, `ERAInteraction`, `ITPlusInteraction` and
  `ITMinusInteraction` (one helper, `rule_interaction._named`);
- the engine's `DoubleCutInsertionRule`, `ErasureRule`, `IterationRule` and `DeiterationRule`.
DC− takes a pair of cuts and not a subgraph, and is unchanged. An element inside a cut that is
*not* named is still refused: a selection may be redundant, it may not reach into an area it does
not take whole.

**Four ledger entries are retired; four remain,** all in the refusal layer:
`heavy-dot-negative-only`, `ins-edge-has-no-entry-point`, `it-minus-strictly-enclosing-only` and
`move-branches-tries-one-direction-only`.
- `dc-plus-refuses-a-cut-named-with-its-contents` (322 default instances, 5,824 exhaustive keys),
- `era-refuses-a-cut-named-with-its-contents` (303; 6,158),
- `it-plus-refuses-a-cut-named-with-its-contents` (511; 7,540),
- `it-minus-refuses-a-cut-named-with-its-contents` (none at default bounds; 18).
Proved by the extent keys: `refused/legal` fell to zero for DC+, ERA and IT+ in every tier where
it stood, and `applied/legal` rose by the same figure — default DC+ A 151 · S 174, ERA A 147 · S 159, IT+ A 155 · S 359, which is 1,145 moves (tier B held none); exhaustive DC+ A 4,783 · B 1,018 · S 174, ERA A 4,629 · B 1,518 · S 159, IT+ A 5,217 · B 2,127 · S 359, which is 19,984 moves.
Reproduced by hand, one case per rule, in `tests/test_cut_named_with_its_contents.py`.

**The tier-A IT− residue, investigated.** The directive asked what the tier-A remainder of the
IT− entry is. It is eight moves on four graphs, each a pair of twin cuts on the sheet —
`~[ (p) ] ~[ (p) ]`, `~[ *x ] ~[ *y ]`, `~[ "a" ] ~[ "a" ]`, `~[ "b" ] ~[ "b" ]` — where one twin
is named with its contents. Named by the cut alone the same deiteration is refused with "No
enclosing areas found": the original stands in the candidate's own context, which is item 7's
restriction and not a naming question. With the normaliser the two namings are one move, so those
moves are now classified by `it-minus-strictly-enclosing-only` (516 exhaustive keys, from 512)
and item 7 retires them with the rest. At the exhaustive bounds tier B's `IT-:refused/legal` fell 18 → 4 and its `applied/legal` rose 19 → 33: fourteen deiterations of a cut named with its contents whose original stands in an enclosing context are now performed. Tier A's cell is unchanged at 891, the twins among them.

**What the engine's own way was doing,** found while reading its four rules against the same
definition. `POST /api/transform/apply` reaches these directly; the calculus suite's protocol
driver does not, which is why none was in the ledger. All are closed by the one normaliser.
1. *IT− given a cut and part of its contents* matched the part against a source and then erased
   the whole cut. Applied, and rejected by the kernel ("no source of which this is a copy"): a
   deiteration of more than had a copy. It now judges the whole cut, and refuses unless all of it
   has an original.
2. *IT− given a cut alone* was refused; the engine wanted the contents listed. The reverse of the
   protocol's refusal, and now neither refuses.
3. *IT+ of elements standing in two areas* copied those in one area and silently dropped the
   rest. Applied, and rejected by the kernel ("the selection spans several contexts"). Refused
   now, citing Def 15.2 (p.166): the elements must stand in one area, a cut bringing its contents.
4. *DC+ of a cut named with its contents* was refused.
5. *ERA* admitted an element directly inside a selected cut and refused one any deeper.

**A consequence for the quotation extension (B-min), which the kernel does not judge.** The
protocol hands a rule its selection with the contents of its cuts. The quotation guard read those
contents as a reach inside the oval, so the protocol refused to erase a whole exhibit (oval, name
and the edge on the name) and refused to erase a plain cut holding one — both of which the
engine's own way performed, and both of which the extension's own rule allows ("ERA takes the
whole exhibit or nothing"). The guard now reads the selection through `top_elements`, and the two ways agree:
twelve more unjudged moves are applied in the default run — nine erasures (`B:ERA:egi-only:maps`
3 → 8, `S:ERA:egi-only:maps` 0 → 4) and three double cuts (`S:DC+:egi-only:maps` 1 → 4). Half an exhibit, and quoted ink without its oval, are refused as before. This is a
change of behaviour in the author's extension and not in Dau's calculus; it is reported to the
author and reverts on their word.

**The pinned diff, read key by key.** Only DC+, ERA, IT+ and IT− keys moved, in either mode. *Refusal:* the figures above, and nothing else. *Structure and soundness* rose by the same moves and by the unjudged ones beside them, and each rule's `not:…:refused` count fell by the sum. Default: the 1,145, and the twelve unjudged moves on graphs that carry the quotation maps (`B:ERA:egi-only:maps` 3 → 8, `S:DC+:egi-only:maps` 1 → 4, `S:ERA:egi-only:maps` 0 → 4); maps-bearing records 9,374 → 10,115. Exhaustive: the 19,984, the fourteen IT− moves in tier B, and 167 unjudged moves on graphs that carry the quotation maps — tier B DC+ 59 (`egi-only:maps` 23 → 82), ERA 87 (3 → 90) and IT+ 14 (125 → 139), tier S DC+ 3 and ERA 4; eleven of tier B's new erasures leave a graph too large for the soundness check and are counted so (`B:not:ERA:too-large` 240 → 251); maps-bearing records 151,096 → 165,890. An iteration of a cut that encloses a quotation is still refused, by both ways in. No `failed`, `applied/illegal` or `not-an-EGI` cell appeared in either mode.

**Certificates, default run.** The kernel accepts 15,624 of 15,698 applied moves and leaves 74
unjudged (14,541 / 14,479 / 0 / 62 before): 1,145 more accepted, 12 more unjudged, and still none
rejected. `CERTIFIED_DEFAULT` gained no row.

**Tests.** `tests/test_cut_named_with_its_contents.py` (33 tests): the normaliser itself, held to
the kernel's own `tops(expand(…))` on every selection of up to three elements; each of the four
rules by the protocol and by both ways in, with the same result however the cut is named; the
five engine-way findings above; the quotation cases; and the gate's correspondence clause — each
rule's result laid out by ELK, attested and read back from the drawing. Route tests hold the same
at `POST /api/transform/apply` (three) and in the workshop (two).

**Not built, and the author's to weigh.**
- Whether erasing a whole exhibit through the protocol should stand (above).
- IT− still finds an original only in a strictly enclosing context: item 7.

**Outside the calculus suite.** The full suite's non-accepted certificates number thirteen, from
seven: the six new ones are this item's own quotation cases, unjudged, three by each way in.

**Cost.** The kernel's checks took 402 s across 61,346 certificates in the full-suite run's main
process; the slowest single check was 0.47 s, a CONSTANT_IDENTITY judgement on a 197-element
graph. The full suite took 63 min and the exhaustive pass 3 h 18 min, on a machine shared
throughout — with each other, and with item 7's pre-checks.

### 3.3i What Phase 3 item 7 built (2026-11-27)

The directive's seventh family: IT− finds originals in the candidate's own context. Built on §4.3's
resolution (conform). Figures below are from `tests/calculus_extent.json`,
`tests/test_calculus_certify.py`, one full-suite run with `ARISBE_CERTIFY_LOG` set and one
exhaustive pass, both on the same frozen tree.

**The candidate's own area is searched.** Iteration copies a subgraph into any context
c ≤ ctx(G0), c = ctx(G0) included (Dau Def 15.2, p.164, 166), so a copy may stand beside its
original, and deiteration erases what iteration could have inserted. `ITMinusInteraction` and
`DeiterationRule` looked for the original in strictly enclosing areas only; both now search the
candidate's own area first and then each area enclosing it. An original in the candidate's own
area is a different subgraph — it shares no element with the candidate — since every subgraph is
isomorphic to itself. Nothing is its own original: `(Rain)` alone is refused, and so are both of
two twins named together.

**One ledger entry is retired and one provisional entry takes its residue; four remain,** all in
the refusal layer: `heavy-dot-negative-only`, `ins-edge-has-no-entry-point`,
`move-branches-tries-one-direction-only` and the new one below.
`it-minus-strictly-enclosing-only` (35 default instances, 516 exhaustive keys): in the default
run `IT-:refused/legal` is gone from the pinned diff (A 60 · B 4) and `applied/legal` rose by the
same. At the exhaustive bounds `A:IT-:refused/legal` fell from 891 to 42 and `B:IT-:refused/legal` (4) is gone, `applied/legal` rising by the same 849 and 4 (A 76 → 925, B 33 → 37); the 42 left are the entry below. No `applied/illegal` cell appeared. Reproduced by hand in
`tests/test_deiteration_in_its_own_context.py`, on the sheet and inside a cut. With it the
tier-A residue item 6 handed on is closed: a twin cut on the sheet is deiterated however it is
named.

**The residue is a question about the kernel, not about the engine.**
`it-minus-source-vertex-is-the-line-the-candidate-shares` (refusal, INCOMPLETE, PROVISIONAL; no
default instance, 33 exhaustive keys, 42 moves, all in tier A). On `*x *y (P x) (P x)` take the
candidate `{y, one (P x)}`. `legal()` finds it a source, `{x, the other (P x)}`: it matches
element by element and lets each hook of a candidate edge reach either the copy of the source's
vertex or the very same vertex, so `y` may stand for `x` while the candidate's edge hooks `x`
itself. No single iteration inserts that candidate — a copy of `{x, (P x)}` hooks its own vertex
— and the engine, which wants the candidate isomorphic to its original, refuses it. The same
graph is reached in two accepted steps: erase the isolated vertex, deiterate the edge. Until
this item the moves were refused for the other reason and sat in the retired entry. The kernel
was not changed, and the engine was not made to perform the move: which of the two is right is
part of R13, below. The gate's first clause is therefore met in the default run and short by
these 42 moves at the exhaustive bounds, and says so here.

**IT− takes its candidate as named (R3).** Found because the same search now meets it. The
protocol closed an IT− selection and deiterated the closure, a larger erasure than the one named
and one the kernel rejects as the move named. The suite had never met it — the pinned extent held no
`IT-:applied/illegal` cell in either mode — because with only enclosing areas searched the
smallest instance has five elements (a cut, two lines, two edges), one more than tier A
enumerates. Beside its original the instance has four. Two forms, both through the workshop:
- *A line named without its edges.* On `*y (P y) ~[ *x (P x) ]`, `x` named alone, the protocol
  erased `x` and `(P x)`. Refused now with the closure offered, as ERA refuses it.
- *An edge named alone whose line stands beside it.* On `(P *a) ~[ (P *b) ~[ (Q *c) ] ]`, the
  inner `(P b)` named alone, the protocol added `b` and erased both. Iteration of `(P a)`
  inserts the edge with a line of its own, and that pair is the copy; the edge alone is a copy
  only of an edge on the very same line. Refused now, and when the edge with the lines beside it
  is a copy of an original found, that selection is offered (`proposed_selection`). An edge
  takes none of its vertices, as in ERA (Def 15.2, p.165).
The engine's own way already took the selection as named in both.

**The step answers what the rule will do.** The protocol's step called any structural match an
original and left the copy condition (each edge reaching the same lines, p.166) to the rule at
apply, so a step could answer "ready" and the apply refuse, and the workshop highlight an
original that was none. With the candidate's own area searched such neighbours are common. The
step now applies the rule's own condition, and the workshop's closure preview asks the
interaction, as it does for IT+.

**The engine's own way wants the candidate in the area named for it.** `DeiterationRule`
searched from the area it was handed. With that area itself searched, a wrong one would find a
wrong original; the rule refuses a candidate that does not stand there.

**Tests that leaned on the defect.** Eight tests named an edge alone and passed because the
protocol added its line unasked: three in `test_beta_proof_exercises.py` and five in
`test_epg_exemplar_scripts.py` (six calls). Each now names the closed copy — the edge with the
lines standing in its own area. The corpus's eight recorded IT− steps did not lean on it: all
replay to their recorded states and are accepted. Item 6's
`test_a_twin_on_the_sheet_is_still_refused_for_another_reason` held the refusal this item
removes and is turned round.

**The pinned diff, read key by key.** Only IT− keys moved, in either mode. *Refusal:* the figures above, and nothing else — `IT-:refused/illegal` is the same in every tier, so no move the kernel calls illegal was newly performed. *Structure and soundness* rose by the same moves and by the unjudged ones beside them, and `not:IT-:refused` fell by the sum. Default: the 64 (A 60 · B 4), and six moves in tier A the kernel does not judge (`A:IT-:egi-only` 0 → 2, `egi-only:maps` 0 → 4); `A:IT-:exact` 1 → 19, `exact:maps` 2 → 44, `B:IT-:exact:maps` 0 → 4; the soundness layer checks tier A's 66 over every structure for 58 and by sample for 8, and tier B's four over every structure; maps-bearing records 10,115 → 10,165. Exhaustive: the 853 (A 849 · B 4), and 93 more moves in tier A the kernel does not judge (`egi-only` 1 → 24, `egi-only:maps` 2 → 72; 96 in all); `A:IT-:exact` 28 → 255, `exact:maps` 48 → 670, `B:IT-:exact:maps` 8 → 12; the soundness layer checks tier A's 942 over every structure for 714 and by sample for 228, and tier B's four two and two; maps-bearing records 165,890 → 166,586. The 96 unjudged moves were classified one by one: each candidate is a single identity edge that reaches a vertex outside itself — 78 loops on one vertex and 18 edges between two — and the kernel gives the same reason for all of them, Def 15.2's Θ clause. Every one passes the soundness layer. No `failed`, `applied/illegal` or `not-an-EGI` cell appeared in either mode.

**Certificates, default run.** The kernel accepts 15,688 of 15,768 applied moves and leaves 80
unjudged (15,698 / 15,624 / 0 / 74 before): 64 more accepted and 6 more unjudged, none rejected.
The six unjudged are one shape, `*x (= x x) (= x x)` and the same on a name: one of two identity
loops on one vertex. The candidate is an identity edge reaching outside itself, which is where
the kernel does not model Def 15.2's Θ clause; the soundness layer checks all six and finds each
an equivalence.

**The IT− mirror, measured — a question for the author (R13).** §3.3e left this for item 7. A
deiteration whose candidate *shares a line* with its original: the candidate's edge hooks a
vertex outside the candidate, and the original hooks that same vertex. The kernel accepts it as
one IT− step. For IT+ the author ruled the matching form conformed (R11): a copy that reuses a
vertex standing in the subgraph's own context is not one step of the rule but a derived rule.
Item 7 does in the candidate's own context what the engine already did in a deeper one, and
changes neither. Measured:
- Default run, 76 applied IT− moves: 56 erase a closed copy (52 beside the original, 4 deeper);
  20 share a line whose vertex stands in the original's own context (18 beside it, the six
  unjudged loops among them, and 2 deeper); none shares only a line from a context enclosing the
  original's.
- The corpus's eight recorded IT− steps: 3 closed (`crowded_modus_ponens`,
  `hypothetical_syllogism`, `theorem_praeclarum`), 4 share a line in the original's own context
  (`beta_converse_mp`, `beta_modus_ponens`, `group_identity` twice), 1 shares only an enclosing
  line (`barbara`).
Conforming would make the shared-line form a derived rule and needs the kernel to judge IT− with
the Θ clause — the identity edges erased with the copy — which it leaves unjudged today. It
would also settle how an edge named alone is read: as the edge (the kernel's reading, and now
the protocol's) or as the subgraph the edge generates (how IT+ reads its source).

**Not built, and the author's to weigh.**
- R13, above.
- The engine route's refusal carries the wording and not a structured proposal, as for ERA.

**The gate's correspondence clause.** `tests/test_deiteration_in_its_own_context.py` lays out
with ELK, attests and reads back from the drawing what each newly performed deiteration leaves.

**Outside the calculus suite.** The full suite's non-accepted certificates outside the calculus suite number thirteen, as after item 6, and are the same thirteen: one deliberate rejection, six unjudged erasures in item 6's quotation cases, two unjudged iterations, and four on the world-scroll's road. Across the whole run 61,369 certificates were accepted (61,256 after item 6), 92 unjudged (86), 3 rejected and 1 crashed in the kernel — the last four deliberate test cases, unchanged.

**Cost.** The kernel's checks took 524 s across 61,465 certificates in the full-suite run's main process (402 s across 61,346 after item 6). The slowest single check took 18.5 s, an INS judgement on an 89-element graph, where item 6's slowest was 0.47 s; the machine was running three other jobs at the time. It was not reproduced and is not explained — recorded for Phase 4, where kernel time starts to matter. The full suite took 66 min and the exhaustive pass 3 h 21 min, on a machine shared throughout — with each other, and with the pre-checks of items 8 to 10.

**Repaired 2026-11-28: the search for an original ranged over the candidate.** Found by item 9's
exhaustive pass, which did not finish: it was stopped after 16 h 57 min, in the fourth of its
ten tests, where the passes of items 7 and 8 took 3 h 21 min and 3 h 18 min. The cause is this
item's. To find an original in the candidate's own area the rule searched everything in that
area, the candidate included, and discarded afterwards each image that shared an element with
it. For a cut standing on the sheet that is a search for the cut inside itself: every way its
contents match one another is found, and thrown away. Before this item a candidate on the sheet
was refused without a search, there being no enclosing area.
- *Where.* `peirce_order_1881:s2`, `s3` and `s4`: chain states of 37, 47 and 57 elements, each
  one cut on the sheet. Only the exhaustive mode reaches them — the default tier takes current
  graphs, and `peirce_order_1881:current` has 71 elements, over the 64-element ceiling of
  `calculus_run.ENGINE_PATTERN_CEILING`. The moves are IT− of that cut, named alone or with one
  of its contents (item 6 reads the second as the first).
- *Measured* by a per-move timer over tier B's exhaustive enumeration — the kernel's judgement,
  the application and the structure layer, 333,778 moves, under six hash seeds (scratch scripts,
  not in the tree). 58 moves ran past 20 s under seed 1 and 9 under seed 2; 55 and 21 took
  between 2 and 7.5 s under seeds 3 and 5; none was slow under seeds 4 and 6. Every one is an
  IT− on those three graphs, and one reproduced alone under seed 1 was inside
  `ITMinusInteraction.validate_step` → `find_isomorphic_subgraphs` → the VF2 matcher. How long
  such a search takes when left alone was not measured. The exhaustive passes of items 7 and 8
  ran under seeds that did not stall.
- *The repair.* `GraphIsomorphismEngine.find_isomorphic_subgraphs(…, disjoint=True)` leaves the
  target out of the graph that is searched; `ITMinusInteraction` and `DeiterationRule` ask for
  it and no longer filter afterwards. The answer is the same: an image is matched on its own
  elements and the edges among them, and the encoding gives a node no attribute that depends on
  its neighbours. Held by test — on every stress graph and every unit of it, the search that
  leaves the target out returns exactly the images of the full search that share no element with
  it. The default calculus suite passes on the repair alone with no pinned count moved.
- *After it.* The same sweep on the repaired code (without item 9: 317,326 moves): no move
  slower than 2 s under any of the six seeds.
- *The ceiling, for the author.* `ENGINE_PATTERN_CEILING` keeps out of the run every IT− move
  whose selection expands past 64 elements (9 by default, 239 in the exhaustive mode), because
  the search did not finish on them. With the candidate left out and the ceiling lifted, all
  17,231 IT− moves of exhaustive tier B finished, none slower than 2 s, under three seeds. The
  ceiling is left in place: lifting it changes the pinned extent.
- *Seventeen tests added* to `tests/test_deiteration_in_its_own_context.py`, written first and
  seen to fail. The repair was measured on one tree with item 9 (§3.3k): one full suite, and one
  exhaustive pass run under hash seed 1, a seed the stall had been reproduced under, which
  finished in 3 h 44 min.
- *One of the seventeen was corrected after that measurement.* On `*x (P x) ~[ ~[ (P x) ] ]` it
  took "the last `P` edge" by minted id, so from run to run it tested the inner edge (a copy,
  deiterated) or the outer (refused), judged by the kernel and passing either way. Found
  because the full suite's IT− certificates came to one fewer than the tests issue alone. Each
  case now names its element by where it stands and carries the kernel's verdict written down.
  The file was re-run alone afterwards; the full suite was not.
- The process lesson is CLAUDE.md's standing caution 9.

### 3.3j What Phase 3 item 8 built (2026-11-27)

The directive's eighth family: vertex insertion in any context. Built on §4.3's resolution
(conform). Figures below are from `tests/calculus_extent.json`,
`tests/test_calculus_certify.py`, one full-suite run with `ARISBE_CERTIFY_LOG` set and one
exhaustive pass, both on the same frozen tree.

**A vertex is inserted wherever it is asked for.** Dau Def 15.2 (p.164): "An isolated vertex may
be inserted in arbitrary contexts"; the formal clause (p.166) puts no condition on ctx(v).
`HeavyDotInsertionRule` — the engine's `HEAVY_DOT`, the one way a vertex is inserted — refused
every positive context, the sheet included. The polarity test is gone. What it still refuses is
an area the graph does not have and, by the quotation extension, any area of a quotation, at any
depth. The rule is an equivalence, unlike INS: a heavy dot alone says that something exists, and
Dau's structures have non-empty universes.

**One ledger entry is retired; three remain (`ins-edge-has-no-entry-point`, `move-branches-tries-one-direction-only` and the provisional `it-minus-source-vertex-is-the-line-the-candidate-shares`).** `heavy-dot-negative-only` (511 default
instances, 3,140 exhaustive keys): `VERTEX_INS:refused/legal` is gone from the pinned diff in
every tier and `applied/legal` rose by the same — default A 221 · B 276 · S 16, which is 513
moves; exhaustive A 2,545 · B 583 · S 16, which is 3,144 moves. No `applied/illegal` cell appeared. Reproduced by hand in
`tests/test_vertex_insertion_in_any_context.py`.

**One move, one vertex.** Found while reading the rule. Every vertex it inserted had the id
`heavy_dot_vertex`. A second insertion into the same area reported success and returned the
graph it was given — applied, and rejected by the kernel ("the result differs from the licensed
change"). A second insertion into another area was refused by the core ("Areas of … must be
disjoint"), since it asked for one vertex in two areas. Neither was in the ledger: no graph the
suite enumerates holds that id. The id is minted from the graph now (`_fresh_id`), as the
constant rules of item 1 mint theirs, so the same move on the same graph still names the same
vertex.

**Who calls it.** `derived_rules.universal_generalization` inserts its vertex in a negative
context and is unchanged. The rule is reached by `apply_rule` and the door's "engine" way.

**Tests that held the restriction.** `test_chapter15_formal_calculus.py` pinned the refusal of a
positive area and says so in its heading; that test is turned round.
`test_calculus_refusal.py` held the retired entry's classifier to its reason and that test is
removed with a note. `test_calculus_ledger.py` used the entry's id as its example of a real
classifier and now uses another.

**The pinned diff, read key by key.** Only VERTEX_INS keys moved, in either mode. *Refusal:* the figures above, and nothing else. What the rule still refuses is the quotation apparatus, which the kernel does not judge (default B 6 · S 1; exhaustive B 9 · S 1), unchanged. *Structure:* every newly applied move is `exact` — the result is the one the kernel licenses. Default: `A:VERTEX_INS:exact` 38 → 96 and `exact:maps` 62 → 225; tier B 131 → 288 and 60 → 179; tier S 9 → 22 and 2 → 5; maps-bearing records 10,165 → 10,450. Exhaustive: tier A 274 → 741 and 899 → 2,977; tier B 221 → 513 and 133 → 424; tier S as in the default run; maps-bearing records 166,586 → 168,958. *Soundness* holds each applied move to an equivalence. Default: tier A's 321 over every structure for 256 and by sample for 65; tier B's 467 over every structure for 121, by sample for 79, and 267 are too large to check (126 before); tier S's 27 over every structure. Exhaustive: tier A's 3,718, 2,342 and 1,376; tier B's 937, 381 and 383, with 173 too large (86 before); tier S's 27. `not:VERTEX_INS:refused` fell by the retired moves in both layers. No `failed`, `applied/illegal` or `not-an-EGI` cell appeared in either mode.

**Certificates, default run.** The kernel accepts 16,201 of 16,281 applied moves and leaves 80
unjudged (15,768 / 15,688 / 0 / 80 before): 513 more accepted, none rejected, none unjudged.

**The gate's correspondence clause.** `tests/test_vertex_insertion_in_any_context.py` lays out
with ELK, attests and reads back a heavy dot on the sheet beside other ink, in a negative cut,
in a positive cut, two on the sheet, and one in an empty inner cut.

**Not built, and the author's to weigh.** The workshop and the web route do not offer this
rule. There a lone line is scribed only by INS, and so only in a negative context.

**Outside the calculus suite.** The full suite's non-accepted certificates are those of item 7, row for row: 92 unjudged, 3 rejected and 1 crashed in the kernel, the last four deliberate test cases. Two accepted rows moved, and 61,910 certificates were accepted where 61,369 were after item 7. Accepted vertex insertions went 304 → 842: the default run's 513 and 25 outside it, 23 of them this item's worked cases. Accepted vertex erasures went 50 → 53, the three in the same file.

**Cost.** The kernel's checks took 402 s across 62,006 certificates in the full-suite run's main process (524 s across 61,465 after item 7). The slowest single check took 0.72 s, a CONSTANT_IDENTITY judgement on a 195-element graph. Item 7's 18.5 s check did not recur: this run shared the machine with one other job, item 7's with three. It reads as a stall; it was not reproduced. The full suite took 64 min and the exhaustive pass 3 h 18 min, sharing the machine with each other.

### 3.3k What Phase 3 item 9 built (2026-11-28)

The directive's ninth family: INS_EDGE as its own entry point. Built on §4.3's resolution.
Figures below are from `tests/calculus_extent.json`, `tests/test_calculus_certify.py`, one
full-suite run with `ARISBE_CERTIFY_LOG` set and one exhaustive pass, both on the same frozen
tree. That tree held this item and the IT− search repair together (the addendum to §3.3i): the
item was built on 2026-11-27, its first exhaustive pass did not finish, and the two were
measured as one on 2026-11-28. The exhaustive pass ran under `PYTHONHASHSEED=1`, a seed the
stall had been reproduced under.

**An edge is inserted onto vertices already there.** Dau Def 15.2 (p.165) defines erasing an
edge e from ctx(e) with V^(e) := V — every vertex stays — and says "G is derived from G^(e) by
inserting the edge e into the context c"; the rule allows it when c is negative. Nothing
performed that move: INS takes content that stands alone, and standalone content cannot name a
line of the host. `formal_transformation_rules.EdgeInsertionRule`, the engine's `INS_EDGE`,
takes the target area, the relation's bare name and the vertices by id in argument order
(`TransformationContext.edge_vertices`; a vertex may recur; `=` is the identity relation). It
refuses a positive context; a vertex whose context does not enclose the target (Def 12.5,
p.125); a name at another arity than it has, identity being binary (Def 12.6–12.7, p.126); no
vertex at all, which is INS's; and, by the quotation extension, a target inside a quotation or a
hook on a quoting name. An edge together with a new vertex of its own is not this rule: it is a
vertex insertion and then an edge insertion.

**Two changes in the kernel, for the author to see.** §4.3 says the kernel's `_ins_edge` already
judges this move. It judged whether a move was legal, for exactly one vertex, and built no
result, so a performed insertion would have been certified "unjudged: no licensed result is
built for INS_EDGE".
1. `_ins_edge` reads the selection as ν(e) — the edge's vertices in order, one or more — and the
   content as the relation name, and holds the two EGI conditions above. Dau's clause says "an
   edge e ∈ E", of any arity.
2. `add_edge` is the licensed result, and `expected` returns it for INS_EDGE: the graph with one
   more edge, of that name, on those vertices in that order, in the target.
The kernel imports nothing new (`tests/test_dau_kernel.py`).

**One ledger entry is retired; two remain (`move-branches-tries-one-direction-only` and the provisional `it-minus-source-vertex-is-the-line-the-candidate-shares`).** `ins-edge-has-no-entry-point` (8 instances, in
both modes, all tier S): `S:INS_EDGE:refused/legal` is gone from the pinned diff. The eight
moves, offered again by the vertex's id, are all applied and accepted. Reproduced by hand in
`tests/test_edge_insertion.py`.

**The suite now enumerates the rule.** The old generator wrote the edge as EGIF on the host's
bound label, which only tier S's parsed graphs carry, and offered legal candidates only: it
existed to count a gap. `calculus_rules.moves` now offers, in every area, every vertex once
(`P`), every ordered pair of vertices (`R`) and every unordered pair as an identity edge, legal
or not — so tiers A and B meet the rule for the first time, and a wrongly performed insertion
would be seen. Default run: 446 applied (A 246 · B 161 · S 39), every one legal and accepted;
2,851 illegal candidates refused (A 873 · B 1,928 · S 50); 208 not judged, on the quotation
apparatus. Tier B is a sample under its budget and says so (`B:INS_EDGE` skipped: 502,714).
Exhaustive: 6,326 applied (A 5,334 · B 953 · S 39), every one legal; 30,181 illegal candidates refused (A 15,897 · B 14,234 · S 50); 1,279 not judged, on the quotation apparatus (B 1,265 · S 14); tier B again a sample under its budget (`B:INS_EDGE` skipped: 516,346). No `applied/illegal` and no `refused/legal` cell in either mode.

**The door.** `certify` hands the engine the vertices in the order the act names them, and
`name_move` keeps that order in the certificate, where every other rule's selection is sorted.
`engine_apply` takes `edge_vertices` for the same reason.

**The pinned diff, read key by key.** Only INS_EDGE keys moved, in either mode, and the count of maps-bearing records with them. *Run:* the rule's moves went from tier S's 8 to default A 1,119 · B 2,283 · S 103 and exhaustive A 21,231 · B 16,452 · S 103; tier B is cut at its budget (skipped 502,714 by default and 516,346 in the exhaustive mode, 0 before, when the generator offered tier B nothing). *Refusal:* `S:INS_EDGE:refused/legal` 8 → gone in both modes; the applied, refused and unjudged figures above are all new keys. *Structure:* every applied move is `exact` — the result is the one the kernel licenses. Default: tier A 40 `exact` and 206 `exact:maps`; tier B 59 and 102; tier S 25 and 14; maps-bearing records 10,450 → 10,772. Exhaustive: tier A 769 and 4,565; tier B 305 and 648; tier S as in the default run; maps-bearing records 168,958 → 174,185. *Soundness* holds each applied move one way, an insertion not being an equivalence. Default: tier A's 246 over every structure for 228 and by sample for 18; tier B's 161 over every structure for 23, by sample for 99, and 39 are too large to check; tier S's 39 over every structure for 26 and by sample for 13. Exhaustive: tier A's 5,334, 3,747 and 1,587; tier B's 953, 81 and 865, with 7 too large; tier S as in the default run. `not:INS_EDGE:refused`, in both layers, counts the refused and the unjudged together: default A 873 · B 2,122 · S 64, exhaustive A 15,897 · B 15,499 · S 64, where tier S's 8 stood alone before. No `failed`, `applied/illegal`, `refused/legal` or `not-an-EGI` cell appeared in either mode.

**Certificates, default run.** The kernel accepts 16,647 of 16,727 applied moves and leaves 80
unjudged (16,281 / 16,201 / 0 / 80 before): 446 more accepted, none rejected, none unjudged.
`CERTIFIED_DEFAULT` gained one row, `INS_EDGE:accepted`.

**The gate's correspondence clause.** `tests/test_edge_insertion.py` lays out with ELK, attests
and reads back an edge on one outer line, on two, on one line twice, three cuts down, and an
identity edge.

**Not built, and the author's to weigh.**
- The workshop, the `RuleInteraction` protocol, `ProofChain` and `POST /api/transform/apply` do
  not offer this rule; it is reached by `FormalTransformationEngine.apply_rule` and the door's
  "engine" way.
- No derived rule yet inserts an edge with a new vertex of its own in one recorded act.
- Whether an edge may be inserted onto a quoting name is the quotation extension's question; it
  is refused.

**Outside the calculus suite.** The full suite's non-accepted certificates are those of item 8,
row for row: 92 unjudged, 3 rejected and 1 crashed in the kernel, the last four deliberate test
cases. 62,383 certificates were accepted where 61,910 were after item 8. One accepted row is
new, 466 edge insertions — the default run's 446 and 20 outside it, 16 of them this item's
worked cases and 2 the rule table's test. Two IT− rows rose, by 3 (the engine's way) and 4 (the
protocol's): deiterations the search repair's new tests perform. One of those tests chose its
edge by minted id and in this run fell on a candidate that is refused; its selection was fixed
after the run (the addendum to §3.3i), and with it the engine's row is one higher.

**Cost.** The kernel's checks took 400 s across 62,479 certificates in the full-suite run's main
process (402 s across 62,006 after item 8). The slowest single check took 0.52 s, an INS
judgement on a 182-element graph (0.72 s after item 8). The full suite took 67 min and the
exhaustive pass 3 h 44 min, sharing the machine with each other.

### 3.3l What Phase 3 item 10 built (2026-11-28)

The directive's tenth family, and the last of Phase 3: MOVE_BRANCHES tries both orientations.
Built on §4.3's resolution. Figures below are from `tests/calculus_extent.json`,
`tests/test_calculus_certify.py`, one full-suite run with `ARISBE_CERTIFY_LOG` set and one
exhaustive pass, both on the same frozen tree.

**Either vertex may be the one the hook leaves.** Dau Lemma 16.1 (p.169–171) takes two vertices
v_a, v_b with ctx(v_a) = ctx(v_b) and v_aΘv_b and moves a hook from v_a to v_b. Θ is symmetric
(Def 15.1, p.163) and the move names an unordered pair, so the lemma licenses the move when a
hook on either vertex qualifies. `MoveBranchesAlongLigatureRule` took the first vertex in
canonical order as v_a and asked only that one. On `*x (= x "a") (P x)` that is the name, whose
only edge is the identity edge joining it to the line, so the rule refused — though the hook of
`(P x)` may leave the line for the name. `_move_to_make` now asks the canonical orientation
first and the other only where the first has no hook to move, so every move the rule made before
it still makes, on the same hook.

**The side condition is unchanged.** No hook is moved off the identity edge that alone witnesses
v_aΘv_b (the lemma's proof, p.170–171). That is the move the engine made on this very shape
before `85d316c`, turning `*x (= x "a") (P x)` into `*x "a" (= x x) (P x)` and erasing the
assertion; the ledger entry warned against reaching it again by relaxing the condition, and
`tests/test_move_branches_either_way.py` holds that the witness stays where it is.

**One ledger entry is retired; one remains, the provisional `it-minus-source-vertex-is-the-line-the-candidate-shares`.** `move-branches-tries-one-direction-only` (no
default instance — the shape needs four elements — and 36 exhaustive moves counted INCOMPLETE, all tier A):
`A:MOVE_BRANCHES:refused/legal` (36) is gone from the exhaustive pinned diff, and
`A:MOVE_BRANCHES:applied/legal` rose by the same 36, from 123 to 159. The default run's pinned extent does not move, so the entry's key is read from the
exhaustive pass. Reproduced by hand in `tests/test_move_branches_either_way.py`.

**The pinned diff, read key by key.** Only MOVE_BRANCHES keys moved, all of them tier A's and all
in the exhaustive mode, and the count of maps-bearing records with them. The default diff is
empty. *Refusal:* `A:MOVE_BRANCHES:refused/legal` 36 → gone; `applied/legal` 123 → 159.
*Structure:* the 36 newly applied moves are labelled `postcondition` — the kernel calls the move
legal, builds no licensed result for this rule, and its postconditions carry the check — 4 of
them plain (14 → 18) and 32 `postcondition:maps` (109 → 141); maps-bearing records 174,185 →
174,217. *Soundness* holds each of the 36 as an equivalence: 27 over every structure (60 → 87)
and 9 by sample (63 → 72). `not:MOVE_BRANCHES:refused`, in both layers, fell by the same 36,
35,317 → 35,281. No `failed`, `applied/illegal`, `refused/legal` or `not-an-EGI` cell appeared in
either mode. One `refused/legal` cell is left in the pinned extent, `A:IT-:refused/legal` (42,
exhaustive only): the provisional entry's.

**Certificates, default run.** Unchanged: the kernel accepts 16,647 of 16,727 applied moves and leaves 80 unjudged, none
rejected. `CERTIFIED_DEFAULT` is as item 9 left it; its one MOVE_BRANCHES row is the single move
tier S's `theta-in-one-context` applies.

**The gate's correspondence clause.** `tests/test_move_branches_either_way.py` lays out with
ELK, attests and reads back three results of the move, the newly performed one among them.

**Who calls it.** The rule is reached through the door's "ligature" way and by
`chapter17_soundness_evaluation`; no workshop interaction offers it.

**Outside the calculus suite.** The full suite's non-accepted certificates are those of item 9,
row for row: 92 unjudged, 3 rejected and 1 crashed in the kernel, the last four deliberate test
cases. 62,396 certificates were accepted where 62,383 were measured after item 9. Two rows rose.
MOVE_BRANCHES by the door's "ligature" way went from 3 to 15: the twelve this item's worked
cases issue, counted by running that file alone. The engine's IT− row went from 27 to 28: the
repair test corrected after item 9's measurement (the addendum to §3.3i), measured here in a
full suite for the first time.

**Cost.** The kernel's checks took 404 s across 62,492 certificates in the full-suite run's main
process (400 s across 62,479 after item 9). The slowest single check took 0.59 s, an INS
judgement on a 257-element graph (0.52 s after item 9). The full suite took 66 min and the
exhaustive pass 3 h 32 min, sharing the machine with each other.

### 3.3m What R13's conformance built (2026-11-28)

Built on the author's ruling of 2026-11-28, "R13 -- conform" (§7), the mirror of R11. In effect
Phase 3's eleventh family, built after Phase 4's enforcement and before the corpus was
regenerated.

**The candidate of a deiteration is what one iteration inserts.** Def 15.2 (p.166) erases by
deiteration a subgraph that iteration "could have inserted", and one iteration copies every
vertex of the subgraph (R11). So beside `*x (P x)` it inserts `(P x′)` on a line of its own,
joined to `x` — if at all — by an identity edge the rule itself adds. A candidate `(P x)` hooked
onto the very line its original stands on is that copy *after a merge*: the inverse of iterate,
link and merge, and not one step.
- *The kernel* (`dau_kernel._it_minus`). An edge of the candidate may hook a vertex outside the
  candidate only where its source hooks that very vertex **and the vertex stands in a context
  that encloses the source's**. A vertex in the source's own context is part of the subgraph,
  and iteration copies it. Until the ruling the kernel accepted the shared vertex wherever it
  stood.
- *The Θ clause is judged.* The candidate may hold the identity edges iteration adds (p.166:
  F = {e_v,w}): each directly in the candidate's context, from a vertex w outside the candidate
  and standing in that context to the copy of a vertex v of the source's own context, with wΘv
  in the graph the iteration was applied to — this one without the candidate. An identity edge
  of that shape may also be an ordinary edge of the copy, so each reading is tried. Until the
  ruling a candidate holding such an edge was left unjudged.
- *The engine* (`DeiterationRule.find_originals`, new, which the protocol's `ITMinusInteraction`
  now asks instead of searching by itself). It refuses the shared-line form, and the refusal
  names the derived rule that performs it; it deiterates a copy with its links, which it could
  not do — it could not undo its own linked IT+.
- *A vertex standing in a context enclosing the original's is still shared,* as under IT+:
  Arisbe's reading, named as such in the kernel, and untouched by R13. `barbara`'s deiteration
  is of that kind and is one step as before.

**`derived_rules.deiterate_joined` — DEITERATE_JOINED, the inverse of `iterate_and_join`.** For
each vertex v that stands in the original's own area and that the candidate hooks:
- candidate beside its original: **SPLIT_VERTEX** (Def 16.6, p.175) v into v and v′, the
  candidate's hooks on v′; then **IT−** of the candidate with v′ and the identity edge the split
  scribed, which is what iterating the original with v′ linked to v inserts;
- candidate deeper than its original: **SPLIT_VERTEX** v into v and w, w in the candidate's
  area; **SPLIT_VERTEX** w into w and v′; **IT−** of the candidate with v′ and the edge from w;
  **MERGE_VERTICES** (Def 16.6, p.176) w back into v.
With no such vertex it is one IT− and nothing else. Every step goes through the door.
`ProofChain.apply("DEITERATE_JOINED", select=…)` records it as one step with its expansion, its
candidate and the rules applied; `replay_step` replays it.

**The split's twin may carry the split vertex's name** — ruled by the author on 2026-11-28
("yes"), put to the author as the inverse of R2's same-name merge. The copy of a named vertex is
a named vertex, so a named v is split into two vertices carrying its constant
(`VertexSplitSpec.named`). The kernel's split postcondition (`_split_twin_ok`, new) accepts a
nameless twin or one carrying v's own constant and rejects any other name; until then it
checked the counts of a split and not what the new vertex carried.

**With one constant on one line, a ground atom in a cut is a joined copy of its twin on the
sheet.** The two edges hook the one named vertex, which stands on the sheet with the original.
So the textbook deiteration `(P "a") ~[ (P "a") ]` is DEITERATE_JOINED, and so is the drawn
modus ponens of a discharge: `world_scroll.discharge_episode`, `model_acts`' discharge and
`revision_episode` deiterate by the derived rule now, and their recorded derivations say so.

**What replays, and the legacy expansion (R5).** `proof_authoring.replay_step` and
`certificate_record.legacy_record` replay an `IT-` recorded before the ruling through
`deiterate_joined` when the engine refuses it for this reason and no other. Four of the
corpus's eight recorded IT− steps are of that kind — `beta_modus_ponens` step 1,
`beta_converse_mp` step 1, `group_identity` steps 4 and 5 — and each reproduces its stored
result by a sequence the kernel accepts step by step. They are what §5's legacy expansion was
proposed for and §5a found nothing to act on; the regeneration re-records them (§5b).

**The ledger is empty.** `it-minus-source-vertex-is-the-line-the-candidate-shares` is retired, and
`tests/calculus_ledger.json` holds no entry: 29 at the start of the property-suite arc, 17 when
this specification was written, none now. The entry held 42 tier-A moves, met only at the
exhaustive bounds, that the kernel called legal and the engine refused: the kernel matched a
candidate to its source hook by hook, and so let a candidate's vertex stand for a line the
candidate's own edge also hooks. Reading the candidate as what one iteration inserts, the
kernel refuses them as the engine always did.
- *Proved by the extent key* (the caution of §4.3: a move that is now agreed on prints no
  SHRINK line of its own). In the exhaustive adjudication on the R13 tree — 3 h 21 min,
  2026-11-28 — `A:IT-:refused/legal`, 42, is gone, and the ledger check read "0 failing key(s)
  in mode 'exhaustive', pinned 33 — SHRINK this entry's count" (33 keys, 42 moves).
- *Reproduced by hand:* `*x *y (P x) (P x)` with the candidate {y, one `(P x)`}, in
  `tests/test_deiteration_of_a_joined_copy.py`.
- *The exhaustive extent moved in IT−'s keys and no others.* Tier A: applied and legal 925 →
  674, refused and illegal 29,317 → 32,747, the 3,137 moves the kernel did not judge for the Θ
  clause all judged. Tier B: 37 → 30, 15,425 → 16,268, 836 judged. Tier S: 1 → none, 726 → 775,
  48 judged. Each tier's total is what it was (33,421; 16,298; 775). No `applied/illegal` and no
  `refused/legal` cell exists in either mode, for any rule.

**Certificates, default run.** 16,710 applied moves, 16,636 accepted, none rejected, 74
unjudged (16,727 / 16,647 / 80 before). IT− has 59 applied and accepted where it had 70
accepted and 6 unjudged: eleven deiterations of a joined copy are refused, and the six
unjudged — one of two identity loops on one vertex — are judged now, and refused as joined.
IT− has no unjudged row. The default extent moved in IT−'s keys and no others; no
`applied/illegal` and no `refused/legal` cell appeared.

**Tests.** `tests/test_deiteration_of_a_joined_copy.py` (new): the shared-line form refused by
the kernel, the protocol and the engine's own way, beside its original and deeper; the
enclosing line and the closed copy still one step; the hand reproduction of the retired ledger
entry; the Θ clause's four cases; the derived rule on a generic line, a named line, a
candidate with vertices of its own, two lines and three hooks; that it undoes
`iterate_and_join`; its stored record and re-check; the split's twin; and the gate's
correspondence clause — every state the derived rule passes through is laid out by ELK,
attested and read back. The tests that held the one-step form were turned round where the
form was their subject and given a fixture with lines of its own where it was not (caution 3:
each had passed because the kernel accepted the form the ruling ends).

**Left by R13, for the author.**
- No workshop interaction offers DEITERATE_JOINED, as none offers ITERATE_AND_JOIN. With the
  finding above, a reader in the workshop cannot today deiterate a ground atom against its twin
  on the sheet, nor extend a line into a cut by iteration: the routes refuse and name the rule.
- `proof_character` reads DEITERATE_JOINED as a transparent derived step (its expansion is
  recorded and scribes nothing), so a chain holding one stays corollarial. ITERATE_AND_JOIN is
  still read as opaque, as item 3 left it.
- An identity edge the other way round — from the copy to the vertex already there — is not
  accepted as iteration's link: ν(e_v,w) = ((w,1),(v,2)) (p.166), and nothing implements the
  rule that turns an identity edge round (ORIENT_IDENTITY).
- The engine tries every reading of up to six link-shaped identity edges in a candidate, and
  past six only the two plain ones (all links, or none).

**Measured 2026-11-28/29, on the tree of R13 with the corpus regenerated** (§5b), before it was
committed as `c0767d2`.
- *Full suite:* 6,011 outcomes = 5,998 selected + 13 module-level skips, reconciled by
  `suite_census.py --against`; 5,663 passed, 345 skipped, 1 xfailed, 2 failed, 10 deselected;
  64 min beside the exhaustive pass. That is 43 outcomes more than Phase 4's 5,968, all new
  tests, generated by collecting both trees: 25 in `test_deiteration_of_a_joined_copy.py`, 9 in
  `test_regenerate_corpus_certificates.py`, 4 in `test_deiteration_in_its_own_context.py`, 2 in
  `test_calculus_legal.py`, and 1 in each of `test_correspondence_invariant.py`,
  `test_cut_named_with_its_contents.py` and `test_transformation_routes.py`.
- *The two failures.* `test_memory_stability` is the documented warm-process flake. The other
  the regeneration caused: `test_peirce_latex.py::test_chain_document_assembles` looked for each
  step's raw rule name in the exported LaTeX, and `beta_modus_ponens`'s first step is now
  DEITERATE_JOINED, whose underscore the exporter escapes, as it must. `IT-` had nothing to
  escape. The test compares the name as TeX prints it since `c0767d2`; the document compiled
  throughout (`test_chain_document_compiles`).
- *Certificates, in the suite's own process:* 63,245 issued — 63,147 accepted, 88 unjudged, 8
  rejected, 2 crashed in the kernel. The 8 and the 2 are test cases built to be rejected or to
  crash. Of the 88, 2 are tests' stand-ins, 49 are on the quotation apparatus and 37 are
  iterations or deiterations on a quotation-bearing graph; the 6 deiterations Phase 4 counted
  on the Θ clause are judged now. Eighteen subprocesses issued 9,642 more, all accepted.
- *The exhaustive calculus pass:* 10 passed, 13 skipped (the browser suites), 5,998 deselected,
  in 3 h 33 min 42 s, run 2026-11-28/29 in the worktree. The door issued 218,805 certificates —
  218,441 accepted, 364 unjudged, none rejected — which are the pinned extent's applied moves and
  its applied-and-legal moves, to the unit. All 364 unjudged are on quotation: 203 on the
  apparatus and 161 iterations on a quotation-bearing graph. *On the tree it describes:* the run
  began on the uncommitted work that became `c0767d2`; one file changed after it began,
  `tests/test_peirce_latex.py`, which the exhaustive selection does not run; the commit was made
  while it ran, so the log opens with that work's diff hash and closes with the hash of an empty
  diff. `c0767d2` and main's `ebbcd9c` do not differ under `src/`, `tests/`, `tools/` or `tomos/`.

### 3.3n The six Chapter 16 rules held to built results (2026-11-29)

The author, on reading Phase 5's report: "let's close limit 1 and follow with the kernel-only
semantic test." Limit 1 was §8a's first limit on criterion 2: for moving a branch, extending,
retracting and rearranging a ligature, and for splitting and merging a vertex, the kernel built
no licensed result and accepted a step on its precondition, EGI-hood, an unchanged multiset of
non-identity relations and the counts.

**What reading the engine against Dau's text found, before any code was written.** On
`*x *y *u (= x y) ~[ (= x u) ]`, rearranging the ligature {x, y}:

- the engine returned `*x *y *z (= x y) (= z y) ~[ (= x z) ]` — it took every vertex of the
  selection's whole identity component that stood on the sheet, `u` included, and joined them
  in a star, so `u = x` was scribed on the sheet where it had stood only under the cut;
- the source holds on a two-element structure and the result on none (it asserts and denies
  one identity), so the step is unsound;
- the kernel returned *accepted*: the move is a legal rearrangement of {x, y} (Def 16.4, p.174),
  and the old check for this rule compared the ligature partition, which counts an identity
  edge under a cut as a join;
- no tier held the shape. It needs six elements; tier A stops at four, and neither the corpus
  nor the stress tier had a line joined to a ligature only under a cut. So every pinned figure
  of §3.3m stands as measured, and none of them reached this.

This is the limit as §8a stated it — "a result with the right counts and the wrong hooks would
pass" — with an instance. The engine's rearrangement now acts on the ligature named: W is the
selection, as Def 16.4 has it (`LigatureRearrangementRule`, a calculus-map module, changed under
the pause).

**What the kernel builds.** One constructor per rule, each from Dau's own bullet list:
`move_branch` (Lemma 16.1, p.169), `extend_ligature` (Lemma 16.2, p.172), `retract_ligature`
(Lemma 16.3, p.173), `rearrange_ligature` (Def 16.4, p.174), `split_vertex` and `merge_into`
(Def 16.6, p.175–176). `dau_kernel.LICENSED` maps every rule the kernel judges to the function
that gives its licensed results, and `check_step` has one path: a legal move is accepted when
the step's result is `same_graph` to one of them. `postconditions`, `POSTCONDITION_RULES` and
their helpers are deleted.

Two of the six license an unbounded family. Lemma 16.2 lets V′ and E′ be any network of fresh
vertices and identity edges joined to v; Def 16.4 lets (W′, F′) be any connected ligature. A
move names where, and cannot name which. For these two the kernel reads the member off the
step's own result — the fresh vertices and edges, or the new ligature and where each hook
landed — holds it to the lemma's conditions, builds that member from the source with its own
constructor, and compares (`SHOWN_BY_THE_RESULT`). Dau states both in that form: "Let G′ be
obtained from G such that … G′ satisfies".

**Readings taken in building, each on the strict side. They were the implementing session's;
the author confirmed all five on 2026-11-30 (R26).**

1. *A split's link runs from the old vertex to the new:* ν′(e′) = (v, v′), as Def 16.6 writes
   it. The other orientation is rejected. (The merge's legality already takes its edge either
   way round, and is unchanged.)
2. *F is read from W.* Dau takes a ligature (W, F) as given; a move names W. F is read as every
   identity edge placed in W's context both of whose ends lie in W, a loop included. A
   retraction that kept some of those edges as loops on the surviving vertex is Dau's too, with
   a smaller F, and is not accepted as one step.
3. *A rearrangement keeps each constant as often as it stood.* §24.4 (p.275) says "as long as
   we do not change the set of its labels"; the kernel holds the multiset.
4. *A retraction keeps the named vertex,* where the ligature has one (Def 24.10, p.270: no name
   is erased); among generic vertices every choice of w₀ gives one graph.
5. *One application of Lemma 16.1 moves one hook,* from either vertex of the pair to the other,
   wherever the join survives the move — the reading its legality already had (§3.3l).

**A second disagreement, found by looking for one.** With the kernel comparing exactly, the
shapes just past tier A's bound were walked on purpose (`tests/calculus_hunt_chapter16.py`, not
collected: every graph of up to six elements over `=` and one unary relation, the six rules
only). It found a lawful move the engine refused: on `*x *y (= x y) ~[ (= x x) ]` the ligature
{x, y} could be neither retracted nor rearranged, because the engine counted the loop under the
cut as an edge of the ligature standing in the wrong context. A ligature's F is placed in its
context ("ctx(w) = c = ctx(f) for all w ∈ W and f ∈ F", p.173); the loop is an edge outside F,
incident with the ligature, and stays. The engine now leaves it standing and puts it on the
surviving vertex. Five elements — again past tier A. Run at six elements with today's kernel
against the engine as it stood that morning, the hunt reports 32 unsound rearrangements, 322
whose result differs from the licensed one and 304 lawful moves refused; after the two fixes,
over 3,023 graphs, none.

**What the old check had let stand.** Beside the rearrangement: a retraction of
`*x (= x "a") (P x)` to `*x (P x)` — the name erased — was accepted, and the structure layer's
own hand-built fixture called `(= "a" "b")` → `"a"` "a real retraction". Both are refused now,
the first by the built result and the second by `legal`, which always refused it; the fixture
was marked *not judged*, so its verdict was never asked.

**The suite.** `tests/test_kernel_builds_ligature_results.py` (new) holds each of the six to
graphs built by hand — a lawful result accepted, and a result with the right counts and a
wrong hook rejected — and holds `LICENSED` to the set of judged rules. The structure layer's
label `postcondition` is gone: a legal move of any judged rule is `exact`. Three graphs joined the
stress tier, each past tier A's bound: `identity-under-a-cut-beside-a-ligature` and
`ligature-with-a-loop-under-a-cut`, the two shapes above, and `three-vertex-ligature`. On tiers A and S the ligature rules are offered selections
of up to three elements, so a ligature of three vertices is retracted and rearranged whole.

*Default run, re-pinned:* every `postcondition` key became `exact` with its count unchanged in
tiers A and B (extension 393 and 168, merge 8 and 23, rearrangement 8 and 1, retraction 4 and 1,
split 800 and 990) — every result the engine made of these rules was the kernel's built result
— and tier A's refusals of the four ligature rules grew by 274 each, the three-element
selections, all refused and unlawful. No applied-and-unlawful and no refused-and-lawful cell.
Certificates: 19,725 applied moves, 19,651 accepted, 74 unjudged, none rejected (16,710 /
16,636 / 74 before; the 3,015 more are the three stress graphs, 2,693 of them iterations).

**The kernel-only semantic test (§8, criterion 4, second half).**
`tests/test_kernel_semantics.py` walks the kernel alone (`tests/kernel_semantics.py`). Over the
suite's own graphs and candidate moves, for every move the kernel calls legal, each result it
licenses is built by its constructors and evaluated by `tests/tarski.py` in the direction Dau
gives the rule — the suite's soundness check, handed a graph the kernel built. For the two
families a catalogue of shapes is built (eight extensions; a rearrangement to a ligature
smaller, equal and one vertex larger, as a path, a star and a path turned round, with the hooks
placed three ways), each of which `check_step` must itself accept. The stress tier is walked
with every way into the engine replaced by a function that raises, and the walk is shown to
bite on a planted builder.

*Default walk:* 25,537 licensed results — 16,881 evaluated on every structure of one and two
elements, 5,870 on a seeded sample, 2,786 on graphs too large to evaluate — and no failure.
Every judged rule is reached, and no catalogue shape is rejected. Pinned as
`default:kernel-semantics` in `tests/calculus_extent.json`.

**The trusted base** grew by what it now does: `dau_kernel.py` 1,284 → 1,416 lines, 694 →
778 of code. Two engine modules that stood in effect inside the base for these six rules
(`ligature_manipulation_rules`, `vertex_splitting_merging_rules`) stand outside it.

**Measured.** The full suite on this tree, 2026-11-29: 6,055 outcomes — 5,708 passed, 345
skipped, 1 xfailed, 1 failed, beside 12 deselected — in 71 min 45 s. The census predicted 6,055 =
6,042 selected + 13 module skips before the run, and `tools/suite_census.py --against`
reconciles it; the tree's hash was the same before and after. The failure is
`test_memory_stability`, the documented flake; it passed alone afterwards. Against Phase 5's
run (§8a), 37 more outcomes, all passed: 28 in `test_kernel_builds_ligature_results.py`, 6 in
`test_kernel_semantics.py`, 2 in `test_calculus_enum.py` and 1 in `test_calculus_structure.py`.
Certificates: 75,910 issued in the suite's process and its subprocesses — 75,812 accepted, 88
unjudged, 8 rejected, 2 crashed in the kernel; the 8 and the 2 are test cases built to be
rejected or to crash, and 86 of the 88 are on quotation.

*The exhaustive pass is not yet in.* `tests/calculus_extent.json` carries this tree's default
extents and, under its `exhaustive:` keys, still the figures pinned for R13's tree, which this
tree does not reproduce (three more stress graphs, wider ligature selections, a new
`exhaustive:kernel-semantics` key). `-m exhaustive` therefore fails its extent tests on this
commit. One pass over the present extent was started on 2026-11-29 in a separate copy of these
files; its figures are pinned with a later commit.

### 3.3o Which version of the book (2026-11-29) — ruled the same day

Found while revising the Dau letter, on the author's instruction that "we reference his 23
January 2008 (nearly) final version, found online".

`docs/references/mathematical_logic_with_diagrams.pdf` is not that version. Its disclaimer is
dated 13 September 2006 (345 pages); the version of 23 January 2008 has 343. Every page number
in `src/dau_kernel.py`, the tests, this specification and the documents follows the 2006 copy
— the pages computed from it reproduce the kernel's citations (Def 12.4 p.125, Def 15.1 p.163,
Lemma 16.1 p.169, Def 16.6 p.175, Def 24.10 p.270, §24.4 p.275), and from the 2008 copy they do
not (123, 161, 167, 173, 268, 273).

The two were compared word by word, on text extracted from the PDFs, over the passages the
kernel implements: Def 12.1–12.14, Def 15.1–15.2, Lemma 16.1 to Def 16.6, Def 24.9–24.10. Every
definition, lemma and theorem of Chapters 12, 15–18, 23 and 24 keeps its number; Chapter 13
(2006's Lemma 13.8–Def 13.11 against 2008's Theorem 13.9–Def 13.10) and Chapter 19 (a new
Def 19.1) are renumbered in part. The differences of substance:

1. **The orientation of the identity edge iteration adds** (the sets W_v and F). 2006, p.166:
   ν′(e_{v,w}) = ((w, 1), (v, 2)). 2008, p.164: ((v, 2), (w, 1)). The kernel builds the 2006
   form (`iterate`: an edge from w to the copy of v), the engine makes it, a link turned the
   other way is rejected, and a deiteration does not read it back
   (`tests/test_deiteration_of_a_joined_copy.py`). Dau's rule for turning an identity edge round
   (Def 12.14) would make the two interderivable; nothing implements it (ORIENT_IDENTITY).
2. The informal rule for merging two vertices. 2006, p.176: "e|ᵢ = v₁ is replaced by
   e|ᵢ = v₂"; 2008, p.174: "e|ᵢ = v₂ is replaced by e|ᵢ = v₁". The kernel already read v₂ as
   the vertex erased.
3. Iteration's informal clause. 2006: "if w ∈ V₀ with ctx(w) = c"; 2008: "w ∈ V". The kernel
   already read w as a vertex of the graph standing in the target.
4. Names: "constant" becomes "object" in Chapter 24, "alphabet" becomes "vocabulary" in Def
   12.6, "syntactically equivalent" becomes "provably equivalent" in Chapter 16.
5. Lemma 16.2 is restated with V⁺, E⁺ and its proof repaired; Def 16.6's sandwich is written
   c₀ ≥ c ≥ c₁,…,cₙ. The statements are the same.

Def 12.4's sentence that "each oddly enclosed cut is called a positive context" and Def 16.6's
closing sentence ("merging v₁ into v₂ … splitting v₁") stand unchanged in 2008.

**Put to the author as three questions** — which version governs; if 2008, whether the link's
orientation is conformed or both orientations licensed; whether the page citations are re-set.

**Ruled 2026-11-29, in the author's words.**

- "Let's transition to referencing the 2008 version as that comes from Dr. Dau's own website
  (http://dr-dau.net/publications.shtml) so, presumably, provides his best and latest judgment.
  I cannot recall where I got the 2006 version." (R18.)
- On Def 12.4: "he clearly made a mistake in 12.4 which does not conform to his definition or
  use of 'oddly enclosed' or 'evenly enclosed' anywhere else in his treatise." The kernel's
  reading — the area of an outermost cut is negative — stands, and the sentence stays a
  question in the letter. (R19.)
- On the link's orientation, asked how conformance affects the system and shown two courses —
  A, strict 2008: flip the orientation, implement Dau's rule for turning an identity edge round
  (Def 12.14), regenerate the stored certificates that hold such a link, re-measure; B, license
  both orientations — the author answered: "A". (R20.)

What A costs, as it was put: the kernel's built result for a linked iteration and its reading of
a linked deiteration candidate; the engine's linked iteration and its search for a linked copy's
original; `derived_rules.deiterate_joined`, whose split scribes ν = (v, v′), which is the link
2006's iteration adds and the reverse of 2008's, so the expansion gains a step that turns the
edge; six of the corpus's ten derived certificates; and the exhaustive extents.

**Built, first part (2026-11-29): the citations and the PDF, with no change of behaviour.**

- The 2008 PDF is `docs/references/Dau_Mathematical_Logic_with_Diagrams.pdf`; the 2006 copy is
  kept as `docs/references/mathematical_logic_with_diagrams-2006.pdf`, for the record of this
  comparison. The names are the author's.
- 610 page citations in `src/`, `tests/` and `tools/` and 50 in CLAUDE.md, README,
  TRUSTED_BASE, CAPABILITY_MAP and DOMAIN_ORACLE_AND_M were re-set by rule, page by page, with
  context where one 2006 page falls across two 2008 pages. With page numbers masked, the
  syntax tree of each of the 82 Python files changed is what it was: nothing but page numbers
  in strings and comments moved. Citations of Roberts, Peirce and Sowa are untouched.
- The kernel's quotations of Lemma 16.1, Lemma 16.2, Def 16.6 and the two object rules of Def
  24.10 are the 2008 wording, and its module docstring states the version.
- **Dated records are left as written**: this specification above this section, CURRENT_PLAN's
  log, the earlier plans and specifications, `runs/`, and the kernel's reason strings inside
  certificates stored before this day. A page number in any of them is a 2006 page. So is the
  page in the name of the corpus graph `dau_2006_p112_ligature`.

The concordance, for the items the code cites (printed pages; each located by its own words in
both texts):

| Item | 2006 | 2008 |
|---|---|---|
| Def 12.1 | 124 | 122 |
| Def 12.4, Def 12.5 | 125 | 123 |
| Def 12.6, Def 12.7 | 126 | 124 |
| Def 12.9 | 128 | 126 |
| Def 12.10 | 134 | 132 |
| Def 12.14 | 138 | 137 |
| Def 15.1 (Θ) | 163 | 161 |
| Def 15.2, the rules stated informally | 164 | 162 |
| Def 15.2, erasing and inserting, formally; an edge erased keeps its vertices | 165 | 162–163 |
| Def 15.2, the isolated vertex, formally | 166 | 163 |
| Def 15.2, iteration and deiteration, formally | 166 | 164 |
| Def 15.2, double cuts, formally | 164 | 164 |
| Lemma 16.1 and its proof | 169–171 | 167–169 |
| Lemma 16.2 | 172 | 170 |
| Lemma 16.3 | 173 | 171 |
| Def 16.4 | 174 | 172 |
| Cor 16.5, Def 16.6 | 175 | 173 |
| Def 16.6, splitting and merging stated informally | 176 | 174 |
| Lemma 16.7 | 176 | 175 |
| Def 16.8 | 180 | 178 |
| Theorem 17.4 | 196 | 194 |
| Def 18.1 | 197 | 195 |
| Def 18.3 | 199 | 198 |
| Theorem 18.7 | 203 | 201 |
| Def 23.1, Def 23.2 | 245, 246 | 243, 244 |
| Def 24.1 | 260 | 258 |
| Def 24.6 | 265 | 263 |
| Def 24.9 | 269 | 267 |
| Def 24.10; its object rules | 270; 271 | 268; 269 |
| Theorem 24.11 | 272 | 270 |
| §24.4, "the set of its labels" | 275 | 273 |

One citation was wrong in both: the code gave Def 24.1 as p.250. It is p.260 in 2006 and p.258
in 2008, and reads 258 now.

**Built, second part (2026-11-29): R20 — the link, the rule that turns an edge, the
regeneration.**

- *The link.* The kernel builds an iteration's identity edge from the copy of v to w
  (`iterate`), and reads a deiteration candidate's link so (`_link_shaped`); the engine scribes
  and searches for it so (`IterationRule`, `DeiterationRule`). The other orientation is
  rejected as one iteration and is not deiterated until it is turned. Where the copy and its
  original are one shape — `*x (P x)` iterated beside itself — the two orientations are one
  graph up to isomorphism, and nothing can or need tell them apart.
- *The rule.* ORIENT_IDENTITY, Def 12.14 (p.137): "Let e ∈ E^id be an identity-edge with
  ν(e) = (v1, v2) … ν′(e) = (v2, v1)". Judged by the kernel (`_orient_identity`), built
  (`turn_identity_edge`), performed by the engine (`IdentityOrientationRule`, reached by
  `apply_rule`; the protocol and both web routes do not offer it). No condition on context,
  and none that v1 ≠ v2: a loop turned is the graph it was. Nothing of the quotation apparatus
  is turned. Def 15.3 (p.165) makes it a step of a proof like any other: each graph is derived
  from the last "by applying one of the rules of the calculus (Def. 15.2) or one of the
  transformation rules for ligatures (Def. 12.14)".
- *What it is for.* Def 16.6's split scribes ν′(e′) = (v, v′), old vertex to new. In 2006 that
  was an iteration's link, and `deiterate_joined` was split, deiterate. In 2008 it is the
  reverse of one, and the derived rule is split, **turn**, deiterate — and split, split, turn,
  deiterate, merge under a cut. `iterate_and_join` is unchanged in its steps: it iterates with
  a link and merges along it, and the merge takes its edge either way.
- *The stored certificates.* `RULE_VERSION` is 2. Six of the corpus's ten derived
  certificates held a 2006 link and were rejected on re-check: `beta_modus_ponens` step 1,
  `beta_converse_mp` step 1, `group_identity` steps 4 and 5, and `episode_discharge` steps 2
  and 4. `tools/regenerate_corpus_certificates.py` now makes again a stored certificate the
  kernel no longer accepts, by the road a step with none would take; it remade those six in
  four chain files, rewrote no state file and no other line, and a second run finds nothing to
  do. Five of the six gained a turn for each split; ENTERTAIN iterates and turns nothing — its
  linked iteration is simply scribed the 2008 way. The four UI steps hold no such edge and keep
  their version-1 certificates. Four chains as they stood before are frozen in
  `tests/fixtures/corpus_before_the_2008_link/`.
- *The suite.* `tests/test_identity_edge_orientation.py` (new) holds the rule, the link and the
  two derived rules by worked cases, with the gate's correspondence clause: a turned edge is
  drawn as the line it was and reads back. ORIENT_IDENTITY joins the enumeration — every edge
  and every vertex of every graph offered. *Default run, re-pinned:* 72 turns applied and
  accepted, every other edge and every vertex refused and unlawful; two tier-S deiterations
  that read a (w, copy) edge as a link are refused now; nothing else moved. Certificates:
  19,795 applied moves, 19,721 accepted, 74 unjudged, none rejected. The kernel-only walk:
  25,607 licensed results, none failing. The hunt past tier A's bound still reports nothing.

**Three places took an identity edge either way.** *Put to the author on 2026-11-30 and ruled
(R27): the merge is conformed, the other two stand as Dau's own symmetric wording.* As found: The
kernel's merge accepts its edge whichever way it runs (`_merge_vertices`: "v₁ and v₂ are e's
own ends"), where Def 16.6 writes ν(e) = (v₁, v₂) with v₂ the vertex erased. ITERATE_VERTEX
licenses its new edge in both orientations (the clause says "an identity-edge between v and
w", p.162). CONSTANT_IDENTITY licenses its link both ways (the rule's hypothesis is symmetric in v and
w). With a rule that turns an edge, each is "turn, then the rule" accepted as one step —
the pattern R20 ruled against for iteration. Conforming the merge would add a turn to
`iterate_and_join` and to the join of constant lines, and remake more stored certificates.

**And one of the "unimplemented" rules is not unimplemented.** Def 12.14's "adding a vertex to
a ligature" — hook (e, i) on v, a context c with ctx(v) ≥ c ≥ ctx(e), a new v′ and an identity
edge (v, v′) in c, v′ on the hook — is Def 16.6's split with exactly one hook moved, and Dau
says so (p.175: splitting and merging "can be understood to be a generalization of the
transformation-rules 'adding a vertex/removing a vertex'"). The kernel's rule table still
lists LIGATURE_VERTEX as unjudged under its own name. So two rules have no entry point of
their own, and one rule — separating a constant from its vertex — is performed by nothing.
This bears on the reading the author ruled as Arisbe's own (R11, clause 5: an iterated edge
left on a line from an enclosing context): Dau's road for it — add a vertex to the ligature,
iterate, remove the added vertices — is open now, as splits of one hook and merges, and the
reading could be conformed by expansion as R13 was. Not done; it is the author's to say.

### 3.3p The kernel's comparison stood in a search (2026-11-29) — found, fixed, not ordered

Found while measuring 3.3o. A full run of the suite stood for two hours on one test — the
vault's long run (`tests/test_vault_world.py`, `TestJournalBatching`) — and was stopped. The
same tree had passed that test an hour before.

**What stood.** `dau_kernel.check_step` asks whether the engine's graph is a licensed result,
and `same_graph` answered one way: full isomorphism, found by VF2
(`graph_isomorphism_engine`). The step was a constant-identity link on a model graph of 72
elements, eight of them empty cuts — the scars a retraction leaves — which nothing tells
apart. The two graphs *were* isomorphic. VF2 pairs candidates in the order its sets hand them
over; an early wrong pairing is found out only after every arrangement of the interchangeable
cuts beneath it has been tried. The order follows freshly minted ids, so one step took a
hundredth of a second in most processes and did not finish in others. Written out and read
back, the pair compared in 0.01 to 0.03 s under each of eight hash seeds.

**How often, measured.** On the tree of 3.3o, 5 runs of 24 of the seven `TestJournalBatching`
tests exceeded 330 s; the usual time is ten seconds. Fixing the hash seed does not fix the
outcome — the ids are minted afresh in each process. **It is older than this arc:** on main at
`718fe7b`, 2 runs of 5 took 174 s and 207 s. Whether 3.3n or 3.3o made it more frequent is
not established; the samples are too small to say. Every stack read at a stall ran
`check_step` → `same_graph` → VF2, from the constant join (`derived_rules.join_constant_lines`)
or from a retraction's erasure (`world_scroll.retract_from_m`).

**What was changed, without an order.** A rule changes little, and the kernel and the engine
each build their result from the same source graph and keep the names of what they do not
touch. So the kernel now reads the names first (`_same_keeping_names`): the map that sends
every shared name to itself and pairs off the elements only one side names is checked against
the definition of an isomorphism of EGIs (`_carried_onto`: sheet to sheet, a vertex to a
vertex of the same constant and sort, an edge to an edge of the same relation on the images of
its vertices in order, a cut to a cut, each area to the images of what it holds, a quotation
to a quotation). The fresh elements are sorted into classes by what they are and how they
stand to named elements (`_fresh_classes`), and paired every way within a class while those
ways number 720 or fewer. The search is asked only when no such map is found.

- *What rests on what.* A verdict reached by names rests on `_carried_onto` alone — one map,
  read against the definition, nothing searched and no `networkx`. `_fresh_classes` proposes
  pairings and proves nothing: a wrong class costs a proof that would have been found, never a
  false one. A False from the names says only that no such map was found, and the search then
  answers as before. So `same_graph` returns what it returned wherever the search finished.
- *`check_step` reads every licensed form by its names before any is searched.* With two
  licensed forms — a constant-identity link runs either way — the search had to refute the
  first before the second, which was the result, was looked at; and a refutation is where a
  search is slowest.
- *Measured.* The seven tests reach no search at all and take 1.5 s; 24 runs of 24 finish in
  under four seconds. The default calculus extents are unchanged, key for key. The kernel is
  1,591 lines, 877 of code (it was 1,464 and 791).
- *The suite.* `tests/test_kernel_same_graph_by_names.py` (new): a step whose result keeps its
  names is accepted with the search replaced by a function that raises; the second licensed
  form is found without refuting the first; a large insertion is paired by what its elements
  are; shared names with another argument order, area, relation, constant or sort are not the
  same graph, and each of those four is shown to fail when the map is assumed and not checked;
  two parses of one text and seven fresh vertices still go to the search; what the names
  settle, the search agrees with, on every stress graph; and the model loop's own
  certificates, on a model with scars, are settled by names.

**Measured, the tree of 3.3o with this change, 2026-11-29.** Three full runs were made that
day, and all three are the record. *The first*, on the tree of 3.3o: 6,077 outcomes — 5,728
passed, 345 skipped, 1 xfailed, 3 failed — in 74 min, reconciled by the census. Two of the
three failures were this session's: `tests/test_agon_routes.py` and
`tests/test_ergasterion_routes.py` still asserted `rule_version == 1`; they read the constant
now. The third was `test_memory_stability`, the documented flake. *The second*, after that
correction, stood on the vault's long run from 14:29 and was stopped about 16:20. *The third*, on
the tree with the comparison by names: **6,091 outcomes — 5,744 passed, 345 skipped, 1
xfailed, 1 failed (the flake; its file passed alone afterwards) — beside 12 deselected, in
62 min 54 s; the tree's hash the same before and after; reconciled, 6,078 + 13.** The door
issued 76,431 certificates: 76,333 accepted, 88 unjudged — 86 on quotation, two a test's own —
8 rejected and 2 on a kernel made to fall over, those ten each a test's own.

*The exhaustive extents are not pinned on this commit.* Three passes bear on them. One on the
tree of 3.3n and two on the tree of 3.3o each finished the ten calculus tests — the two of
3.3o in 4 h 03 min under load, agreeing with each other on all five extents key for key, and
differing from the pass of 3.3n in 36 keys: every one an ORIENT_IDENTITY row or one of the two
tier-S deiterations 3.3o refuses, as at default. None had the kernel-only walk timed before it
was launched; sampled since (every stress graph, 40 of tier A's 2,382, 12 of tier B's 133), it
is about five and a half hours in one process, a quarter of an hour of it the linked
iterations of one stress graph. A fourth pass runs on this tree. The pins follow when it
agrees with the two.

*Pinned 2026-11-30.* The two passes on the tree of 3.3o ran on through the kernel-only walk
and finished: 12 passed in 9 h 23 min 39 s and 9 h 25 min 12 s, side by side. The fourth, on
the committed tree with the comparison by names, finished 12 passed in 9 h 12 min 14 s —
14,489 s in the engine's enumeration, 18,453 s in the kernel-only walk — on a machine shared
throughout with other long runs. Each ran on a copy whose hash was the
same before and after, and the fourth's is the hash of the commit. **The three agree on all
six `exhaustive:` extents, key for key**, the kernel-only walk's among them, and
`tests/calculus_extent.json` holds them. So the comparison by names moved no count at the
exhaustive bounds either, as it moved none at default.

What the pinned extent says, over 2,382 tier-A, 133 tier-B and 13 stress graphs:

- *Refusal.* 952,827 candidate moves: 222,214 applied and legal, 713,901 refused and illegal,
  12,070 on the quotation apparatus and 4,636 on quotation-bearing graphs not judged, 6 past
  a search budget. No `applied/illegal` and no `refused/legal` cell. 239 deiterations on
  graphs above the engine's 64-element ceiling are counted and not attempted.
- *Certificates.* 222,578 issued in each of the three passes: 222,214 accepted, 364 unjudged
  — DC+ 86, ERA 94, IT+ 139, ITERATE_VERTEX 22, SPLIT_VERTEX 19, EXTEND_LIGATURE 4, every one
  for the quotation apparatus or a quotation-bearing graph — and none rejected.
- *Soundness.* Of the 222,578 applied moves, 114,546 checked on every structure of one to
  three elements, 105,510 by seeded sample, 2,522 on graphs too large to evaluate. None fails.
- *The kernel-only walk.* 304,364 licensed results built by the kernel and evaluated with the
  engine left out: 154,651 on every structure, 147,145 by sample, 2,568 too large. None
  fails, and no judged rule goes without a built result.

The pass took 3 h 34 min on R13's tree. It takes nine hours now, more than half of it the
kernel-only walk; whether exhaustive mode keeps that size is the author's to say.

**What is not closed.** The search is still what answers when the names do not: two graphs
built apart, a result with more interchangeable fresh elements than are paired by hand, and
every *refusal* — a result that differs from each licensed form is refuted by search, and may
stand as this one did. The engine's own searches (`find_isomorphic_subgraphs`, the workshop's
`same_graph`) are untouched. A search that cannot stand on interchangeable elements —
VF2 handed its candidates in a canonical order, or a canonical form compared — is not built.

**For the author.** This changed the trusted kernel and was not asked for. It was made because
the tree could not be measured without it, and because the same stall can take any long run
of the model loop under the enforcing door. It also supplies, for steps settled by names, the
isomorphism witness a machine-checked re-check would need (the map is the identity on kept
names; only the pairing of fresh elements would have to be stored).

### 3.3q R21 — the outer line conformed by expansion (2026-11-29): built; the exhaustive pass and one question wait

**The ruling** (R21, the author's words): "Let's expand 'adding a vertex to a ligature' to
conform to Def. 12.14 and Dau's claim as recorded steps along R13 lines."

**What it conforms.** Since R11 an edge iterated into a cut stays hooked to a vertex that
stands in a context *enclosing* the subgraph's: `*x ~[ (P x) ~[ ] ]` becomes
`*x ~[ (P x) ~[ (P x) ] ]` in one IT+, and IT− takes the copy back in one step. Dau's
subgraph holds no edge without its vertices, each standing in the subgraph's context or in a
cut of the subgraph (Def 12.10, p.132: "V_e′ ⊆ V′ for each edge e′ ∈ E′"; "ctx(x) ∈ Cut′ ∪
{⊤′}"), so such an edge is in no subgraph of its own context. His road, taken in §25.2's
normalization of a semi relation graph instance (p.288, steps 3 and 5: "we use the rule
'adding a vertex to a ligature' to add a new vertex w_e to ctx(e)"; "Then the subgraph
consisting of e and w_e′ is deiterated, and in this deiteration, the identity-edge id′_e is
removed as well"), is to add a vertex to the ligature in the edge's own context first, and
then iterate or deiterate the subgraph of the edge and that vertex.

**Reproduced by hand before anything is built**, with today's door and today's kernel, every
certificate accepted, and the graph reached `same_graph` to the engine's one-step result:

    SPLIT_VERTEX      the hook of the edge moved to a new vertex v′ in ctx(e), joined to v —
                      Def 12.14's adding a vertex (p.137), which is Def 16.6's split with one
                      hook (p.175)
    ITERATE_VERTEX    a vertex w in the target, joined to v′ (Def 15.2, second clause, p.162)
    IT+               the subgraph {v′, e}, the copy of v′ linked to w (the sets W_v, p.164)
    MERGE_VERTICES    w into the copy
    MERGE_VERTICES    the copy into v′ — the copied edge now hangs on v′
    MERGE_VERTICES    v′ into v — removing the added vertex

on `*x ~[ (P x) ~[ ] ]`, the same under one more cut, `(Q "a") ~[ (P "a") ~[ ] ]` (a name
standing outside), `*x *y ~[ (R x y) ~[ ] ]` (two outer lines, eleven steps) and
`*x ~[ *y (R x y) ~[ ] ]` (one outer line, one of the subgraph's own). A link cannot run from
the copy straight to the outer vertex: Def 15.2 wants w in the target's own area, and the
engine refuses it by that clause.

**The plan, along R13's lines.**

1. *Kernel.* IT+ and IT− whose subgraph holds an edge hooked to a vertex outside it are not
   one step, whatever context that vertex stands in. The clause of R13 that still lets a
   candidate share a strictly enclosing line goes.
2. *Derived rules.* `iterate_and_join` and `deiterate_joined` take the outer line as they
   take a line of the subgraph's own area — the six steps above, and for deiteration the
   split, turn, deiterate, merge it already performs one context nearer.
3. *Engine and protocol.* `IterationRule` and `DeiterationRule` refuse such a subgraph and
   name the derived rule; `find_originals` is asked as before.
4. *Records.* `rule_version` 3. A step recorded before it and refused for this reason alone
   replays through the derived rule (R5's legacy expansion, as R13's). Of the 19 iterations
   and deiterations the corpus's stored certificates hold, **one** is of this shape: `barbara`
   step 2, an `IT-` of `(M y)` against its twin on a line standing outside both. It is
   recorded again as DEITERATE_JOINED with its expansion, and — proposed to the author with
   this — every other stored certificate is made again in the same pass, so the corpus
   carries one version and the 2008 pages throughout.

   *Corrected the same day.* This item first said "7 of 16 recorded steps, in `barbara`,
   `beta_converse_mp`, `beta_modus_ponens`, `episode_discharge` and `group_identity`". That
   count asked whether any edge of the selection reached a vertex outside it, and six of the
   seven were deiterations holding the identity edge iteration itself adds (Def 15.2, p.164:
   the edge runs to a vertex w outside the copy), which is lawful. The figure here is the
   kernel's own: its re-check of every stored certificate rejects that one step and no
   other, and `tools/regenerate_corpus_certificates.py` rewrites that one line.
5. *Callers.* `world_scroll`'s episode (iterating M into an exhibit), universal
   instantiation, the proof exercises and the game's scripts each iterate onto outer lines;
   each is moved to the derived rule and its recorded derivation re-pinned.
6. *The suite.* The enumeration's IT± rows move to refusals; both extents re-pinned, with one
   more exhaustive pass. Worked cases through the door with the gate's correspondence
   clause, as for every item of Phase 3.

**What was built** (branch `r21-outer-line`), item by item of the plan above.

1. *Kernel.* `_it_plus` calls an iteration illegal when an edge of its subgraph hooks a
   vertex the subgraph does not hold (`_hooks_outside`; the reason, `OUTER_LINE`, cites Def
   12.10 and Def 12.14). `_same_kind` matches a copied edge to its original only where every
   vertex of the edge is in the copy, so IT− finds no source for a candidate on an outer
   line. R13's clause for a strictly enclosing line is gone.
2. *Derived rules.* `iterate_and_join` adds a vertex to the ligature for each outer vertex,
   takes the added vertices into the selection and the joins, and merges them back;
   `deiterate_joined` does the same for the original and for the copy.
3. *Engine and protocol.* `IterationRule.check_preconditions` and `ITPlusInteraction`'s source
   step refuse with `IterationRule.OUTER_LINE`, which names ITERATE_AND_JOIN;
   `DeiterationRule.find_originals` finds no original and `JOINED` names DEITERATE_JOINED.
4. *Records.* `RULE_VERSION` is 3. `derived_rules.legacy_expansion` picks the expansion of an
   older step from the refusal's wording — `IT-` by `deiterate_joined`, `IT+` by
   `iterate_and_join` with no joins — and `certificate_record.legacy_record` and
   `proof_authoring.replay_step` both ask it. `ProofChain.apply("ITERATE_AND_JOIN", select=…,
   into=…)` records the derived iteration as one step with its expansion, as it records
   DEITERATE_JOINED. `barbara`'s builder deiterates by the derived rule, and
   `tools/regenerate_corpus_certificates.py --write` rewrote that chain's one line: step 2,
   `SPLIT_VERTEX` ×3 · `ORIENT_IDENTITY` · `IT-` · `MERGE_VERTICES` ×2. No other stored
   certificate was touched; the corpus holds versions 1, 2 and 3 side by side.
5. *Callers.* The full suite on the tightened tree failed 19 tests in 14 files, and every one
   was a pin: four tests that held the one-step form (turned round, each now holding the
   refusal and the derived rule's result), the corpus counts and `rule_version`, the default
   extents, and the trusted-base page's line counts. **No caller in `src/` needed moving**,
   because the callers the plan named — `world_scroll`'s episode, universal instantiation,
   the proof exercises, the game's scripts — already iterate and deiterate by
   `iterate_and_join` and `deiterate_joined`, and it is those two that take the longer road
   now. What they record changed where a line stands outside: an episode entertained over a
   model whose individual is shared between two cells records `DC+ · SPLIT_VERTEX ·
   ITERATE_VERTEX · IT+ · MERGE_VERTICES ×3 · INS` where it recorded `DC+ · IT+ · INS`, and
   its discharge opens with three splits where it opened with one `IT-`. Compared builder by
   builder on the two trees, the corpus's own chains record the same rules as before except
   `barbara`'s, whose builder (`tools/build_barbara_chain.py`) is the one caller that moved.
6. *The suite.* In the default extent 120 iterations moved from `applied/legal` to
   `refused/illegal` — 9 in tier A, 91 in tier B, 20 in tier S — and nothing else moved: no
   `applied/illegal` or `refused/legal` cell appeared, and no IT− key changed, the default
   slice holding no deiteration of that shape. The default certificates stand at 19,675
   issued, 19,601 accepted, 74 unjudged, none rejected (`CERTIFIED_DEFAULT`). The worked
   cases are `tests/test_outer_line_by_expansion.py`: the refusals on five graphs with the
   fused graph rejected as one IT+, the expansions with every certificate accepted, the
   record's side (the derived step stored and replayed; an old IT+ and an old IT− standing by
   the expansion, and an old step refused for another reason not expanded), and the gate's
   correspondence clause on every state an expansion passes through.
   The exhaustive pass on this tree is item 8.
7. *Measured on the committed tree* (`7d6f7c2`, 2026-11-29). The full suite: 6,131 outcomes
   — 5,782 passed, 347 skipped, 1 xfailed, 1 failed (`test_memory_stability`, the documented
   flake; it passed alone afterwards) — beside 12 deselected, in 60 min; reconciled by the
   census (6,118 + 13). The door issued 76,751 certificates: 76,653 accepted, 88 unjudged, 8
   rejected and 2 on a kernel made to fall over — those ten each a test's own, the same ten
   by name as on the tree before. The run before the pins were turned, on the tightened tree
   uncommitted: 19 failed, 5,758 passed, 347 skipped, 1 xfailed, 12 deselected, in 58 min.
8. *The exhaustive pass, measured 2026-11-29/30 and pinned 2026-11-30.* Two passes of the
   committed tree, each on a copy whose hash was the same before and after, run side by side:
   12 passed in 9 h 25 min 53 s and in 9 h 24 min 49 s (13,703 s and 13,676 s in the engine's
   enumeration, 20,058 s and 20,018 s in the kernel-only walk). They agree on all six
   `exhaustive:` extents key for key, and their default keys are the ones item 6 pinned.
   - *Refusal.* 952,827 candidate moves: 220,865 applied and legal, 715,250 refused and
     illegal, 12,070 on the quotation apparatus and 4,636 on quotation-bearing graphs not
     judged, 6 past a search budget. No `applied/illegal` and no `refused/legal` cell.
   - *What moved against the tree before* (§3.3p, *Pinned*): 1,349 moves, each from
     `applied/legal` to `refused/illegal` — 1,324 iterations (831 in tier A, 473 in tier B, 20
     in tier S) and 25 deiterations (24 in tier A, 1 in tier B). No other rule's row changed
     in any layer, and `exhaustive:run` and `exhaustive:differential` did not change at all.
   - *Certificates.* 221,229 issued in each pass: 220,865 accepted, 364 unjudged — every one
     on quotation — none rejected.
   - *Soundness.* Of the 221,229 applied moves, 113,891 checked on every structure of one to
     three elements, 104,837 by seeded sample, 2,501 on graphs too large to evaluate. None
     fails.
   - *The kernel-only walk.* 303,015 licensed results built by the kernel and evaluated with
     the engine left out: 153,996 on every structure, 146,472 by sample, 2,547 too large.
     None fails. It is 1,349 fewer than before, the same moves no longer legal.
   The exhaustive pass was not run again on the pinned file; the default calculus suite was.

**The question that waits, restated.** I wrote here that R21 would take "the commonest Beta
move" out of the workshop. Measured, that overstated it. The common move — an edge iterated
into a cut from the area its own line stands in — has been the derived rule's since R11, and
no workshop interaction has offered ITERATE_AND_JOIN or DEITERATE_JOINED since R11 and R13.
R21 adds the rarer case, an edge inside a cut whose line stands further out (120 of the
default enumeration's 7,793 applied iterations; one of the corpus's 19 stored iterations and
deiterations). The workshop and the game refuse it now and name the derived rule, as they
have refused the other two forms. So the question is the standing one, not a new one:
whether the workshop and the game should offer the two derived rules as gestures of their
own — one move to the user, Dau's steps in the record, as `ProofChain` does. Put to the
author 2026-11-29.

*Tried by hand 2026-11-30, on this tree and on `main`, and it weighs more than "standing"
says.* The workshop's IT+ of `(P x)` into the cut of `*x (P x) ~[ (Q x) ]` gives
`*x (P x) ~[ *y (P y) (Q x) ]`, a copy on a line of its own, and nothing the workshop offers
joins it. Its IT− of the inner atom of `*x (P x) ~[ (P x) ]`, and of `(P "a") ~[ (P "a") ]`,
is refused. The game plays IT−, INS and DC−: on `~[ (P) ~[ (P) ] ]` the Skeptic's IT−
applies; on `~[ (Human "socrates") ~[ (Human "socrates") ] ]` and on
`~[ (Human *x) ~[ (Human x) ] ]` it is refused. So of these three boards the hot-seat game
takes its deiteration on the propositional one alone, and it has been so on `main` since R13.
Three boards tried by hand, not an enumeration of the game. Reported to the author with a
recommendation: offer the derived rule where the refusal now names it, applied only when the
user accepts, as the closure is offered; and let the game count DEITERATE_JOINED as a move
wherever a player may play IT−, which widens the game's stated rules and is the author's to say.

*Ruled and built 2026-11-30 (R23, R24).* Asked why the four moves were refused, the author was
given Dau's own text (Def 12.10's "V_e′ ⊆ V′"; Def 15.2's V′ := V×{1} ∪ V₀×{2}; Def 15.3's
proof as a sequence of rules of the calculus *or* transformation rules for ligatures; the
proof of Lemma 16.1, which adds a vertex and then iterates) and then asked whether a user must
learn the steps or they stay hidden. Answered: neither — one press, labelled before the click,
the steps in the record and in view. To the two questions that followed the author said "Yes
to both." Built on branch `derived-gestures`:

- `src/workshop_gestures.py` decides which rule a press is and performs the derived one. The
  workshop's `apply`, `rule-check` and `deiteration-original` routes ask it first and fall
  back to the protocol's own walk. No calculus-map module is changed.
- *IT−* of ink hooked onto a line it does not hold is DEITERATE_JOINED under the same button;
  any other refusal stands.
- *IT+* copies a line the selection names and leaves shared a line it does not name
  (ITERATE_AND_JOIN with those joins); `iteration_form="separate"` is Dau's one iteration.
  That reading of R23 was the builder's: it keeps R12 (the selection as named) and avoids
  a press that copies a bare line and merges it back to nothing. **The author confirmed it
  on 2026-11-30** ("confirm").
- One press is one stored step under the derived rule's name, with its steps in
  `parameters["derivation"]` and in its certificate. A press that amounts to one rule is
  stored under that rule's name.
- The page shows the label and the steps before the click, the derived step by name with its
  steps in the step list, and a checkbox for the separate copy.
- Held by `tests/test_workshop_gestures.py`, written first, through the routes; the page was
  also tried by hand in a browser on `peirce_modus_ponens`.
- *Found in the first full run's certificate log and repaired the same day:* the rule check
  performs the derived rule to say what the button will do, and the door counted each such
  question among the moves that were made. `calculus_certify.previewing()` marks the block;
  the door tallies its certificates under their way with `:dry-run`, keeps them from a
  recording opened outside it, and still raises on a rejected step. The two routes that only
  ask call `workshop_gestures.preview`.

`POST /api/transform/apply` is as it was. Found on the way and left: the page's scripts carry
no version in their address, so a browser holding an older `rule-buttons.js` shows the move
working and the label blank.

*The game, ruled and built 2026-11-30 (R25).* The game was not among the two questions, and
until it was ruled `endoporeutic_game.apply_move` refused a deiteration along a line: with one
constant on one line, "Socrates is human" under a cut is hooked onto the line its twin in the
model stands on, so IT− mapped a piece to the model on propositional boards only. Asked, the
author: "take a deiteration along a line as one move."

- `EndoporeuticGame.apply_move` performs `derived_rules.deiterate_joined` where the engine's
  own IT− refuses the candidate as ink hooked onto a line it does not hold — the refusal names
  the derived rule, and that wording is what is read. Any other refusal stands, and a closed
  copy is still one plain IT−.
- It is one move: the territory check is IT−'s, at the candidate's level; the turn passes
  once; the move is logged as DEITERATE_JOINED with the rule asked for and the steps
  (`GameState.played`, a `PlayedMove` per move; the history and the move log say the same).
- Every step goes through the door inside the derived rule. The contest route records the
  move under the derived rule's name with `parameters["derivation"]`, and its certificate —
  each step, with the graphs between — goes into the chain the contest saves and is
  re-checked on reading.
- The Agon page lists the move by name with its steps beneath.
- Held by `tests/test_epg_exemplar_scripts.py` (Script P) and `tests/test_agon_routes.py`,
  written first; the page was tried by hand in a browser. No calculus-map module is changed.

**Found on the way, and repaired the same day on the author's word ("repair"):** the Agon
page's role hint was older than the game's rules. Since 2026-09-07 both players play IT−, INS
and DC−; the page still told the Graphist "INS · IT+ · DC+" and the Grapheus "ERA · IT− · DC−"
and disabled the other buttons, so on the page the Graphist could not press IT− at all and
the Grapheus could not press INS. The page kept a list of its own, and that is what is gone:
`EndoporeuticGame.rules_for(player)` names the rules, the contest's payload carries them as
`rules`, and the page's hint and buttons read that. DC+, IT+ and ERA are shown as not rules
of the game for either player, which is what the engine answers whoever asks. Held by two
tests in `tests/test_agon_routes.py`, written first; seen in a browser, the Graphist making
R25's move from the page.

### 3.4 Which acts the soundness claim covers

A recorded history is not one derivation: it contains acts that revise the model by choice. The
project already classifies them (`src/proof_character.py`), and the certificate scheme adopts that
classification as a type on every recorded act:

| Class | Acts (current names) | Certificate |
|---|---|---|
| **Inferential primitive** | ERA, INS, IT+, IT−, DC+, DC−, the vertex, ligature, split/merge and constant rules | one kernel-checked step |
| **Inferential derived** | UI, DISCHARGE_TO_M, ABANDON_EPISODE, ENTERTAIN, the fused conveniences of §4 | the recorded expansion, every step kernel-checked |
| **Ampliative** | REVISE_M, REVISE_M(sibling), ADMIT_FACT, SCRIBE_AXIOM, SCRIBE_LAW, FOLD_NUMERAL, ADMIT_TO_M, RETRACT_FROM_M, DECAY, BANK_TO_M, PROPOSE | none — typed as a choice, never presented as an inference |
| **Neutral** | PEEL, TRACE_ALTERNATIVES, SURVEY_*, EXHIBIT, chain.fix | kernel checks the logical content is unchanged |
| **Extension** | QUOTE and the B-min quotation apparatus; definition.fold, definition.unfold | outside Dau's Beta: its own soundness argument (§6) |
| **Composition** | everything named under `compose.` — regime-1 drafting, up to and including `compose.fix_graph` | none — outside the claim: a workshop history is certified from the point its graph is fixed |

The last row and the five names added to the rows above it are the author's ruling of 2026-11-25
(R10). Composition is a sixth class because drafting is neither an inference nor a revision of a
model; calling it ampliative would have said it was the second.

Opaque derived steps (`apply_derived` without a recorded expansion) are not admitted to a certified
history.

**The soundness statement this yields:** between any two ampliative acts, the inferential steps of a
recorded history form a derivation in Dau's calculus, every step checked by the kernel; by Dau's
soundness theorem (the project cites Ch. 17), the later graph is entailed by the earlier. That
holds unconditionally on everything outside the trusted base. It is conditional on the kernel
implementing Dau's definitions correctly — which the Tarski differential testing already examines,
and which a mechanization would settle (§9).

## 4. The seventeen entries, resolved

The resolutions follow the rulings in §1. "Conform" means the engine performs exactly the move
named, or refuses it. Several entries share a mechanism, so the fixes are fewer than the entries.

### 4.1 Fused or enlarged moves — split into discrete steps

**`era-also-erases-the-vertex-it-isolates`** (structure, PROVISIONAL, 5,860 exhaustive). Dau
Def 15.2 (p.165): erasing an edge removes the edge only, V^(e) := V. The engine's erasure closure
(`subgraph_closure_validator.analyze_closure(..., for_erasure=True)`, via `ERAInteraction`,
`rule_interaction.py:493`) adds each vertex the erasure isolates in the edge's own context, and
erases it too. **Resolution: split.** ERA of a named edge performs Dau's edge clause and leaves the
isolated vertex; erasing that vertex is a separate step (VERTEX_ERA, or CONSTANT_EXISTENCE for a
constant — 180 of the 250 default-mode moves involve constants). This also resolves
`era-closure-drags-a-quoting-name` (4.3), whose refusal is caused by the same closure. *Drawing
consequence:* an isolated heavy dot now remains on the sheet after an edge is erased; the
correspondence check must cover that state (it should already — verify).
**Built 2026-11-26 (§3.3d); retired.** The correspondence check covers the state.

**`it-plus-reuses-a-selected-vertex-in-a-deeper-context`** (structure, PROVISIONAL, 1,903).
Dau Def 15.2 iteration (p.166) copies every vertex of the subgraph: V′ := V×{1} ∪ V0×{2}.
`IterationRule` (`formal_transformation_rules.py:1290`) maps each selected top-level vertex to
itself when the target is deeper, extending the line instead — the ledger identifies this as Dau's
copy, plus a ligature extension (Def 15.2 second clause, p.164), plus a merge (Def 16.6 / Lemma
16.7, pp.175–178). **Resolution: split** into those three recorded steps, IT+ copying every vertex.
**Ruled 2026-11-25 (R2, option A):** the second clause of the iteration rule (p.164) is a rule in
its own right. On that reading the expansion appears to be four steps, not three — extend the line
into the cut by the second clause; iterate with the copy linked to the new vertex; merge; merge
(§7a). **Not yet reproduced on a graph; reproduce it before building it,** and count the steps
then. The kernel needs a judgement for the second clause, which it does not have today.
**A defect to fix on the way:** where the selection is an isolated vertex (56 of 78 default-mode
moves) the engine reports success and inserts nothing; Dau inserts a copy. **Interaction to check:**
`derived_rules.universal_instantiation` composes IT+ → `=` → merge on the assumption that IT+
produces a fresh line; after this change that assumption becomes exactly true, and the
implementing session must confirm UI does not now join twice (caution 4: read what the module says
about itself). **Ruled 2026-11-26 (R11):** the same holds for a vertex the selection does not name
but a named edge reaches in the selection's own context — conform, not annotate (§7).
**Built 2026-11-26 (§3.3e); retired.** The expansion was reproduced by hand first and is four
steps into a deeper context, two into the same one. The kernel judges the second clause
(`ITERATE_VERTEX`) and iteration with a link. The isolated vertex is copied. Universal
instantiation does not join twice; it starts from the derived rule so that a sheet constant its
body mentions stays on one line.

**`vertex-era-erases-a-line-with-its-edges`** (refusal, SEVERE, PROVISIONAL, 2,608) and its soundness
half **`vertex-era-erases-a-line-not-an-equivalence`** (PROVISIONAL, 1,900). Dau Def 15.2 (p.166):
the vertex rule erases a vertex with E_v = ∅ only, and is an equivalence. The engine has no
vertex-erasure entry point; ERA auto-expands the vertex to the vertex with all its edges.
**Resolution: a VERTEX_ERA entry point of its own**, erasing an isolated vertex in any context
(constants via CONSTANT_EXISTENCE), refusing a vertex with edges and saying which edges must be
erased first. Erasing a line with its edges becomes discrete steps: ERA of each edge (positive
context), then VERTEX_ERA — or one ERA of the closed subgraph, *if the user names it*. Vertex
erasure is an equivalence again. Also resolves `vertex-era-positive-only` (4.3).
**Built 2026-11-26 (§3.3c); both entries retired.**

### 4.2 Larger move than named — conform by refusing, with a proposal

**`era-auto-closes-a-vertex-selection`** (refusal, SEVERE, PROVISIONAL, 9,911 — 9,891 until item 2 uncovered twenty more, §3.3d). Dau Def 15.2
(pp.164–165) erases an edge, an isolated vertex, or a closed subgraph (Def 12.10, p.134:
E_v ⊆ E′ for every selected vertex). Named a vertex without all its edges, the engine erases the
closure. **Resolution: refuse the named selection; offer the closure as a proposal.** The analyser
keeps its job — it computes the closure — but `allow_expansion=True` leaves the apply path; the UI
may present "erase the closed subgraph this generates?", and if accepted, *that* is the move named
and recorded.
**Built 2026-11-26 (§3.3f); retired.**

**`it-plus-auto-closes-a-vertex-selection`** (structure, PROVISIONAL, 10,802). Dau Def 15.2
iteration copies a not-necessarily-closed subgraph (Def 12.10), so a vertex named without its edges
is iterated as a vertex. `ITPlusInteraction` closes first (`rule_interaction.py:743`).
**Resolution: conform** — iterate exactly the named subgraph; offer the closure as a proposal on the
same terms as ERA.
**Built 2026-11-26 (§3.3f; R12); retired.**

**`dc-plus-ignores-target`** (refusal, SEVERE, PROVISIONAL, 22,366). Dau Def 15.2 (p.164) inserts
a double cut in the context whose contents it encloses. Given a subject and a different spot,
`DCPlusInteraction.build_context` (`rule_interaction.py:330`) ignores the spot. **Resolution:
refuse** when a spot is given that is not the subject's own area. Related, and to be decided at the
same time: with neither subject nor spot the protocol wraps the whole sheet (`:336–339`) — Dau-legal,
but a move nobody named; the recorded step must name the selection it actually enclosed.
**Built 2026-11-27 (§3.3g; R4); retired.**

### 4.3 Refusals — complete where cheap, otherwise annotate

**Named-with-contents normalisation** — `dc-plus-refuses-a-cut-named-with-its-contents` (5,824),
`era-refuses-…` (6,158), `it-plus-refuses-…` (7,540 — 7,154 until item 3's linked iterations met the same restriction, §3.3e), `it-minus-refuses-…` (18). By Def 12.10 a
cut named with some of its contents names the same subgraph as the cut alone. **Resolution:** one
shared normaliser (`tops`, already in the oracle) applied before the same-area check in all four
interactions. **Open:** at tier A, IT− refuses the top-elements-only move too (0 of 8 applied), so
for IT− the normaliser may not be the whole story; investigate before claiming it fixed.
**Built 2026-11-27 (§3.3h); all four retired.** The tier-A IT− remainder is the next
entry's restriction and not a naming question; it is counted there now.

**`era-closure-drags-a-quoting-name`** (18) — resolved by the edge-only erasure of 4.1.
**Built 2026-11-26 (§3.3d); retired.**

**`heavy-dot-negative-only`** (3,140) — Dau Def 15.2 (pp.164, 166) inserts an isolated vertex in
any context. `HEAVY_DOT` (`formal_transformation_rules.py:1809`) refuses positive contexts.
**Resolution: conform.** (Sound because Dau's structures have non-empty universes.)
**Built 2026-11-27 (§3.3j); retired.**

**`vertex-era-positive-only`** (298) — resolved by the VERTEX_ERA entry point of 4.1.
**Built 2026-11-26 (§3.3c); retired.**

**`ins-edge-has-no-entry-point`** (8) — inserting an edge onto vertices already present in a
negative context (the inverse of edge erasure, p.165). **Resolution:** an INS_EDGE entry point that
takes a relation name and existing vertex ids, not standalone EGIF. The kernel's `_ins_edge`
already judges it.
**Built 2026-11-28 (§3.3k); retired.** The last sentence above was not so: `_ins_edge` judged
legality for one vertex and built no result. §3.3k records the two kernel changes.

**`it-minus-strictly-enclosing-only`** (512) — iteration may copy into c = ctx(G0), so deiteration
may remove a copy whose original sits in the same context. `ITMinusInteraction`
(`rule_interaction.py:880–925`) searches strictly enclosing areas only. **Resolution: conform** —
include the candidate's own area, with the original disjoint from the copy. Since item 6
the entry also holds the twin-cut moves named with their contents (516 keys; §3.3h).
**Built 2026-11-27 (§3.3i); retired.** At the exhaustive bounds 42 tier-A moves stay
refused though the kernel allows them, for another reason: they are ledgered provisionally
as `it-minus-source-vertex-is-the-line-the-candidate-shares` and are part of R13.

**`move-branches-tries-one-direction-only`** (36) — Lemma 16.1 with symmetric Θ licenses the move
when some hook on either vertex qualifies; the engine fixes v_a by `_canonical_vertex_order`
(`ligature_manipulation_rules.py:243`). **Resolution: try both orientations** — the ledger's own
prescription, which explicitly warns against relaxing the side condition instead.
**Built 2026-11-28 (§3.3l); retired.**

### 4.4 Rules with no entry point

`CONSTANT_EXISTENCE` is **in scope**: §4.1 needs it the moment an isolated constant is erased or
inserted, and the kernel must be able to name it (`legal()` does not judge it today:
`judged=False`). `ORIENT_IDENTITY`, `LIGATURE_VERTEX` and `SEPARATE_CONSTANT`
are completeness work, scheduled after §8's criteria are met, and disclosed until then. The
"Beta-complete" claim in `docs/CONTRIBUTION_AND_PRIOR_ART.md` (lines 61 and 459) is withdrawn now.

**`CONSTANT_IDENTITY` is in scope too (R7 as amended, ruled 2026-11-25).** The Phase 0 map found
that `world_scroll.discharge_episode` runs `vertex_scope.normalize_constants` after its three rules
(§3.3a, finding 2), so DISCHARGE_TO_M — inferential-derived, "every step kernel-checked" (§3.4) —
contains a graph change that no rule in scope could name. The alternative, recording the
normalisation as an act that is not an inference, was declined: the result is not `same_graph` to
its input, so it could not be certified as content-identity, and it sits inside the act by which a
fact enters M by inference.

The rule, read from the book on 2026-11-25 (Def 24.10, p.271; `pdftotext` of
`docs/references/mathematical_logic_with_diagrams.pdf`):

> **Constant Identity Rule.** Let C ∈ C be a constant name. Let v, w be vertices with
> ρ(v) = ρ(w) = C. Let c be a context with c ≤ ctx(v) and c ≤ ctx(w). Then arbitrary
> identity-links id with ν(id) = (ve, vf) may be inserted into d or erased from c.
>
> **Existence of Constants Rule.** Let C be a constant name. In each context c, we may add a fresh
> vertex v with ρ(v) = C. Vice versa, if v is an isolated vertex with ρ(v) = C v may be erased
> from c.

The link goes into a context enclosed by *both* vertices, so two same-name vertices in sibling
cuts cannot be linked directly. The expansion the normaliser's move appears to have — **a reading,
not yet reproduced on a graph, and to be reproduced before it is built:**

- the survivor already dominates the twin: CONSTANT_IDENTITY (the link, in the twin's context),
  then MERGE_VERTICES (Def 16.6, p.176), once per twin;
- twins in sibling cuts: CONSTANT_EXISTENCE of a fresh vertex at their least common area first,
  then the same pair per twin.

CONSTANT_IDENTITY is therefore sufficient only together with CONSTANT_EXISTENCE and a checked
merge — and production's merges are today the unchecked private operation (§3.3a, finding 5).
ADMIT_TO_M's join (§3.3a, finding 3) is the same move and takes the same recorded expansion,
though as an ampliative act it owes no certificate.

Two readings rode with this and were the author's. **Both were confirmed on 2026-11-25 (R2):** the rule's intended text is ν(id) = (v, w), inserted into c; and Def 16.6's merge covers two vertices carrying the same constant.

1. **The printed rule is corrupt.** "ν(id) = (ve, vf)" names vertices of the Functional Property
   Rule stated just above it, and "inserted into d" names a context the rule never introduces.
   The reading taken is ν(id) = (v, w) and "into c".
2. **Merging two constant vertices.** §24.4 (p.275) carries the Chapter 16 results over to
   vertex-based EGIs "as long as we do not change the set of its labels", which a merge of two
   C-labelled vertices satisfies. No Chapter 24 restatement of Def 16.6 itself was found.

**Until Phase 3 builds the expansion, the discharge's normalisation is one unrecorded step.**
Phase 2's observe-mode kernel will reject it, and it is in no ledger entry today. Phase 2 gives it
a named entry, so that the gate's "and nothing else" stays true.

**Built 2026-11-26 (§3.3c).** Both expansions were reproduced by hand first
(`tests/test_conformance_expansions.py`) and are now what the engine performs; the kernel judges
CONSTANT_EXISTENCE and CONSTANT_IDENTITY, and the paragraph above describes the state before.

## 5. Stored histories

Splitting moves changes what replaying an old chain produces. The tomos corpus records 17 ERA,
5 IT+ and 4 UI steps among its chains, and roughly 99,000 gitignored `runs/` artifacts must stay
loadable. *(Measured 2026-11-28, §5a item 7: part of that archive did not load before this arc
began — 7,176 of the 67,980 states its chains name — and the author ruled that day that the core
is not changed for it, R17. "Must stay loadable" was written without that measurement.)*

**Proposed:** every chain step gains a `rule_version`. Steps recorded before the change replay
through a *legacy expansion* that emits the discrete, kernel-checked steps the old fused move
amounted to — the ledger's measurements say what each was (`orphans_erased`, the
copy-extend-merge triple, the closed subgraph). The 52 corpus universes are then regenerated so the
exemplars show conforming proofs, with `same_graph` asserted per file before each rewrite (the
discipline the 2026-09-24 alphabet migration used). Ruling required (§7, R5).

### 5a What Phase 4 built, up to the corpus (2026-11-28)

The directive gives Phase 4 three sentences. This section says what was built from them, what
each choice was, and where the work stopped: before the corpus is regenerated, which waits for
the author.

**The last production departure went first.** `ui-scribes-its-identity-edge-by-no-rule` was to
stand "until item 9 gives INS_EDGE an entry point" (§3.3e). Item 9 gave it one and did not use
it. `derived_rules.universal_instantiation` and `instantiate_to_lines` now join by two rules
through the door — an edge insertion (Def 15.2, p.165) and the checked merge (Def 16.6, p.176) —
where they scribed the identity edge with the data model's own `with_edge` and merged by the
operation that checks nothing. `KNOWN_DEPARTURES` is empty, and no production module calls
`merge_unchecked`.
- *What the insertion refuses.* An edge is inserted only into a negative context. The join's
  edge stands in the copy's own area, so instantiating a universal into a negative area — where
  that area is positive — is now refused. Until this change the edge was scribed there unasked,
  and the step was an assertion made in a positive context: from ¬∀x φ(x) it produced ¬φ(s).
- *A test was passing because of it* (CLAUDE.md, standing caution 3).
  `test_universal_instantiation_keeps_a_line_standing_beside_the_universal`, written with item
  3, instantiated into a single empty cut. Its fixture now instantiates into the inner area of a
  double cut, and the refused case is held in `tests/test_certify_departures.py`.
- *The corpus's own uses are unaffected.* The three builders that call the two rules
  (`build_barbara_chain`, `build_group_identity_chain`, `build_swan_episode`) build, in memory,
  states `same_graph` to the stored ones — with one exception that is not this change's, below.
- The `edge_id` and `edge_id_prefix` arguments are gone: the engine mints the edge's id.

**The door enforces.** `calculus_certify.MODE` defaults to `"enforce"`; `ARISBE_CERTIFY=observe`
restores the counting-only behaviour, for measuring a tree.
- *Measured before the default was turned.* A full suite on the committed tree of item 10 with
  the environment variable set to `enforce`: one test failed that did not fail without it,
  `test_observe_mode_counts_a_rejection_and_changes_nothing` — the test of observe mode itself —
  and the certificate tally was the observe run's, row for row (in the suite's own process: 62,396
  accepted, 92 unjudged, 3 rejected, 1 crashed in the kernel).
- *What raises.* A rejected step, and nothing else: §3.3 says the door raises "when the kernel
  rejects a step". A step the kernel cannot judge and a kernel that falls over reach the caller
  with the engine's graph and a certificate that says which it was. Held by test.
- *The routes.* `POST /ergasterion/sessions/{id}/apply` and `POST /api/transform/apply` answer
  `CALCULUS_VIOLATION` and leave the session as it was. The workshop's dry run never raises.

**The certificate is stored with the step.** `src/certificate_record.py` (new) holds the stored
form and its re-check; `tomos_service.ChainStep` gains two fields, `rule_version` and
`certificate`.
- *The record.* The moves the step amounts to, in order, each with the kernel's verdict when it
  was issued; and, where there is more than one move, the graph each but the last produced.
  With the step's two stored states that is every graph the kernel needs to check the record
  again without replaying anything.
- *How a step comes by it.* `calculus_certify.recording()` collects every certificate the door
  issues while a block runs, with the graph each was issued on and the graph it vouches for.
  `ProofChain.apply_derived` runs its transform inside one, so a derived rule's record holds
  its expansion without the rule having to hand its certificates back. `ProofChain.apply`, the
  workshop's apply route and the contest's move route record the one certificate each issues.
- *Chain of custody (R9) is checked at the record.* The first certificate must have been issued
  on the step's source, each next on the graph the one before produced, and the last must have
  produced the step's result. A record that does not join up is rejected even when each of its
  certificates is accepted, and — unless the door is in observe mode — the step raises
  `CalculusViolation` and is not recorded.
- *By class (§3.4).* An inference, primitive or derived, records its moves. A neutral act
  records that the graph is as it was (R6), and is refused if it is not. An ampliative act, a
  composition step and an extension record none.
- *`rule_version`.* 1 is written on every step recorded from now on: the reading of Dau's rules
  that Phase 3 left. A step without the field is version 0.
- *No calculus-map module was changed.* The history a universe of discourse keeps on disk is
  `tomos_service`'s chain (`history/chain.jsonl`), which is not on the map.
  `egi_transformation_history` is reached in production only by the contest's in-memory state,
  and the contest's certificate travels on its own move record instead.

**Certificates are re-checked on load.** `TomosService.load_chain` and the scratch store's
`load` have the kernel check every stored certificate on the stored states
(`tomos_service.recheck_chain`), and refuse the chain with `CertificateRejected` at the first
one the kernel rejects — as `load_uod` refuses a record that fails §3.3. `load_chain(…,
recheck=False)` reads such a chain anyway.
- *The re-check reaches no engine code.* Held two ways: `certificate_record`'s imports are read
  by a test, and a re-check is run with the engine's entry points replaced by functions that
  raise.
- *What it catches,* each held by test: a renamed move, a missing step, a stored state altered
  on disk (the certificate that vouched for it fails), another source or result.
- *A chain written before certificates were* reads as it did and is written back byte for byte:
  the two fields are written only where a step has them.

**The legacy expansion (R5), as measured.** §5 proposed that a step recorded before the change
replay "through a legacy expansion that emits the discrete, kernel-checked steps the old fused
move amounted to". `certificate_record.legacy_record` replays a version-0 primitive step from
its stored source through the door, by the parameters it recorded, and returns the replay's
certificate when the replay reproduces the stored result. `chain_report(chain)` says, step by
step, what vouches for a chain.
- *The corpus:* 146 steps in 35 chains, all version 0. The 66 primitive steps and the 34
  neutral acts stand by today's replay; the 40 ampliative and extension steps are outside the
  claim; the six derived inferences — four UI, one ENTERTAIN, one DISCHARGE_TO_M — have nothing
  that vouches for them. They recorded neither an expansion nor the arguments to rebuild one
  from (a UI step does not say which cut was instantiated to which line), so no legacy
  expansion can be computed for them; regeneration re-records them. Pinned by
  `test_what_vouches_for_each_step_the_corpus_records`.
- *The `runs/` archive:* read whole on 2026-11-28, one state at a time (it is 63 GB). All 2,303
  chains parse with the Phase 4 reader: 65,677 steps, every one version 0 and none carrying a
  certificate, so a load has nothing to re-check. 65,669 of the steps are ampliative; the 8
  primitive steps (7 DC+, 1 INS) each stand by today's replay. **Of the 67,980 states those
  chains name, 60,804 load and 7,176 do not**, in 476 of the chains — and did not before
  Phase 4, which changed neither `egi_core_dau` nor `egi_io`. Item 7 below.
- *What was not built.* The three expansions §5 names — the erasure that also took its orphans,
  the copy-extend-merge triple, the closed subgraph. No stored primitive step needs one: each
  replays as the one move it is recorded as. They are left unbuilt and said so; a stored step
  that does need one is reported as not vouched for, with the reason.

**Left for the author** — as written at the stop. Items 1, 2, 3, 6 and 7 were ruled on or
settled the same day; each says so.
1. *Regenerating the corpus* — the directive's stop. **Ruled 2026-11-28: yes (R14); written the
   same day, §5b.** What it would do, as measured: attach to
   each of the 66 primitive steps and 34 neutral acts the certificate its replay earns (no
   state changes), and rebuild the six derived steps through their builders so each records
   its expansion.
2. *R13 is best ruled first.* Conforming it changes how the kernel judges four of the corpus's
   eight recorded IT− steps, and so their certificates; that would be `rule_version` 2 and a
   second regeneration. **Ruled first, 2026-11-28 (§3.3m), so the corpus was regenerated once,
   at version 1.**
3. *`build_group_identity_chain` does not build the same chain twice.* Its locators take "the
   first" of two edges from a set, so which of two symmetric steps comes first follows the
   process's hash seed: under six seeds, three built a chain whose intermediate states differ
   from the stored ones (the final state is the same). Found while checking the builders
   against the corpus; it predates this change, and regeneration with `same_graph` asserted per
   file needs it settled. **Settled 2026-11-28 (§5b): its locators read the state.**
4. *The contest's stored steps are named by rule and role* (`"INS (Graphist)"`), which no act
   class knows. Their certificates are stored and re-checked; `chain_report` reports a stored
   certificate whatever the act's name.
5. *`POST /api/transform/apply` keeps an undo stack, not a chain,* so its certificates are
   issued, enforced and not stored.
6. *An unjudged step is recorded as unjudged and does not raise.* The full suite's 92 are
   49 on the quotation apparatus (B-min is Arisbe's, not Dau's), 37 iterations and deiterations on a quotation-bearing graph, and 6 deiterations whose copy an identity edge links to ink outside it (Def 15.2's Θ clause, p.166, which the kernel does not model). Whether a certified history may carry one is not said by §3.3 or §8. **Ruled 2026-11-28 (R15): it does not raise, is stored as unjudged, and a history holding one is reported as certified except those named steps; it is never counted as certified.** Since R13 the last six are judged.
7. *Part of the `runs/` archive does not load, and Phase 4 did not make it so.* The core
   refuses 7,176 of the 67,980 states the archive's chains name. 6,802 hold a name that is
   both the constant on a vertex and a binary relation — Wikidata's "author", "publisher",
   "country": the alphabet derived from the ink since 2026-09-24 puts such a name in C at
   arity 2, and `_validate_alphabet_and_rho` refuses it. Those files stored no alphabet, so
   until then nothing was checked. The other 374, in runs 8 and 12, violate Def 12.5, which
   is enforced at construction since 2026-09-17 (`d20b700`). The runs were written in July.
   Chains with such a state, by run: run6 207, run5b 188, run5 48, run12 24, run8 7, run1 2.
   §5 says the archive "must stay loadable"; the alphabet arc's measurement on 2026-09-24
   was of the 133 corpus graphs and not of the archive. Whether a vertex's constant and a
   relation of the same name are one name in Dau's alphabet (Def 23.1) is a reading, and the
   author's. Nothing was changed. **Ruled 2026-11-28 (R17): no change to the core.** Def 23.1
   takes C, F and R pairwise disjoint, so the refusal stands; a live Wikidata run would meet it
   today — the parser refuses `(author "author" "Dickens")` — and that is not docketed.

**Measured 2026-11-28 on one tree.** Full suite on the tree this section describes, before the section was written: 5,968
outcomes = 5,955 selected + 13 module-level skips, reconciled by `suite_census.py --against`;
5,621 passed, 345 skipped, 1 xfailed, 1 failed (`test_memory_stability`, the documented
flake), 10 deselected; 66 min beside the archive read. That is 35 outcomes more than item
10's 5,933, all new tests: 12 in `test_certificate_record.py`, 14 in
`test_chain_certificates.py`, 4 in `test_ergasterion_routes.py`, 2 net in each of
`test_calculus_certify.py` and `test_certify_departures.py`, 1 in
`test_transformation_routes.py`.
- *Certificates, in the suite's own process:* 62,698 issued — 62,594 accepted, 94 unjudged, 8
  rejected, 2 crashed in the kernel. The 8 rejections and the 2 crashes are test cases built
  to be rejected or to crash, each named in the log by its test; 2 of the 94 are tests'
  stand-ins and the other 92 are those of item 6 above. The way `merge-unchecked` fell from
  89 certificates to 1, and that one is a departure built by hand in
  `test_certificate_record.py`. Eighteen subprocesses the suite starts issued 9,579 more, all
  accepted.
- *The exhaustive calculus pass:* measured after this was first written, on the tree of `498c53e` under the
  enforcing door: 10 passed, 13 skipped, 5,955 deselected, 3 h 36 min on a machine shared
  throughout. 219,160 certificates were issued — 218,700 accepted, 460 unjudged, none
  rejected — so enforcement raises nowhere at the exhaustive bounds. The unjudged are 364 on
  Arisbe's quotation apparatus and 96 deiterations on Def 15.2's Θ clause, which R13's
  conformance (§3.3m) has the kernel judge. Phase 5 runs the pass again on the frozen tree.

### 5b The corpus regenerated (2026-11-28)

Written on the author's rulings of that day (R14): a tool written test-first, a dry run shown per
file before anything was rewritten, after R13's work; and, the dry run shown, "1. yes".

**What was written.** `tools/regenerate_corpus_certificates.py --write`, once, on the corpus's 35
chains and 146 recorded steps:
- 102 steps had the certificate attached that each earns today — the 62 primitive steps that
  replay as the one move they are recorded as, the 34 neutral acts, and the 6 derived
  inferences that had recorded no expansion (four UI, one ENTERTAIN, one DISCHARGE_TO_M);
- 4 steps were re-recorded as DEITERATE_JOINED with their expansion — `beta_modus_ponens` step
  1, `beta_converse_mp` step 1, `group_identity` steps 4 and 5, each an `IT-` of a copy standing
  on its original's own line (§3.3m). This is R5's legacy expansion, and its one use;
- 40 steps — 35 ampliative, 5 extension — were left as they are, outside the claim (§3.4);
- no certificate is unjudged, and the tool reported no problem.
33 of the 35 `history/chain.jsonl` files changed, 106 of their 181 lines, 94,652 → 193,477
bytes. `numeral_three_unfolds` and `peirce_order_1881` hold only steps outside the claim and
were not touched.

**No state file was rewritten.** The directive asked that `same_graph` be asserted per file
before each rewrite. The tool does more and less: it changes no state at all, so every stored
graph is held byte for byte, and what it asserts with `same_graph` is that each certificate's
last move produces the stored result on the stored source. A line of a step that gains nothing
is written back byte for byte; a line that gains is its own parsed record plus `rule_version`
and `certificate`.

**How each class comes by its certificate.**
- *A primitive step:* `certificate_record.legacy_record` — the replay from the stored source
  through the door, by the recorded parameters.
- *A neutral act:* that the two stored graphs are the same graph (R6).
- *A derived step:* the corpus's builder is run in memory and the transform it hands
  `ProofChain.apply_derived` for that step is captured, then applied to the **stored** source
  inside `calculus_certify.recording()`. The certificate is of the stored states, in their own
  ids, and the builder's fresh ones are never written.
- *Then, per chain:* the kernel re-checks every stored certificate (`recheck_chain`), and every
  inference and neutral act must read `certified`. A chain with any problem is reported and not
  written; `tests/test_regenerate_corpus_certificates.py` holds that on a doctored state.

**What vouches for the corpus now.** 62 primitive steps, 10 derived and 34 neutral acts by a
stored certificate the kernel accepts on re-check; 35 ampliative and 5 extension not asked.
Nothing stands by replay and nothing by nothing (`test_what_vouches_for_each_step_the_corpus_records`,
which held 66 and 34 by replay and 6 by nothing until then). Run again, the tool has nothing to
do, and `test_the_corpus_gives_the_tool_nothing_to_do` fails by name on a chain added to the
corpus without its certificates.

**One version, one regeneration.** §5a's item 2 warned that conforming R13 after a regeneration
would want `rule_version` 2 and a second pass. R13 was ruled and built first, so every stored
certificate is of version 1 — Phase 3's reading with R13 — and no chain holds two.

**The builders build the same chain twice** (§5a, item 3). `build_group_identity_chain` took
"the first" of two edges from a set, and its closures held ids of a fresh parse; its locators
now read the state they are applied to, so they work on the stored states as on the builder's
own. Under six hash seeds the builders of barbara, group identity, both Beta proofs and the
swan episode build states `same_graph` to the stored ones, and the dry run — which also runs
the discharge episode's builder — reported no problem under any of the six.

**The corpus as it was** is kept for the tests: `tests/fixtures/corpus_before_certificates/`
freezes eight chains as they stood before the write (59 files), and
`tests/test_regenerate_corpus_certificates.py` runs the tool on a copy of them — what each
class gains, the ten expansions by name, that untouched lines are byte-identical, that only
chain files change, that the result re-checks, and that a second run changes nothing.

**Left by the regeneration, for the author.**
- *`parameters.derivation` is not the stored expansion.* Where a step was not renamed the tool
  left its parameters as recorded. `episode_discharge`'s ENTERTAIN and DISCHARGE_TO_M still
  list the rule names of the day they were recorded (`DC+ · IT+ · IT+ · INS` and
  `IT- · IT- · IT- · DC-`) beside certificates that hold today's seven and nine moves. The
  polarity gate accepts both forms. Whether a recorded parameter should be rewritten to agree
  is a question about what a record is.
- *The linear forms, drawings and `uod.json` of the four re-recorded chains are unchanged;*
  their graphs did not change. Only the step's name and parameters did.
- *The archive* (`runs/`) was not regenerated: 65,669 of its 65,677 steps are ampliative, and
  its 8 primitive steps stand by replay (§5a).

## 6. Out of scope, declared

- **The language of a universe of discourse (Σ).** Dau's rules hold Σ fixed; INS can silently grow
  it (docket item 10). Inserting a new relation name in a negative context is sound over the
  extended language, so this is not a soundness gap, but the certificate records it as a language
  act once item 10 lands. Until then the kernel checks steps over the graph's derived alphabet and
  the gap is disclosed.
- **The quotation extension (B-min).** Quotation ovals, quoting names, `sort` and `quotation` are
  Arisbe's, not Dau's Beta. Its conservativity argument (ROADMAP thesis iii; Dau Ch. 26's
  reduction) is a separate document. Until it exists, a history containing QUOTE is certified on
  its Beta steps and says so.
- **Completeness** beyond §4.3, CONSTANT_EXISTENCE and CONSTANT_IDENTITY.

## 7. Rulings required

| # | Question | Proposed | Status |
|---|---|---|---|
| R1 | Fused moves become discrete recorded steps; conveniences become derived rules with recorded expansions | Yes | **Ruled 2026-11-25** |
| R2 | Confirm the seven PROVISIONAL readings of Def 15.2 / Def 12.10 (ledger entries 0, 2, 11, 13, 14, 15, 16) against the book — above all, what Def 15.2's second clause (p.164) licenses, which fixes the discrete steps of the IT+ split. Added with the R7 amendment: the two Chapter 24 readings in §4.4 (the corrupt printed text of the Constant Identity Rule; whether Def 16.6's merge covers two constant vertices) | — | **Ruled 2026-11-25: every reading confirmed.** The seven PROVISIONAL readings stand as the ledger states them, with the author's confirmation against the book; the second iteration clause (p.164) is a rule in its own right (option A of §7a); the two Chapter 24 readings of §4.4 are confirmed. The print oddities listed in §7a are read as that section reads them. The ledger's seven entries still carry their "PROVISIONAL — for the author" prefix, which `tests/calculus_adjudication.py` generates; each entry is retired by its Phase 3 family rather than re-worded |
| R3 | Enlarged selections (ERA, IT+): refuse and offer the closure as an explicit proposal, rather than refuse outright | Refuse + propose | **Ruled 2026-11-25: refuse + propose** |
| R4 | DC+ with neither subject nor spot: keep the whole-sheet convenience, recording the enclosed selection; or remove it | Keep, recorded | **Ruled 2026-11-25: keep, recorded** |
| R5 | Stored chains: `rule_version` + legacy expansion; regenerate the corpus exemplars | Yes | **Ruled 2026-11-25: yes** |
| R6 | Neutral acts (PEEL, TRACE_ALTERNATIVES, SURVEY_*) certified as content-identity; QUOTE as a declared extension | Yes | **Ruled 2026-11-25: yes** |
| R7 | CONSTANT_EXISTENCE implemented in this arc; the other four missing rules after it | Yes | **Ruled 2026-11-25: yes. Amended the same day, after the Phase 0 map (§3.3a, finding 2): CONSTANT_IDENTITY is implemented in this arc as well; the other three after it** |
| R8 | The fused iterate-and-join survives as a named derived rule (or is retired in favour of UI) | Keep as derived | **Ruled 2026-11-25: named derived rule (e.g. ITERATE_AND_JOIN), expanding to copy, extend, merge** |
| R10 | The six act names §3.4 did not class | REVISE_M(sibling) ampliative; EXHIBIT and chain.fix neutral; definition.fold/unfold extension; `compose.*` a sixth class | **Ruled 2026-11-25: as proposed, with composition a sixth class** (§3.4) |
| R11 | IT+ where a named edge reaches a vertex the selection does not name, standing in the selection's own context. The kernel accepts two results as one IT+ step: that vertex reused by the copy, or copied with it. Of the default run's 2,190 applied IT+ moves (measured 2026-11-26, read-only, before item 3), 370 reuse such a vertex and are accepted (170 into a deeper context, 191 into the same one, 9 mixed), 283 copy every such vertex, 1,008 have nothing to choose, 514 match no licensed form and 15 are unjudged. Def 15.2's formal statement (p.166) copies every vertex of the subgraph. Conform the reused form, or annotate it as a second licensed form | — | **Ruled 2026-11-26: "Conform."** *The implementing session's reading of that word, to be corrected by the author where it is wrong:* (1) one IT+ step copies every vertex of the subgraph the selection generates — the named vertices and each vertex in the selection's context that a named edge reaches; the reused form is no longer accepted as one step. (2) The engine's IT+ copies them for a same-context and a deeper target alike, and an isolated vertex named alone is copied (today the engine reports success and inserts nothing). (3) Reuse becomes a derived rule with recorded steps (R8): into the same context, iterate with the copy linked to the original, then merge; into a deeper one, extend by the second iteration clause, iterate with the link, merge, merge (§7a). (4) The kernel gains two judgements: the second iteration clause, and iteration with a link to a vertex already in the target context (W_v). (5) An edge hooked to a vertex in an *enclosing* context is annotated, not conformed: joining a copy of that vertex back needs "adding a generic vertex to a ligature" (Def 24.10's LIGATURE_VERTEX), which is scheduled after this arc. **Not covered by the ruling as read:** the mirror case in IT−, which is brought to the author with measurements at item 7 |
| R9 | Chain of custody: each certificate step is issued on the graph the previous one vouched for (§3.2) | Yes | **Ruled 2026-11-25: confirmed**, after Phase 2 found two changes made between accepted steps |
| R12 | IT+ of a selection its closure would enlarge (a vertex named without its edges). The directive's item 4 and the R3 row say such selections are "refused, with the closure offered"; §4.2 says IT+ conforms by iterating exactly the subgraph named. They disagree, and for IT+ the difference is real: erasing a vertex without its edges is illegal in Dau, iterating one is legal (Def 15.2 copies a subgraph that need not be closed, Def 12.10). Put to the author on 2026-11-26 as A (iterate what is named; the closure offered as an alternative) or B (refuse and offer; a Dau-legal move refused, to be annotated), with A recommended | A | **Ruled 2026-11-26: A.** IT+ iterates the selection as named and offers the closure. R3's "refuse" stands for ERA, where the named selection is not a legal move |
| R13 | A deiteration whose candidate shares a line with its original: the candidate's edge hooks a vertex outside the candidate, and the original hooks that same vertex. The kernel accepts it as one IT− step. For IT+ the matching form was conformed (R11) and became a derived rule. Measured after item 7 (§3.3i): of the default run's 76 applied IT− moves, 20 share a line whose vertex stands in the original's own context; of the corpus's eight recorded IT− steps, four do, and one more shares only an enclosing line. Two things ride with it. (a) How an edge named alone is read: as the edge (the kernel, and since item 7 the protocol) or as the subgraph the edge generates (how IT+ reads its source). (b) The kernel matches a candidate to its source hook by hook, and so finds legal 42 tier-A moves at the exhaustive bounds that no single iteration inserts (ledger entry `it-minus-source-vertex-is-the-line-the-candidate-shares`, provisional). Conform — the shared-line form a derived rule, the kernel judging IT− with the Θ clause — or annotate | — | **Ruled 2026-11-28: "R13 -- conform."** Built the same day, §3.3m. *As read by the implementing session:* the candidate of a deiteration is what one iteration inserts; the shared-line form is the derived rule DEITERATE_JOINED with recorded steps; the kernel judges the Θ clause. Rider (a) stands as item 7 left it — an edge named alone is the edge (R3). Rider (b) is the retired ledger entry. A line standing in a context *enclosing* the original's is still shared, as under R11 (5) |
| R14 | Regenerate the corpus: a tool written test-first, a dry run shown per file before anything is rewritten, `same_graph` asserted, after R13's work | Yes | **Ruled 2026-11-28: yes;** and, the dry run shown, **"1. yes"** the same day — it may be written as the dry run describes. Written 2026-11-28, §5b |
| R15 | A step the kernel cannot judge: does it raise, and may a certified history carry one | Does not raise; stored as unjudged; the history reported as certified except those named steps; never counted as certified | **Ruled 2026-11-28: yes** |
| R16 | Def 16.6's split (p.175) inserts "a new vertex v′". May v′ carry the split vertex's own constant — a named vertex split into two carrying its name, the inverse of R2's same-name merge? `deiterate_joined` needs it on a named line | Yes | **Ruled 2026-11-28: "2. yes"** (§3.3m) |
| R17 | The `runs/` archive: 7,176 of the 67,980 states its chains name do not load (§5a, item 7). Change the core so they do, or not | — | **Ruled 2026-11-28: "The archive -- no change to the core."** Whether to docket the naming a live Wikidata run would meet was not said, and it is not docketed |
| R18 | Which version of the book the calculus is held to: the copy in `docs/references/`, dated 13 September 2006, or Dau's version of 23 January 2008 (§3.3o) | — | **Ruled 2026-11-29: 2008** — "Let's transition to referencing the 2008 version as that comes from Dr. Dau's own website … so, presumably, provides his best and latest judgment." |
| R19 | Def 12.4 (2006 p.125, 2008 p.123) calls each oddly enclosed cut a positive context; the kernel reads the area of an outermost cut as negative | Keep the kernel's reading | **Ruled 2026-11-29:** "he clearly made a mistake in 12.4 which does not conform to his definition or use of 'oddly enclosed' or 'evenly enclosed' anywhere else in his treatise." |
| R20 | The identity edge iteration adds: ν = ((w,1),(v,2)) in 2006, ((v,2),(w,1)) in 2008. A: conform to 2008, implement the rule that turns an identity edge round (Def 12.14), regenerate the certificates that hold such a link. B: license both orientations | A | **Ruled 2026-11-29: "A"**; built the same day (§3.3o) |
| R21 | R11's clause 5 — an iterated or deiterated edge left hooked to a vertex standing in a context that encloses the subgraph's — is Arisbe's reading. Since §3.3o found that Def 12.14's "adding a vertex to a ligature" is the split with one hook, Dau's own road is open: add a vertex, iterate, remove the added vertices | Conform by expansion, as R13 | **Ruled 2026-11-29:** "Let's expand 'adding a vertex to a ligature' to conform to Def. 12.14 and Dau's claim as recorded steps along R13 lines." Built on `r21-outer-line` (§3.3q): kernel, engine, protocol, records at `rule_version` 3, one corpus step recorded again. The exhaustive pass on that tree is pinned (2026-11-30: two passes agree, none rejected). One question waits — whether the workshop and the game offer the derived rules |
| R22 | The kernel's comparison by names before it searches, made without an order (§3.3p) | Keep | **The author, 2026-11-29, asking for a recommendation:** "I'm inclined to keep it as an improvement." Recommended: keep. **Ruled 2026-11-30:** "Then we can keep and push." Kept |
| R23 | In the workshop, what "Iterate" means: Dau's one iteration, which copies every vertex and leaves the copy on a line of its own, or Peirce's, in which the copy stays on the line (4.506; Dau §14.2) and which is several of Dau's steps (ITERATE_AND_JOIN) | Peirce's form by default, Dau's separate copy as the named alternative | **Ruled 2026-11-30.** Asked "Should 'Iterate' in the workshop mean Peirce's form by default, with Dau's separate copy as the named alternative?" and, of IT−, "act directly with its label rather than refuse and then offer?", the author: "Yes to both." Read for building as: a line the selection names is copied, a line it does not name stays shared — the reading that keeps R12. **Confirmed by the author 2026-11-30**, asked whether that reading stands: "confirm" |
| R24 | In the workshop, the deiteration of ink hooked onto a line it does not hold: refused with the derived rule named, or performed by the derived rule (DEITERATE_JOINED) under the same button, its label saying what will be recorded | Performed, labelled | **Ruled 2026-11-30:** "Yes to both." Whether the game counts the derived deiteration as a move, which widens its stated rules, was not among the two questions; it was put again and ruled as R25 |
| R25 | In the Endoporeutic Game, a piece hooked onto the model's own line of identity — `(Human "socrates")` under a cut, against its twin in the model: refused, as one deiteration of Dau's is, or taken as one IT− of the game, performed by the derived rule (DEITERATE_JOINED) | Taken as one move | **Ruled 2026-11-30.** Asked whether the hot-seat game should take a deiteration along a line as one move, the author: "take a deiteration along a line as one move." Built the same day: one move at the level IT− is allowed, logged as DEITERATE_JOINED with its steps, every step certified |
| R26 | The five readings taken in building the six Chapter 16 results (§3.3n): a split's link runs ν′(e′) = (v, v′); a ligature's F is every identity edge of its context on W, loops included; a rearrangement keeps each constant as often as it stood; a retraction keeps the named vertex; one application of Lemma 16.1 moves one hook | Confirm all five | **Ruled 2026-11-30: "Confirm all five."** The first was read against the page that day (p.174: "ν′(e′) = (v, v′)"), and the fifth (p.167: "replacing v_a by v_b on the hook (e, i)"). The third is stricter than Dau's "set of its labels" (§24.4, p.273): it refuses some moves he allows and admits none he forbids |
| R27 | The three places that take an identity edge either way round (§3.3o): the merge's edge, the second iteration clause's, and the constant identity rule's. With a rule that turns an edge, each is "turn, then the rule" accepted as one step, the pattern R20 ruled against for iteration's link | Conform the merge; keep the other two | **Ruled 2026-11-30: "conform the merge and keep the other two."** Dau's merge names its edge ν(e) = (v₁, v₂) and erases v₂ (Def 16.6, p.174). The second iteration clause says "an identity-edge between v and w" (p.162) and the constant identity rule's hypothesis is symmetric in v and w, so both orientations are within his letter there |
| R28 | Stored certificates recorded under an older `rule_version` that today's kernel still accepts: remade under the present version, or left | Left | **Ruled 2026-11-30: "leave them."** A version records the reading a certificate was issued under. A stored certificate today's kernel rejects is made again, as at R20 and R21 |
| R29 | Whether the kernel (`dau_kernel.py`) joins the calculus map, so that the pause — confirm with the author before changing the calculus — covers the judge as it covers the judged | Yes | **Ruled 2026-11-30: "Yes."** |

### 7a. R2 — what the printed text says (the reading aid the ruling was made on)

Read on 2026-11-25 from `pdftotext` of `docs/references/mathematical_logic_with_diagrams.pdf`,
pp.164–167 and p.134. The extraction garbles some symbols, so each point wants the page itself.

- **Edge erasure keeps the vertex** (entry 14). The formal definition of G^(e) reads
  "V^(e) := V; E^(e) := E\{e}" (p.165). As the ledger reads it.
- **Erasure takes an edge or a closed subgraph** (entries 2, 11, 13). "Let k be an edge or a closed
  subgraph of G" (p.165); the vertex rule wants "a vertex with E_v = ∅" (p.166), and the closing
  remark says "the erasure/insertion-rule may only be applied to closed subgraphs" (p.166). As the
  ledger reads it. Dau adds that a non-closed subgraph can "informally" be erased, and shows how
  (p.167): split the line, erase the identity edge, erase the now-closed part — which leaves the
  rest of the line standing. The engine's auto-closure does the opposite: it erases *more* than was
  named, the other edges on the vertex included. The two are not the same convenience.
- **Iteration takes any subgraph** (entry 15). "a (not necessarily closed) subgraph" (p.164), and
  Def 12.10 (p.134) asks of a subgraph only that each edge's vertices be in it, not each vertex's
  edges. A vertex named alone is a subgraph. As the ledger reads it.
- **The double cut has no spot** (entry 0). It is defined by its erasure: cuts c1, c2 with
  area(c1) = {c2}, c0 := ctx(c1), and area′(c0) := area(c0) ∪ area(c2) (p.164). Insertion is the
  inverse, in c0. A spot other than the enclosed contents' own context names no move.
- **Iteration copies every vertex** (entry 16). "V′ := V×{1} ∪ V0×{2}" (p.166). As the ledger
  reads it. What is not settled by a plain reading is the expansion of the engine's reuse, and the
  text gives three things to look at on the page:
  1. the formal definition links a copied top-level vertex only to vertices w with "wΘv and
     w ∈ area(c)" — vertices already *in the target context* — by fresh identity edges F placed in c;
  2. the informal list's second iteration clause (p.164) — "If v ∈ V is a vertex, and if c ≤ ctx(v)
     is a cut, then a new vertex w and an identity edge between v and w may be inserted into c" —
     has no case of its own in the formal definition that follows, and is the only place the text
     links a vertex *above* c to one in c;
  3. the informal first clause prints "w ∈ V0 with ctx(w) = c" where the formal definition has
     W_v ⊆ V.
  If (2) stands as a rule, the engine's reuse expands to: extend the line into c (2), iterate with
  the copy linked to the new vertex (1), merge twice (Def 16.6) — four steps where §4.1 counts
  three. If (2) is only the degenerate case of (1), the first step is not available and the join
  to a line above c has to come some other way. This is the question R2's row calls "above all".
  One piece of evidence from the book itself: the soundness proof for the Chapter 24 calculus
  treats it as a case of its own — "if G2 is obtained from G1 by inserting a new vertex w and an
  identity edge between v and w into c with the second clause of the iteration-rule" (p.273) —
  which is how one writes of a rule, not of a gloss.
  **Ruled 2026-11-25: option A — the second clause is a rule in its own right.**
- Where to find the oddities, by printed page: "w ∈ V0 with ctx(w) = c" is in the informal list
  on **p.164** (the formal W_v ⊆ V it should match is on p.166), and is printed again in the
  Chapter 24 restatement on **p.270**, which also has "ctx(U)" where ctx(G0) is meant;
  "κ(v) = ⊤" is at the top of **p.166**; the corrupt Constant Identity Rule is on **p.271**.
- One more oddity for the page: the vertex rule prints "E_v = ∅ and κ(v) = ⊤" (p.166), though κ
  labels edges in this chapter.

### 7b. Closing the arc (2026-11-30)

The author, 2026-11-30, after a summary of where the project stood: "Let's close the arc." Six
things were put, and answered by number: "1. Confirm all five. 2. conform the merge and keep
the other two. 3. leave them. 4. Yes. 5. I will ask you some questions and make some edits
before sending. 6. I'm fine with carrying these rather than ruling now." The first four are
R26–R29 above.

*R27 built 2026-11-30 on branch `merge-orientation`, merged into `main` 2026-12-01.*
- The kernel's `_merge_vertices` reads ν(e) = (v₁, v₂): a merge that would erase the vertex at
  the edge's first end is illegal, and the reason names the turn (ORIENT_IDENTITY, Def 12.14,
  p.137). `merge_into` is as it was.
- The engine's merge refuses the same move by the same reading, on both its ways in. Named
  without an order, two vertices merge as their edge runs
  (`VertexMergingRule._oriented_merge`); where the edge ends on a vertex that may not go, the
  refusal says to turn it.
- Of the derived rules one merged against its edge: `iterate_and_join` with the copy beside
  its original, whose link runs from the copy (p.164). It is IT+ · ORIENT_IDENTITY ·
  MERGE_VERTICES now. Into a deeper context, over an outer line, and in `deiterate_joined`
  every merge already ran with its edge.
- *One change the ruling did not name, in a calculus-map module, made under the pause.*
  `join_constant_lines` links two vertices of one name and merges one into the other. The
  engine's constant identity rule scribed that link by the order of the two ids, so the merge
  ran against it for about half of all minted ids. The rule now scribes ν(id) = (v, w) in the
  order its vertices are named, where they are named in order (`edge_vertices`); the kernel
  still licenses the link both ways, as ruled. The join's steps are CONSTANT_IDENTITY ·
  MERGE_VERTICES whatever the ids.
- `RULE_VERSION` is 4. No stored certificate held a merge against its edge: the corpus
  re-checks as it stood and the regeneration tool finds nothing to do (R28).
- The default run, read from the pinned diff: only MERGE_VERTICES keys moved, in every layer.
  41 merges were applied and legal; 25 are, and the other 16 — the enumerator offers each
  identity edge both ways — are refused and illegal. No `applied/illegal` and no
  `refused/legal` cell appeared. `CERTIFIED_DEFAULT` reads 19,659 applied moves, 19,585
  accepted, none rejected, 74 unjudged.
- Held by `tests/test_merge_follows_its_edge.py`, written first.
- *Measured on `d0ce577`, each on a copy whose hash was the same before and after.* The full
  suite: 6,190 outcomes = 6,177 selected + 13 module skips, reconciled by `suite_census.py
  --against`; 5,842 passed, 347 skipped, 1 xfailed, none failed; 60 min. Of its 76,936
  certificates nine are rejected, each a stand-in or one a named test plants; the 18,433
  merges the suite performs outside the enumeration are all accepted. The exhaustive mode,
  as its two halves side by side, re-pinning: 10 passed in 3 h 41 min and 2 passed in
  4 h 45 min. Read from the pinned diff, 29 keys moved and every one is a MERGE_VERTICES
  key or the total that sums one: 303 merges were applied and legal, 156 are, and the other
  147 are refused and illegal. 952,827 candidate moves, 220,718 applied and lawful, 715,397
  refused and unlawful, none applied and unlawful, none refused and lawful. 221,082
  certificates, 220,718 accepted, 364 unjudged, none rejected. The kernel-only walk:
  302,868 licensed results, none fails.

*R29 built the same day.* `dau_kernel.py` is the fifteenth module of
`tools/core_protection_system.py`'s map, and `tests/test_calculus_map.py` attests it by
`test_calculus_legal.py`, `test_kernel_builds_ligature_results.py` and `test_dau_kernel.py`.

*What the arc leaves standing.* Every inferential move is one of Dau's rules or a recorded
sequence of them, and a kernel that imports no engine code checks each at runtime and again
whenever a stored history loads (§8, criteria 1–4, each reported met). The ledger of
departures is empty. Twenty-nine rulings (R1–R29) record each place where Dau's text admitted
two readings or the engine had departed from it. The soundness claim rests on one condition
— the kernel reads Dau's rules as he wrote them — which tests examine and nothing proves
(§9). What is still incomplete is listed in `docs/SOUNDNESS_BOUNDARY.md`.

*The letter (5).* `docs/share/LETTER_DAU_DRAFT.md` stays held. Its two quotations were read
against the printed page that day and stand; readings 2 and 3 were rewritten to say what the
system does since R21 and R20. The author will question and edit it before it goes; lifting
the hold and sending are the author's.

*Carried out of the arc (6), to `tasks/todo.md` item 14, none ruled:*
- `POST /api/transform/apply` performs no derived rule and offers no structured proposal with
  a refusal; it certifies and enforces and stores no certificate.
- The workshop page's scripts carry no version in their address, so a browser can hold an
  older copy.
- Two of Dau's rules are unjudged under their own names: LIGATURE_VERTEX, which a split
  moving one hook performs, and SEPARATE_CONSTANT, which nothing performs.
- `ENGINE_PATTERN_CEILING` keeps out of the run every IT− whose selection expands past 64
  elements, though the repaired search finishes on all of them (§3.3i).
- A proposition-sorted name with no oval (`peirce_law_commentary`'s mention) is copied by IT+
  with its sort (§3.3f).
- `episode_discharge`'s two steps list in `parameters.derivation` the rule names of the day
  they were recorded, beside certificates that hold today's moves (§5b).
- `proof_character` reads ITERATE_AND_JOIN as opaque (it rides with the depth measure,
  `tasks/todo.md` item 11).
- Where the time goes inside each exhaustive half is not measured.

## 8. Done — the criterion for outreach

The calculus is ready to show when all of these hold:

1. Every ledger entry is resolved as conformed, split, or refused-and-annotated, with the author's
   rulings recorded in the entry; no SEVERE, DIFFERS or NOT-AN-EQUIVALENCE entry remains.
2. Every inferential act carries a kernel-checked certificate; `certify` is the only route to the
   engine, enforced by a test; certificates are re-checked on load.
3. The kernel imports no engine module, enforced by a test; the trusted base is listed in one
   document with its line count.
4. The default and exhaustive calculus suites are green against the kernel; the Tarski differential
   tests run against the kernel itself.
5. README, VISION_AND_SCOPE, SOUNDNESS_BOUNDARY, CAPABILITY_MAP, CONTRIBUTION_AND_PRIOR_ART and the
   Dau letter say only what (1)–(4) support, and state what remains incomplete.

### 8a. The criteria, checked (Phase 5, 2026-11-29)

Each as met or not, on the tree of `ebbcd9c` with Phase 5's own additions (the trusted-base
document, its generator and its test). "Met" below means the named test or file supports it
today. Where a criterion is met in one sense and not in another, both are said.

**1. Every ledger entry resolved; no SEVERE, DIFFERS or NOT-AN-EQUIVALENCE entry remains — MET,
and not in the form the sentence expects.**
- `tests/calculus_ledger.json` holds no entry, and the register of production departures
  (`KNOWN_DEPARTURES`, `tests/test_certify_departures.py`) is empty. Neither mode's extent has an
  `applied/illegal` or a `refused/legal` cell (`tests/calculus_extent.json`).
- No entry was kept and annotated. Each of the seventeen, and the one added in Phase 3, was
  retired by its fix — conformed, split into recorded steps, or turned into a refusal — so there
  is no entry left to record a ruling *in*. The rulings stand in §7 (R1–R17) and each
  retirement's note in `tests/calculus_classifiers.py` and `tests/calculus_adjudication.py`.
- What is annotated lives outside the ledger and is listed in SOUNDNESS_BOUNDARY: one reading
  that is Arisbe's and not Dau's letter (an iterated edge on a line from an enclosing context,
  R11 clause 5), and the 239 deiteration candidates on graphs above 64 elements that the suite
  counts and does not attempt.

**2. Every inferential act carries a kernel-checked certificate; `certify` is the only route to
the engine, enforced by a test; certificates are re-checked on load — MET, with four limits.**
- The route: `tests/test_certify_paths.py`. Three files reach the engine outside the door and
  are named there with reasons — two evaluators no production module imports, and a
  demonstration script.
- Enforcement: the door raises on a rejected step (`tests/test_calculus_certify.py`). Storage and
  re-check: `tests/test_certificate_record.py`, `tests/test_chain_certificates.py`. In the corpus
  every inference and neutral act is certified by a stored certificate — 62 primitive, 10 derived,
  34 neutral (§5b).
- *Limit: six rules are checked by postcondition.* For the four ligature rules, the split and
  the merge, the kernel builds no licensed result; it checks the precondition, EGI-hood, that no
  relation but identity changed, and the counts (`dau_kernel.postconditions`). "Kernel-checked"
  says less for these, and every one of the corpus's ten derived certificates holds such a step.
  **This is the limit most worth the author's attention**: where the kernel checks less, the
  claim that a certified step is Dau's leans on the engine.
  *Closed 2026-11-29 (§3.3n, §8b): the kernel builds all six results. An unsound rearrangement
  the old check certified was found on the way.*
- *Limit: one route stores nothing.* `POST /api/transform/apply` keeps an undo stack; its steps
  are certified and enforced and the certificates are not kept (§5a, item 5).
- *Limit: unjudged steps.* A step on the quotation apparatus is stored as unjudged and never
  counted as certified (R15). The corpus's stored certificates hold none.
- *Limit: the archive.* `runs/` holds 65,677 steps with no certificate, 65,669 of them
  ampliative (§5a).

**3. The kernel imports no engine module, enforced by a test; the trusted base is listed in one
document with its line count — MET.**
- `tests/test_dau_kernel.py`.
- `docs/TRUSTED_BASE.md`, whose tables `tools/trusted_base.py` generates and
  `tests/test_trusted_base.py` holds to the tool: six modules, 5,012 lines, 2,941 of code; three
  more for the re-check of a stored certificate, 447 lines, 257 of code.
- For the six rules of criterion 2's first limit, two engine modules stand in effect inside the
  base. The document says so.
  *No longer, since 2026-11-29 (§8b).*

**4. The default and exhaustive calculus suites are green against the kernel; the Tarski
differential tests run against the kernel itself — the first half MET; the second half MET
IN PART.**
- Default: green in the full suite, below. Exhaustive: 10 passed in 3 h 34 min on R13's tree (§3.3m), every layer's extent
  equal to its pin in `tests/calculus_extent.json`, with an empty ledger: no applied move the
  kernel calls illegal, no lawful move refused, no result that differs from the licensed one,
  no soundness failure. 218,805 certificates, none rejected.
- *What runs against the kernel.* The soundness layer evaluates every applied move by the
  independent evaluator (`tests/tarski.py`), and the structure layer holds every applied move
  of a judged rule to the kernel's licensed result. No lawful move is refused. So every form the
  kernel accepts *and the engine produces* is evaluated: 110,985 moves on every structure of one
  to three elements, 105,313 by sample, 2,507 not at all (the graph is too large).
- *What does not.* No test evaluates the kernel's own licensed results taken from the kernel
  alone — its reference constructors — apart from the engine. Where the kernel licenses a form
  the engine never produces, or accepts by postcondition, nothing semantic examines the
  kernel's side of it. And `tests/test_calculus_differential.py`, the one file with
  "differential" in its name, compares `semantic_game` with the evaluator, not the kernel.
- Closing the gap is a test, not a change to the calculus: enumerate the moves the kernel calls
  legal, build each licensed result with the kernel's constructors, evaluate. Not built — Phase 5
  measures.
  *Built 2026-11-29: `tests/test_kernel_semantics.py` (§3.3n, §8b).*

**5. README, VISION_AND_SCOPE, SOUNDNESS_BOUNDARY, CAPABILITY_MAP, CONTRIBUTION_AND_PRIOR_ART and
the Dau letter say only what (1)–(4) support, and state what remains incomplete — MET for the
five documents; NOT MET for the letter, which the directive forbids touching.**
- SOUNDNESS_BOUNDARY is rewritten: a *certified* tier, each calculus row naming its test, the
  soundness claim stated once with its one condition, and a list of what is incomplete.
- Three claims were withdrawn there and downgraded in CAPABILITY_MAP, each for want of a test
  that can fail: the Chapter 20 equivalence checker (all nine of its tests are ledgered as
  unable to fail), Z3 semantic validation (no test, no production caller), and the two-way Φ/Ψ
  translation (no test reaches `chapter18_fopl_translation.py`).
- README: the certified calculus stated with its tests; the claims of Z3-verified soundness and
  guaranteed round trips replaced by what is measured; an IT+ example that printed a result the
  engine has not produced since R11, corrected; counts regenerated.
- VISION_AND_SCOPE: bedrock 1 and 3 restated on the kernel and the door; "inerrant" withdrawn as
  a description of what is delivered and kept as the name of the problem; the protected-core
  section marked retired as a guarantee.
- CONTRIBUTION_AND_PRIOR_ART: "Beta-complete … enforced by construction" replaced; an entry
  added to its over-claim ledger for the word *sound*.
- The sweep held to the directive's two tests: each sentence touched names its test or was
  withdrawn, and none attributes a choice to a whole. Sentences the sweep did not touch were not
  examined, and ROADMAP was not edited.
- *The Dau letter* is not edited: "No outreach. Do not edit or send any letter." It is the
  author's, and whatever it says of the calculus should be read against SOUNDNESS_BOUNDARY
  before it is sent.

**Measured on the final tree.** The full suite, run 2026-11-29 on `ebbcd9c` with the
trusted-base tool, test and page in place and no other change under `src/`, `tests/`, `tools/` or
`tomos/` (the tracked diff over those four is empty before the run and after it): 6,018 outcomes
— 5,671 passed, 345 skipped, 1 xfailed, 1 failed, beside 10 deselected — in 64 min 48 s. The
census predicted 6,018 = 6,005 selected + 13 module skips before the run, and
`tools/suite_census.py --against` reconciles it. The failure is `test_memory_stability`, the
documented warm-process flake; it passed alone after the run. Against the R13 tree's run
(§3.3m): 7 more outcomes, all passed, which are `tests/test_trusted_base.py`'s seven, and one
failure fewer, `test_peirce_latex.py::test_chain_document_assembles`, fixed in `c0767d2`.
Certificates: 72,887 issued in the suite's process and its subprocesses together — 72,789
accepted, 88 unjudged, 8 rejected, 2 crashed in the kernel — the same figures as the R13
tree's (63,245 + 9,642), reason for reason.

**What is still incomplete,** gathered: SOUNDNESS_BOUNDARY's section of that name is the list.
Its first four items are the ones that bear on the soundness claim itself — the kernel's reading
is examined and not proved; six rules are checked by postcondition; one reading is Arisbe's;
three of Dau's rules have no implementation.

### 8b. The first limit closed; criterion 4's second half met (2026-11-29)

§8a is Phase 5's check and is left as it was written. Two of its verdicts have changed since, on
the author's instruction of 2026-11-29 (§3.3n).

**Criterion 2 — MET, with three limits.** The first of §8a's four is closed: every rule the
kernel judges is held to a result the kernel builds
(`tests/test_kernel_builds_ligature_results.py::test_no_rule_is_accepted_on_counts`). The corpus's
ten derived certificates, which all hold a split or a merge, re-check under the built results
(`tests/test_chain_certificates.py`); no stored certificate names a rearrangement, an
extension, a retraction or a branch move. The other three limits stand: one route stores no
certificate, an unjudged step is stored and named, the archive is not certified.

What closing it found is part of the verdict. A certified step was unsound: the engine's
rearrangement on a graph no tier held (§3.3n). A lawful move was refused, on another. So "every inferential act carries a
kernel-checked certificate" was true on 2026-11-28 and "kernel-checked" did not yet mean
"Dau's" for six rules — which is what §8a said, without the instance.

**Criterion 3 — MET.** Six modules, 5,144 lines, 3,025 of code. No engine module stands
inside the base in effect.

**Criterion 4 — the default suite green; the exhaustive pass over the present extent running
(§3.3n, *Measured*); the second half MET in the default run.** The second half:
`tests/test_kernel_semantics.py` evaluates what the kernel licenses, built by the kernel, with
the engine left out — in the default run 25,537 licensed results, none failing, with every
judged rule reached. The exhaustive walk's figures come with the exhaustive pass.

*Since 2026-11-30:* **criterion 4 MET at the present extent.** The exhaustive pass is
measured three times and pinned (§3.3p, *Pinned*): 12 passed, 222,578 certificates with none
rejected, and the kernel-only walk's 304,364 licensed results with none failing.

*With R21 (the same day):* the present extent is R21's tree, measured twice and pinned
(§3.3q, item 8): 12 passed, 221,229 certificates with none rejected, and the kernel-only
walk's 303,015 licensed results with none failing.

**What this does not change.** The kernel's reading of Dau is examined and not proved; five
readings were taken in building the six results (§3.3n) and are the author's to overrule; the
families of extension and rearrangement are walked by catalogue, not exhausted; meaning is
checked on finite structures. Criterion 5's verdict on the Dau letter is §8c's.

### 8c. Criterion 5 and the Dau letter (2026-11-29)

§8a reported criterion 5 as not met for the Dau letter, "which the directive forbids touching".
On 2026-11-29 the author asked for "review and revision of the Dau letter". The hold on
*sending* it (the ruling of 2026-11-25) stands; the text is revised.

- `docs/share/LETTER_DAU_DRAFT.md` is rewritten against SOUNDNESS_BOUNDARY as it stood after
  §8b. Under the letter, and not part of it, a table gives the test, pinned file or page each
  sentence about the calculus rests on.
- Four claims of the July draft are withdrawn there, each named: that Dau's formalization makes
  "the picture never lies" a theorem; that a protected core of tests guards the calculus; that
  his Chapter 18 translations anchor the linear side; and "all six rules".
- Added: what the kernel does and how small it is; that the engine departed from his rules and
  was conformed, with the unsound rearrangement of §3.3n told plainly; the claim's one
  condition; and five places where his text admitted two readings, put to him as questions.
- The paragraph on the departures from Peirce and the two questions on the second-order
  opening and on identity stand as they were. This arc examined neither.

**Verdict: MET for the text as revised, and the letter is the author's.** He has not yet read
the revision. Two of its questions quote what look like slips in the book (Def 12.4, p.125;
Def 16.6, p.175–176); both were read from text extracted from the PDF and want checking against
the printed page. The page of commands the letter promises is GETTING_STARTED's "How to try to
break it", brought up to date the same day.

## 9. Relation to a mechanization

The certificate is the interface to a proof assistant. A Lean or Coq formalization of Dau's EGIs,
his semantics and his rules, with a soundness theorem, plus a checker proved correct against that
formalization, would replace "the kernel implements Dau correctly" with a theorem. Certificates
produced by Arisbe would then be checked by the verified checker unchanged. Nothing in this arc has
to be undone to get there.
