# Letter draft — Frithjof Dau

**Status: HELD — NOT TO BE SENT.** The author's ruling of 2026-11-25 held this letter "until
the calculus conforms to Dau and every move carries a kernel-checked certificate". Whether
that condition is now met is the author's to say:
[the calculus-conformance specification](../superpowers/specs/2026-11-25-calculus-conformance.md),
§8a–§8c, reports each criterion as met or not. Nothing here goes out without the author's
revision and hand.

**Revised 2026-11-29, on the author's instruction** ("review and revision of the Dau letter"),
against [SOUNDNESS_BOUNDARY](../SOUNDNESS_BOUNDARY.md) as it stood once the six Chapter 16
rules were held to built results. The draft of 2026-07-28, built from
[LETTER_DAU_SKELETON](LETTER_DAU_SKELETON.md), predated the September findings; what changed
and why is listed under the letter, with the test or page each sentence about the calculus
rests on. That list is not part of the letter.

**Brought up to date 2026-11-30**, when the author moved to close the conformance arc. Two of
the five readings described what Arisbe no longer does: reading 2 (the author's ruling R21,
2026-11-29, conformed the outer line by Dau's own road, so the "shortcut" it asked about is
gone) and reading 3 (since R20 the derived deiteration turns the split's edge, so "all three"
steps was a miscount). Both are rewritten to say what the system does now. The two quotations
the letter leans on were read against the printed pages that day and stand as quoted.

---

Dear Dr. Dau,

I have spent several years building an environment for Peirce's existential
graphs. I call it Arisbe, after his house. In it one reasons by transforming
the graphs themselves — on a screen, as drawings — rather than by writing
formulas about them, and your *Mathematical Logic with Diagrams* serves as its
bedrock: not as an influence among others, but as the mathematics the whole
system stands on. That makes you the one reader best placed to refute it, which
gives me two reasons to write: to acknowledge the debt, and to ask for the
refutation. I cite the book throughout in its version of 23 January 2008,
the "(nearly) final" one you made available online; every page number below
follows it.

The calculus remains yours, deliberately unimproved. One small program now
stands guard over it: some 880 lines of code, written from your book with
the page beside each clause, importing nothing from the engine it judges. For
every inferential step the system takes it asks your question — may this rule
apply here? — builds the graph your rule licenses, and compares that graph
with the one the engine produced. A step it rejects never reaches the user.
Every inference in the recorded proofs carries its certificate, and the
checker reads each one again whenever a proof loads.

We did not begin there. Years of passing tests had persuaded me that the
engine followed your rules. In September we began to enumerate instead —
every graph of up to four elements over a small vocabulary, every candidate
move on each — and the ledger of departures we then kept ran to twenty-nine
entries. Iteration reused a vertex where your Definition 15.2 copies it.
Deiteration erased what no single iteration could have inserted. Erasure
took a vertex along with its last edge. We conformed each to your page, or
split it into a recorded sequence of your rules, and the ledger now stands
empty: of some 950,000 candidate moves the engine applies none that your
rules forbid and refuses none that they allow. Then, this week, tightening
the check on your Chapter 16 lemmas turned up a step the checker itself had
passed and should not have — a rearrangement that joined a line to a
ligature on the sheet, where the graph had joined them only inside a cut. I
tell you this because a letter that asks for refutation while hiding its own
would deserve none.

So the claim has a definite shape. Between any two acts of choice, the
inferential steps of a certified history form a derivation in your calculus,
and your Theorem 17.4 does the rest. The claim rests on one condition: that
the checker reads your rules as you wrote them. Tests examine that
condition. Nothing proves it. As far as we could find, no machine-checked
formalization of your calculus exists in Coq, Lean, or Isabelle; a checker
proved correct against one would turn our condition into a theorem, and the
certificates already have the form such a checker would read.

Where your text admitted two readings, we chose one and wrote the choice
down. You can settle each of these in a sentence, and no one else can.

1. Definition 12.4 (p. 123) calls each oddly enclosed cut a positive
   context. We read the area of an outermost cut as negative, as
   the calculus requires. A slip in the print, or in our reading?
2. Iteration (Def. 15.2, p. 164) copies every vertex of the subgraph, and
   a subgraph holds the vertices of its edges (Def. 12.10, p. 132). So an
   edge hooked to a line from an *enclosing* context belongs to no subgraph
   of its own context, and we refuse to iterate it in one step. We take
   your road instead, the one you walk in §25.2 (p. 288): add a vertex to
   that ligature, iterate, remove the added vertices again, each step
   recorded and checked. We perform "adding a vertex to a ligature"
   (Def. 12.14, p. 137) as your split of Def. 16.6 with one hook moved, on
   the strength of your remark on p. 175. Do we read you rightly?
