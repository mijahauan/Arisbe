# The trusted base

A step in a recorded history carries a certificate: the kernel was asked whether the step is one
of Dau's rules, applied where Dau allows it, with a result that rule licenses, and the kernel said
yes. This page lists what a reader has to trust in order to believe that certificate, and what
they do not.

It answers the third criterion of the calculus-conformance specification
([§8](superpowers/specs/2026-11-25-calculus-conformance.md)): *the kernel imports no engine
module, enforced by a test; the trusted base is listed in one document with its line count.*

## What is trusted

The tables below are generated. `tools/trusted_base.py` reads the imports of the kernel, follows
them through this repository, counts the lines, and prints what stands between the two markers;
`tests/test_trusted_base.py` fails when this page and the tool disagree. "Lines of code" leaves
out blank lines, comments and docstrings.

<!-- trusted-base:generated:begin -->
**The kernel and what it loads**

| Module | Lines | Lines of code | Trusted for |
|---|---:|---:|---|
| `dau_kernel.py` | 1,602 | 878 | Dau's rules as a judge of one step: may this rule be applied here, and is this graph a result it licenses |
| `canonical_signature.py` | 279 | 154 | the colours the isomorphism search starts from |
| `egi_core_dau.py` | 1,613 | 1,066 | the graph itself: what an EGI is (Def 12.1–12.7), refused at construction when it is not one; the context order and polarity |
| `egif_parser_dau.py` | 1,101 | 613 | reading the EGIF an insertion names as its content (INS only) |
| `graph_isomorphism_engine.py` | 521 | 287 | `same_graph`, by which a result is held to a licensed one, and the search for the original of a deiteration |
| `hierarchical_index.py` | 214 | 127 | the nesting levels every graph builds, which polarity is read from |
| **6 modules** | **5,330** | **3,125** | |

**What re-checking a stored certificate adds**

| Module | Lines | Lines of code | Trusted for |
|---|---:|---:|---|
| `act_classes.py` | 69 | 32 | which recorded acts are inferences, and so which are asked |
| `certificate_record.py` | 302 | 176 | `recheck`: asking the kernel about each stored move on the stored graphs, and that the moves join up (chain of custody) |
| `egi_io.py` | 96 | 50 | reading a stored graph back from JSON |
| **3 modules** | **467** | **258** | |

**From outside the repository**

| Package | Version measured | Imported by |
|---|---|---|
| `frozendict` | 2.4.7 | `dau_kernel`, `egi_core_dau`, `egif_parser_dau`, `egi_io` |
| `networkx` | 3.6.1 | `graph_isomorphism_engine` |

Python's standard library, by module: `abc`, `dataclasses`, `enum`, `itertools`, `json`, `math`, `pathlib`, `re`, `typing`, `uuid`.
<!-- trusted-base:generated:end -->

Three things about these tables.

**The kernel's ring is closed, and a test holds it closed.** `tests/test_dau_kernel.py` reads the
kernel's imports at every depth and fails on any module outside the three it names
(`egi_core_dau`, `graph_isomorphism_engine` — its engine class only — and `egif_parser_dau`); it
pins the two further modules those three load inside functions (`hierarchical_index`,
`canonical_signature`); and it fails if anything in that closure is a module of the rule engine.
The check is shown to bite on nine planted imports.

**The second ring is what a stored history adds.** When a chain is read back,
`tomos_service.recheck_chain` hands each stored certificate to `certificate_record.recheck`, which
asks the kernel about each stored move on the stored graphs. `tests/test_certificate_record.py`
holds that module's imports to the kernel, `egi_io` and `act_classes`, and runs a re-check with
the engine's entry points replaced by functions that raise. One function of
`certificate_record` does reach the engine — `legacy_record`, which replays a step recorded before
certificates existed — and a re-check does not call it. The table counts the whole module.

**The judge and the judged share one module.** `formal_transformation_rules` and
`rule_interaction` import the same `graph_isomorphism_engine` the kernel does. An error in that
module's matching could mislead both in the same direction. It is disclosed here and not removed.

**Most accepted steps no longer rest on that module's search (2026-11-29).** The kernel first
reads the names the engine's graph and its own licensed result share, and checks the one map
that keeps them against the definition of an isomorphism (`dau_kernel._carried_onto`, about
twenty-five lines); the search is asked only when that map does not settle it. A verdict reached
that way trusts neither `networkx` nor the colouring. The code that pairs off freshly named
elements (`_fresh_classes`) is counted in the kernel's lines above and need not be trusted: it
proposes maps and proves nothing. The search remains what answers for two graphs built apart
and for every step the kernel rejects, and there it can fail to finish
([SOUNDNESS_BOUNDARY](SOUNDNESS_BOUNDARY.md), "Corrected 2026-11-29";
`tests/test_kernel_same_graph_by_names.py`).

## What each is trusted for, and what checks it

