# The corpus as it stood before iteration's link followed the 2008 text

Four chains of the tomos corpus, copied on 2026-11-29 as they stood at `7f8bf53`:
`beta_modus_ponens`, `beta_converse_mp`, `group_identity` and `episode_discharge`. Their
derived steps carry certificates (`rule_version` 1) in which the identity edge between a copy
and its original runs as Dau's version of 13 September 2006 has it — from the vertex already
there to the copy. The author ruled that day that the version of 23 January 2008 governs, where
it runs from the copy (Def 15.2, p.164), so today's kernel rejects those certificates.

`tests/test_regenerate_corpus_certificates.py` runs
`tools/regenerate_corpus_certificates.py` on a copy of this directory: a stored certificate the
kernel no longer accepts is made again from the stored states. The corpus itself has been
regenerated and can no longer show that; this can. Do not regenerate it.