3. Deiteration erases what iteration could have inserted, and we take that
   strictly. A copy hooked onto the very line its original stands on does
   not go in one step: we split the vertex, turn the new identity edge so
   that it runs from the copy, as your 2008 text has iteration's link run,
   deiterate, and merge again where the copy stood deeper than its
   original. We record every step. Too strict?
4. Definition 16.6 (p. 173), read with §24.4: we let two vertices carrying
   one object name merge, and let a split give the new vertex the name of
   the old. The definition's closing sentence — "derived from G by merging
   v₁ into v₂ … by splitting v₁" — seems to run the wrong way round beside
   the rule that follows it; we read v₂ as the vertex that vanishes and v₁
   as the one that keeps its hooks, as that rule says.
5. Lemma 16.1 (p. 167) speaks of "an edge e". Your proof deiterates against
   a join v_a Θ v_b that must survive the move, so we refuse to move a hook
   that sits on the join's only identity edge. Does the lemma intend that?

Three further claims stand where your judgment would weigh.

The correspondence invariant — our term, and it needs a word of
explanation. Arisbe keeps one mathematical object for each graph: your EGI.
No user touches that object directly. They write it and read it in a linear
notation — three are supported: Sowa's EGIF, the conceptual-graph
interchange form, and Common Logic — or they see it and work on it as a
drawing, in Peirce's manner or in yours. By *correspondence* I mean that
every one of these written and drawn forms denotes that one EGI and no other:
that the picture on the screen is, in the sense of your §12.2, a diagram of
exactly the graph the calculus operates on. Layout stays free; meaning does
not. For the drawings, every picture the system serves passes a runtime
check that reads containment, incidence, and each ligature's crossings off
the drawn shape, and refuses a drawing that is not a diagram of its EGI.
Not proved once; attested at each request. (One collapsed overview attests
its collapsed form instead.) For the written forms we measure: over our
corpus, 144 of 147 trips out to a notation and back return the same graph,
and the three that do not are named and held to a weaker test. Your Φ and Ψ
we have implemented and not yet put under a test that can fail, so we claim
nothing from them; a one-way translation into first-order logic we do
check, against an SMT solver.

The examined departures. In three places we depart from Peirce as you and
the tradition read him, and each departure has survived an adversarial
examination only with amendment: the treatment of convergence and "the
real"; the rule that nothing contingent stands derived at the sheet level;
and the choice to draw no modal mark at all, letting the branching history
serve as the frame — adequacy claimed, completeness not. We also concede a
loss outright: identity as a spot where Peirce had the line. You may judge
any of these wrongly taken. The record of the examinations exists so that
you can.

The one opening of the core. In July we added a second-order device — a
sort on the incidence and a quotation area, mention never use — and made
every rule preserve it while refusing to operate inside it. The standing
invariant we claim: conservativity over your calculus. A three-tier gate
tests it — corpus-wide invisibility, an erasure projection under which a
quoted law licenses nothing, restraint of every rule at the boundary. The
checker, for its part, declines to judge any move that touches the device,
and the record says so: such a step counts as unjudged, never as certified.

So, three questions beyond the five readings:

6. Does conservativity state the right invariant for the second-order
   opening — or can you construct a leak?
7. On identity-as-spot: does our concession state the loss honestly, or did
   we miss a line-of-identity treatment we should have found?
8. Would a machine-checked mechanization of your calculus interest you, as a
   joint or supervised effort?

Behind this letter stand the pages you would need: one that says on what
each guarantee rests and what remains incomplete; one that lists exactly
what a reader must trust — six modules, the checker among them; the
correspondence contract; the fidelity examinations with the departures
argued; the conservativity briefs; and a short page of exact commands, so
that breaking it costs you an afternoon, not a month. If it breaks, we want
to know more than anyone.

With respect and gratitude,

Michael Hauan

---

## Not part of the letter — what changed, and what each sentence rests on

**Withdrawn from the July draft.**

- *"Where the system says 'the picture never lies,' it can say so only because your
  formalization makes that a theorem rather than a hope."* No theorem of Dau's states the
  correspondence between a graph and Arisbe's drawing of it. The correspondence is attested at
  runtime ([SOUNDNESS_BOUNDARY](../SOUNDNESS_BOUNDARY.md), second matrix), and the letter now
  says that and no more.
- *"A protected core of tests … must pass on every change."* The protected core was retired as
  a guarantee on 2026-09-21 (CLAUDE.md, "The Calculus Map"). What guards the calculus is the
  kernel and the door, and the letter now names those.
- *"Your Chapter 18 translations anchor the linear side."* No test reaches
  `chapter18_fopl_translation.py`; SOUNDNESS_BOUNDARY withdrew the two-way claim on 2026-11-28.
  The letter says the translations are implemented and untested.