| Trusted | That it… | What examines it |
|---|---|---|
| `dau_kernel` | reads Dau's rules as Dau wrote them | Hand-built legal and illegal cases for each rule, each cited to its page (`tests/test_calculus_legal.py`), and each rule's licensed result held to a graph built by hand (`tests/test_kernel_builds_ligature_results.py` for Chapter 16's six). Every result the kernel licenses for a move it calls legal is built by the kernel and evaluated over small finite structures — one and two elements, three under `-m exhaustive`, by sample where the full set is too large — by an evaluator written from Dau's semantics, with the engine left out (`tests/tarski.py`, `tests/test_kernel_semantics.py`). The engine's result for each such move is held to the kernel's and evaluated the same way (`tests/test_calculus_structure.py`, `tests/test_calculus_soundness.py`). Where Dau's text admits two readings the author ruled, and each ruling is recorded in the specification's §7, the five readings taken on 2026-11-29 among them (R26, confirmed 2026-11-30; §3.3n) |
| `egi_core_dau` | builds only EGIs | `tests/test_second_order_core.py`, `tests/test_alphabet_derivation.py`; every corpus graph is an EGI (`tests/test_calculus_enum.py`) |
| `graph_isomorphism_engine` | calls two graphs the same exactly when they are | `tests/test_graph_isomorphism_engine.py`; the enumeration keeps no two isomorphic graphs (`tests/test_calculus_enum.py`) |
| `hierarchical_index` | gives each area its true depth | `tests/test_hierarchical_index.py`, against a walk of the area map that uses no index, over 341 graphs |
| `canonical_signature` | colours two copies of one graph alike | `tests/test_canonical_signature.py` |
| `egif_parser_dau` | reads an insertion's EGIF as the graph it denotes | `tests/test_tomos_parsing.py`, `tests/test_parsers_place_vertices_before_edges.py` |

A test examines; it does not prove. The claim these support is conditional, and the condition is
the first row: *if the kernel reads Dau's rules correctly*, then between any two ampliative acts
the inferential steps of a certified history form a derivation in Dau's calculus, and by Dau's
soundness theorem the later graph follows from the earlier. A mechanization — Dau's definitions,
semantics and soundness theorem in a proof assistant, with a checker proved correct against them
— would replace that condition with a theorem (specification §9). Nothing here stands in for it.

The condition has failed once that we know of. Until 2026-11-29 the kernel accepted six rules of
Dau's Chapter 16 on counts — vertices and identity edges added or removed — and built no result
to compare. One unsound rearrangement passed that check
([SOUNDNESS_BOUNDARY](SOUNDNESS_BOUNDARY.md), "Corrected 2026-11-29"). The kernel grew by the
six constructors that closed it, and this page's line counts with it.

## What is not trusted

Everything else in the repository lies outside. In particular:

- **The rule engine** — `formal_transformation_rules`, `rule_interaction`,
  `ligature_manipulation_rules`, `vertex_splitting_merging_rules`, `derived_rules`,
  `subgraph_closure_validator`. The kernel builds the licensed result of every rule it judges
  and compares, so a defect there yields a step the kernel rejects, and the door raises
  (`calculus_certify`, `CalculusViolation`).
- **The door itself.** `calculus_certify` performs a move and asks the kernel. For a *stored*
  certificate it need not be trusted: the re-check reads the stored move and the stored graphs
  and never calls it. That no production code reaches the engine except through the door is held
  by `tests/test_certify_paths.py`.
- **The layout, the renderer, the web tier, the linear forms other than the EGIF an insertion
  names.** The correspondence between a graph and its drawing is a separate guarantee with its own
  check (the correspondence check, [LINEAR_GRAPHICAL_CORRESPONDENCE](LINEAR_GRAPHICAL_CORRESPONDENCE.md) §3.3).

## What a certificate does not cover

- **Every member of a family.** An extension may add any connected network of fresh vertices
  and identity edges (Lemma 16.2, p.170) and a rearrangement may put any connected ligature in
  place of the old (Def 16.4, p.172). A certificate for one of these covers the member that was
  made: the kernel reads it off the result, holds it to the lemma's conditions, builds it and
  compares. That every member keeps meaning is Dau's lemma; the kernel-only walk evaluates a
  catalogue of members, not all.
- **A step the kernel cannot judge.** The kernel returns *unjudged* for a move on Arisbe's
  quotation apparatus, which is not Dau's, for an iteration or deiteration on a graph that
  bears a quotation, and for a deiteration whose search for an original exceeds the kernel's
  budget (counted in `tests/calculus_extent.json` under `search-budget`; none of those moves was applied). Such a step is stored as unjudged and named; a history holding one is
  certified except for those steps, and they are never counted as certified (the author's ruling,
  2026-11-28). The corpus's stored certificates hold none
  (`tests/test_chain_certificates.py::test_what_vouches_for_each_step_the_corpus_records`).
- **Two of Dau's rules that have no entry point of their own:** adding a vertex to a ligature
  (Def 12.14, p.137) and separating a constant — an *object*, in the wording of his 2008
  version — from its vertex (Def 24.6, Def 24.10). The first is what a split that moves one hook
  performs (Dau: the split and the merge "can be understood to be a generalization" of it,
  p.175), and such a step is certified as a split. The second nothing performs, so nothing
  certifies it. The third of his rules for ligatures, turning an identity edge round, is
  performed and judged since 2026-11-29.
- **Ampliative acts.** Admitting a fact, retracting one, proposing: these are choices and not
  inferences, and carry no certificate. The claim runs between them (specification §3.4).
- **The language.** Dau's rules hold the alphabet fixed. An insertion may bring a relation name
  the graph did not have, and the kernel checks each step over the alphabet the graph's own ink
  states (specification §6).
- **Completeness.** A certificate says a step that was made is lawful. It does not say every
  lawful step can be made.