- *"made all six rules preserve it"* reads "every rule" now: the engine has more than six entry
  points, and each refuses the quotation apparatus (`tests/test_rules_second_order.py`).

**Added, with its support.**

| Sentence | Rests on |
|---|---|
| The checker's size; that it imports nothing from the engine | `docs/TRUSTED_BASE.md` (generated; `tests/test_trusted_base.py`), `tests/test_dau_kernel.py` |
| It builds the graph the rule licenses and compares, for every rule it judges | `tests/test_kernel_builds_ligature_results.py::test_no_rule_is_accepted_on_counts` |
| A rejected step never reaches the user | `tests/test_calculus_certify.py` (the door raises) and `tests/test_certify_paths.py` (no other road to the engine). One route, `POST /api/transform/apply`, certifies and enforces but stores no certificate |
| Every inference in the recorded proofs carries its certificate, re-read on load | `tests/test_chain_certificates.py` (62 primitive and 10 derived steps of the corpus) |
| The ledger ran to twenty-nine entries and stands empty | `tests/calculus_ledger.json`; CLAUDE.md's calculus-suite paragraph gives the history |
| The three departures named | Specification §7: R11 (iteration reused a vertex), R13 (deiteration), and Phase 3 item 2 (§3.3d, erasure) |
| No move applied that the rules forbid, none refused that they allow | `tests/calculus_extent.json`, `exhaustive:refusal` → `tests/test_calculus_refusal.py -m exhaustive` |
| The step the checker had passed | Specification §3.3n; reproduced in `tests/test_kernel_builds_ligature_results.py::test_a_rearrangement_touches_only_the_ligature_named` |
| The shape of the claim; its one condition | SOUNDNESS_BOUNDARY, "The soundness claim, stated once" |
| No mechanization found | [CONTRIBUTION_AND_PRIOR_ART](../CONTRIBUTION_AND_PRIOR_ART.md), the mechanization gap. A literature search, not a proof of absence |
| Reading 1 (Def 12.4) | `dau_kernel.positive`; the sentence stands unchanged in both versions (2006 p.125, 2008 p.123) |
| Reading 2 (the enclosing line) | R21 (ruled 2026-11-29; specification §3.3q): `dau_kernel._hooks_outside` makes the one-step form illegal for IT+ and IT−; `derived_rules.iterate_and_join` and `deiterate_joined` take the road by recorded steps; `tests/test_outer_line_by_expansion.py`. Until R21 this reading was R11's clause 5, the edge left on the outer line, and the letter asked whether that shortcut stayed inside the calculus |
| Reading 3 (strict deiteration) | R13 and R20; `derived_rules.deiterate_joined` (split · turn · deiterate beside the original; split · split · turn · deiterate · merge under a cut); `tests/test_deiteration_of_a_joined_copy.py`, `tests/test_identity_edge_orientation.py` |
| Reading 4 (one name; which vertex vanishes) | R2 and R16; `dau_kernel._merge_vertices`, `split_vertex`. The closing sentence stands in both versions (2006 p.175, 2008 p.173). The informal merging rule read the wrong way round in 2006 ("e\|ᵢ = v₁ is replaced by e\|ᵢ = v₂", p.176) and is corrected in 2008 (p.174), which confirms the reading the kernel already had |
| Reading 5 (the join's only edge) | `dau_kernel._move_branches`; `tests/test_move_branches_either_way.py` |
| What "correspondence" means; the runtime check on every served drawing | [LINEAR_GRAPHICAL_CORRESPONDENCE](../LINEAR_GRAPHICAL_CORRESPONDENCE.md) §3.3; `tests/test_correspondence_attestation.py`, `tests/test_layout_service_attestation.py`; the drawing read back to its EGI in both styles, `tests/test_eg_reader.py`. Dau's own account of a diagram of an EGI is his §12.2 (2008 pp.124–131) |
| 144 of 147 round trips; three by a weaker test | `tests/test_tomos_parsing.py` (three notations × 49 graphs; nine more refused as the second-order limit, which the letter does not mention) |
| The overview's exception | SOUNDNESS_BOUNDARY, second matrix; `tests/test_overview_routes.py` |
| The one-way translation checked by an SMT solver | `tests/test_egi_to_fol.py` (skipped where Z3 is absent) |
| The checker declines to judge the device | `tests/test_calculus_certify.py` (the unjudged rows); the author's ruling of 2026-11-28 (R15) |
| "A short page of exact commands" | [GETTING_STARTED](../GETTING_STARTED.md), the logician's door, "How to try to break it" |

**Not examined in this revision.** The paragraph on the examined departures and questions 6
and 7 stand as the July draft had them: they concern Peirce and the second-order opening, and
rest on [FIDELITY_AND_DEPARTURES](../FIDELITY_AND_DEPARTURES.md) and
`tests/test_second_order_conservativity.py`, which this arc did not touch.

**The version cited, and the one the code was written to.** The author's instruction of
2026-11-29: "We need to clarify that we reference his 23 January 2008 (nearly) final version,
found online"; and, ruling the same day, "Let's transition to referencing the 2008 version as
that comes from Dr. Dau's own website." The letter cites that version and its page numbers,
and so, since 2026-11-29, do the kernel, the tests and the documents
(`docs/references/Dau_Mathematical_Logic_with_Diagrams.pdf`, 343 pages). Until then the code
was written to the version whose disclaimer is dated 13 September 2006
(`docs/references/mathematical_logic_with_diagrams-2006.pdf`, 345 pages). The 2008 version keeps
the number of every definition, lemma and theorem in Chapters 12, 15–18, 23 and 24 (Chapters 13
and 19 are renumbered in part) and runs about two pages earlier through the chapters the kernel
implements (Def 12.4: 125 → 123; Def 15.1: 163 → 161; iteration's formal clause: 166 → 164;
Lemma 16.1: 169 → 167; Def 16.6: 175 → 173; Def 24.10: 270 → 268; §24.4's "set of its labels":
275 → 273). A word-by-word comparison of the passages the kernel implements (Def 12.1–12.14,
Def 15.1–15.2, Lemma 16.1 to Def 16.6, Def 24.9–24.10) found these differences of substance:

1. **The identity edge iteration adds runs the other way.** 2006 (p.166):
   ν′(e_{v,w}) = ((w, 1), (v, 2)) — from the vertex already in the target to the copy. 2008
   (p.164): ((v, 2), (w, 1)) — from the copy to the vertex already there. **Ruled by the author
   on 2026-11-29 (R20, "A") and built the same day:** the kernel and the engine make the 2008
   edge and reject the other as one iteration; Dau's rule for turning an identity edge round
   (Def 12.14, p.137) is implemented, because a split scribes its edge the 2006 way and must be
   turned before it is read as a link; and the six stored certificates that held the old link
   were made again. So the letter's sentence that the checker "builds the graph your rule
   licenses" holds of the 2008 text.
2. The informal rule for merging is corrected in 2008 (see reading 4). It agrees with the
   kernel.
3. Iteration's informal clause: 2006 has "if w ∈ V₀ with ctx(w) = c", which cannot be meant;
   2008 has "w ∈ V". The kernel already read it so.
4. Vocabulary: "constant" becomes "object" throughout Chapter 24 ("object identity rule",
   "existence of objects rule"), "alphabet" becomes "vocabulary" in Def 12.6, and
   "syntactically equivalent" becomes "provably equivalent" in the Chapter 16 lemmas. The
   letter says "object name" in reading 4 for that reason. Arisbe's code and documents say
   "constant" and CONSTANT_IDENTITY / CONSTANT_EXISTENCE.
5. Lemma 16.2 is restated with V⁺ and E⁺ for the fresh vertices and edges, and its proof is
   repaired; the statement is the same.

Nothing else in those passages changed beyond wording. The comparison was made on text
extracted from the two PDFs.

**Explained for a reader who has not seen Arisbe** (the author, 2026-11-29: "Dau knows nothing
about Arisbe. The 'correspondence' used in the letter has a meaning in Arisbe that Dau may not
appreciate."): the opening now names Arisbe and says what one does in it, and the paragraph on
the correspondence invariant says what the word means here — one EGI, several linear forms,
any style of drawing, all denoting that EGI — before it claims anything.

**For the author.** The five readings are the ones a sentence from Dau would settle. Two of
them ask about what look like slips in the book (readings 1 and 4). Both quotations were read
against the page images of the 2008 PDF on 2026-11-30, and both stand:

- Def 12.4, p. 123: "The sheet of assertion ⊤ and each oddly enclosed cut is called a positive
  context, and each an evenly enclosed cut is called negative context." The author ruled this a
  slip on 2026-11-29 (R19); the letter still puts it to Dau as a question.
- Def 16.6 opens on p. 173, and its closing sentence stands on p. 174: "Then we say that G′ is
  derived from G by merging v₁ into v₂ and G is derived from G′ by splitting v₁." The
  definition has just built G′ from G by adding v′, and names no v₁ or v₂. The informal rule
  below it on the same page reads "v₂ may be merged into v₁, i.e. v₂ and e are erased", which
  is the reading the kernel has.

Five further readings were taken on 2026-11-29 in building the Chapter 16 results and are not
in the letter because the author has not yet ruled on them (specification §3.3n). One thing
the letter does not ask and could: the 2006 and 2008 versions differ in substance at one place
the kernel implements, the way iteration's identity edge runs (above, difference 1). Whether
Dau meant the change is a question only he can answer.
