# CONTEXT - StandardGraph

## 2026-11-30 - pSEO gate (gtm-agent `pseo`): stopped, no pages built

- **Per-standard pages fail on demand.** Autocomplete has the bare codes ("4.nf.a.1", "teks 4.3 e") but nothing for a code plus "common core"; bare-code queries are owned by the publishers and worksheet sites, and our only edge there is the crosswalk.
- **Demand is at the system-pair level, and it is small:** "teks to common core alignment", "teks vs common core", "florida best standards vs common core", "virginia sol vs common core", "common core vs singapore math". Nothing for UK, Australia, IB, Cambridge, Indiana, Oklahoma. That is about four pages, so hand-write, no generator.
- **Licence blocks the top one.** TEA requires written approval and a licence agreement for anyone outside Texas public schools to copy its materials (SBOE Proclamation 2024 publisher handbook, via search; the TEKS-as-administrative-code argument is the statute route, same counsel question as Poland). Florida, Virginia and Singapore terms not checked. The openly licensed systems (UK OGL, ACARA CC BY, Norway, Spain, France, Sweden) are the ones with no search demand.
- **Accuracy:** 0 of 173,485 crosswalk rows are human-verified; tx->ccss has 712 unflagged of 1,110. A public alignment table needs a hand check of the rows it shows.
- **Terms read the same day (primary documents):**
  - **Florida: usable.** CPALMS terms of use (our `fl` math source), fetched: "You may duplicate and reproduce the standards information and course descriptions according to Florida's state laws of public records." The stipulations that follow (credit CPALMS, charge no fee) are written for linking; keep both anyway. The B.E.S.T. ELA standards PDF from fldoe.org carries no copyright notice at all (0 hits in 60k words). CPALMS's lessons and other resources are link-only, not ours to copy.
  - **Virginia: no.** 2023 Mathematics SOL (our `va` source, read from the Wayback copy since doe.virginia.gov blocks fetches): "Copyright (c) 2023 by the Virginia Department of Education ... All rights reserved. Reproduction of these materials for instructional purposes in public school classrooms in Virginia is permitted." A public web page is outside that. Needs a permission ask, same as BC.
  - Singapore not checked.
  - So the one page that clears licence and demand is **"Florida B.E.S.T. vs Common Core math"**. fl->ccss: 613 rows, 523 unflagged, 151 at confidence >= 0.85; K-8 is 22-40 standards per grade, so a per-grade table is hand-checkable.
  - Seen in passing: some `va-sci` rows have Airtable links and a `file:///C:/Users/...` path as `source_url`, which means they came through an aggregator, not the official file.
- Data age is fine (verified 2026-05 to 2026-10). If one page gets written, it is "TEKS vs Common Core math" after a TEA permission answer, or Florida/Virginia after reading their terms.

## 2026-10-20 - world-coverage scan 3, harder countries (branch `harder-countries`, worktree ../standardgraph-harder)

**Full table, licence quotes, counsel list, emails: `docs/world-coverage-scan-3.md`. Built into the copy `~/.standardgraph/common_core_harder.db` only (live DB untouched).**
- CLEAN, ingested + embedded + crosswalked + sonnet-scored + 0.75 floor: Sweden `se-skolverket` (937, CC0 via link; confirm with Skolverket), Japan `jp-mext` science + English (263, MEXT CC BY-compatible terms, official English), Italy `it-miur` non-maths (571, CC BY 3.0). Suite 129 pass on the copy (`tests/test_scan3.py`).
- STATUTE-ROUTE, extracted + translated + JSON committed, loaders written, **NOT loaded**: China `cn-moe` (1,151, Apple Vision OCR, CER ~2.6 % on two hand-checked pages), Brazil `br-bncc` non-maths (925; gov.br stamps CC BY-ND, weakest), Russia `ru-fop` (1,489, ISMO text files). Load = one command each (`python -m ingestion.international.fetch_{china,brazil_other,russia}`). Not extracted: Vietnam (annex not on any official host), Mexico (campo-based scanned tables), Korea, Peru, NL/DK/EE.
- Poland `pl-men` is statute-route by the same rule: removed from the copy via `withhold_systems.py` and added to `data/withheld_systems.txt` (revert = delete that line and re-run `fetch_poland`).
- Translation checks: blind back-translation 95-97.5 % agreement per system (same model family, so consistency not independence).
- Coverage (pupil share) before -> after (Poland withheld) -> projected if counsel says yes to China+Brazil+Russia: maths 37.0 -> 36.8 -> 52.7; science 9.2 -> 10.4 -> 28.9; ELA 8.9 -> 9.5 -> 28.0; social studies 6.4 -> 6.7 -> 25.2; CS 5.4 -> 5.7 -> 21.6; arts 5.1 -> 5.8 -> 23.0; languages 5.1 -> 6.7 -> 23.9 (add ~0.3 pt to maths/science/SS/CS if Poland is cleared too).
- Blocked: Indonesia (hosts unreachable), Colombia, Chile, Germany KMK, Portugal (NC-ND), Egypt/Morocco/Iran (unreachable), Bangladesh, Saudi (no document).
- Ship = promote the copy only after deciding the withheld/statute-route list; other session owns `slim-db` (no schema/server storage changes here; server.py touched only for SYSTEM_META rows).
## 2026-10-20 - slim release DB (branch `slim-db`, worktree ../standardgraph-slim; NOT merged, nothing uploaded)

**2,053,529,600 B -> 885,698,560 B (-57%); gzip -6 676 MB -> 310 MB, zstd -10 531 MB -> 241 MB.** Built on a copy (`~/.standardgraph/common_core_slim.db` from `common_core_scan.db`); live DB untouched.
- `scripts/slim_release_db.py` (run AFTER `withhold_systems.py` + floor/flag scripts; `--dry-run`, `--keep-fp32`, refuses `common_core.db`, idempotent): drops `idx_relationships_source` + `idx_relationships_method`; deletes `successor` rows after proving every successor is an exact mirror of a prerequisite and vice versa (0 mismatches, incl. 2,016 llm_validated); drops `keywords` (nothing in `packages/common-core` reads it; `scripts/export_json.py` does, so export from the pipeline DB, not the slim one); float32 -> float16 embeddings; VACUUM.
- Server (`server.py`): successors = prerequisite rows by `target_id`; vectors decoded by blob length (float16 or float32, old installs still work); `ORDER BY id` pinned on the llm_validated edge queries (without it, dropping the method index reordered `prerequisite_rationales`/learning-path edges); `list_systems` `relationships` = 2x prerequisites (still 3,597,184).
- Proof: `scripts/slim_equivalence.py` replays 79 fixed calls (lookup x25, progression x9, learning_path x13, map x15, search x15, list_systems x3) with cached Ollama query vectors. Code change alone on the unslimmed DB: 0/79 diffs. Slim DB: 72/79 byte-identical; the other 7 are all float16: 5 last-digit score roundings (+-0.0001) and 2 rank swaps between exactly tied results (0.6536 vs 0.6536). Tests on the copy: 115 pass.
- float16 recall@10 vs float32, 500 random query standards (top-1 within 1e-3 score: 100% everywhere): hub scope 0.999, same-system 0.994, random other system 0.999 (the scopes the server uses). Global all-systems scope is 0.892 strict-by-id only because verbatim-duplicate standards tie (every returned item is within 1e-3 of the true 10th score: tolerant recall 1.000); the server never searches unscoped. int8+scale failed the bar (same-system 0.978, other-system 0.978) and was skipped.
- Not done (options): `standard_relationships` still carries `id`, `system`, `created_at` per row plus a 103 MB UNIQUE autoindex; WITHOUT ROWID on (source_id,target_id,relationship) would drop ~100 MB more but changes the schema/`ORDER BY id` used above. `keywords` should be dropped from ingestion's release path only.

## 2026-10-20 - world-coverage scan 2 (branch `more-countries`, worktree ../standardgraph-scan)

**Full table + licence quotes: `docs/world-coverage-scan-2.md`. Built into the copy `~/.standardgraph/common_core_scan.db` only (live DB and data/common_core.db untouched).**
- Ingested 6 systems, all licence-clean from a page I fetched: Spain LOMLOE other subjects (BOE reuse terms, 1,137 criteria, translated), Poland pl-men (Prawo autorskie Art. 4; statute basis, counsel check advised; 1,002, translated), Norway no-udir (NLOD; 444, official English), Australia v9 other subjects (CC BY 4.0; 1,681), England uk-nc other (OGL; 137), Scotland social studies (OGL; 117; arts/languages/tech parse failed and was dropped). Each: deterministic extractor in `scripts/<country>/`, committed JSON in `data/`, loader in `packages/ingestion/.../fetch_*.py` (shared `loader_common.py`), embed -> `relate --system` -> `nlp_pass --system --subject` -> LLM score (sonnet batches, applied with `score_batch.py apply`) -> `apply_cosine_floor.py --apply` (re-run AFTER scoring: `score_batch apply` clears the floor marker). Tests `tests/test_scan2.py`; suite 109 pass on the copy.
- Coverage (pupil share): social studies 4.4% -> 6.4%, CS 3.5% -> 5.4%, arts/languages 3.5% -> 5.1%, science 13.5% -> 14.4%, ELA 13.5% -> 14.0%, math 42.1% -> 42.5%.
- Honest result: new links are sparse after scoring + floor (national competency statements vs narrow US standards); arts/world-languages have no hub so are uncrosswalked.
- Findings: held au-acara/uk-nc math came from commonstandardsproject.com (aggregator), not the official files. Several held African systems show all-rights-reserved footers (Kenya, Uganda, Nigeria): the retroactive-bar decision from the world-coverage pass still stands open.
- Blocked/unverified: BC (all rights reserved), Wales/Hwb (no licence), Finland ePerusteet (no licence stated), Canada others, France other subjects (Cloudflare), NZ/Ireland (bot walls). Permission emails: BC `QPIPPCopyright@gov.bc.ca`, Hwb `support@hwbcymru.net`, Rwanda `info@reb.rw`.
- Next: Peru (statute route), Estonia, Denmark, Netherlands, Sweden; ship = promote copy, bump counts (180,954 std / 313 systems), HF upload (Ian).

## 2026-10-19 - crosswalk-quality pass (branch `crosswalk-quality`, worktree ../standardgraph-quality)

**Result: a cosine floor of 0.75 beats baseline on held-out gold, at a real coverage cost. Applied to the copy `~/.standardgraph/common_core_quality.db` only (live DB untouched; `apply_cosine_floor.py` refuses to write `common_core.db`).**

- **What the "LLM score" is:** `[LLM score N/5]` in `crosswalk_mappings.notes` (1-5), written by `scripts/crosswalk_rationale_gen.py` / `score_batch.py`. The scorer prompt *included the cosine and grade delta* (anchored). Score <=2 sets `flagged_for_review=1`; the server hides flagged edges by default (`include_flagged`). **But the flag is not applied consistently:** 28,081 edges scored 1-2 are still unflagged (405 are score 1). Exact-match rows are `[exact-match 5/5]`. All 208k edges are `method=nlp_pass` top-1 hub cosine >=0.70 (no other methods).
- **Gold v2** (`data/crosswalk_gold_v2.csv`, rubric `docs/crosswalk-gold-rubric.md`, sampler `scripts/gold_v2_sample.py`, merge `scripts/gold_v2_build.py`): 209 pairs = original 65 + 128 new unflagged (stratified subject x US-state/intl/AP x LLM score) + 16 flagged. Labelled BLIND (text/grade/system only) by 2 independent sonnet agents, 13 disagreements adjudicated by a 3rd. **Kappa 0.90 (3-class), 0.95 (strict Y vs not), 0.90 (lenient N vs not); 94% raw agreement.** Caveat: both labelers are the same model family on one rubric, so kappa overstates independence and "gold" means "Claude-with-rubric", not a human teacher. Ian spot-checking ~30 pairs would be the real validation.
- **The earlier non-blind labels were inflated.** Same 65 pairs: strict 24/65 (37%) -> 10/65 (15%) blind; lenient 47/65 (72%) -> 44/65 (68%). 14 of 24 old "Y" became "P"; agreement old-vs-blind 44/65, kappa 0.52. Mostly a stricter exact/partial line, not more wrong links.
- **Baseline served graph (unflagged, population-reweighted from the stratified sample): strict 33%, lenient 79%** (raw unweighted sample 18% / 60% because it over-samples low-score cells). Flagged edges: 0/16 strict, 5/16 lenient, so the existing flag is right. LLM score 1: 0/22 lenient; score 2: 39% lenient 0% strict; 3: 65%/9%; 4: 90%/30%; 5: 93%/66%.
- **Where wrong links come from:** (1) low cosine: <0.75 is 35% lenient / 4% strict vs 0.80+ 75-100%; same direction in every subject and system type. (2) AP -> K-12 hub: 29% lenient (level mismatch). (3) grade gap: |grade_delta|>=3 is 35% lenient, 2% strict. (4) topic/operation-word overlap without skill match ("compare", "area", "angles", "algorithm") and level mismatch dominate the N's at high cosine. Lexical Jaccard is also predictive (AUC 0.81 lenient) but is mostly verbatim-adoption, not used.
- **Lever chosen: cosine floor 0.75** (flag, not delete, edges below; `scripts/apply_cosine_floor.py`, reversible via `--revert`, marker ` | COSINE-FLOOR<0.75` in notes; guarded by `tests/test_cosine_floor.py`). Picked because it is the single free parameter that reaches the 90% lenient bar on held-out data (tuned on half the gold, reported on the other half, 200 random stratified splits; floor chosen median 0.76, IQR 0.74-0.76). Held-out: strict 33% -> 46%, lenient 79% -> 91% (5th-95th pct gain +5..+20 lenient). Canonical split seed 0: 34/79 -> 52/96. Grid over (LLM score floor, |grade delta| cap, cosine floor) is in `scripts/crosswalk_tune.py`; combos barely beat cosine alone and lose more coverage.
- **Coverage cost (the honest part):** standards with >=1 unflagged hub link 58.3% -> 41.9% (math 55.8%, science 39.8%, ELA 58.2%, SS 14.4%, CS 19.6%); 56,169 edges (33%) newly flagged. Curve: floor 0.72 -> 51.9% cov (est. lenient ~85%); 0.74 -> 45.2%; 0.75 -> 41.9%; 0.76 -> 38.8%; 0.78 -> 32.9%; 0.80 -> 28.0%. Edges remain queryable with `include_flagged=true`.
- **France:** 456 unscored fr-men edges scored with the repo's 1-5 prompt via 8 sonnet batches (scores: 5:39, 4:168, 3:141, 2:92, 1:16; 108 flagged <=2) and applied to the copy with `score_batch.py apply`. Fixed a Python 3.14 argparse crash in `score_batch.py` (`%` in help).
- **Cost:** 19 sonnet subagent calls total (10 labelers, 1 adjudicator, 8 France scorers), ~1.5M tokens; no per-edge API calls, no opus.
- **Not done / options:** re-scoring the 0.70-0.75 band blind with Claude (56k edges, ~1,100 batch calls at 50/call) could recover the ~35% of it that is lenient-correct; untested because the gold labeler is the same model (circular). Per-system/AP-specific floors; `nlp_pass` DEFAULT_THRESHOLD still 0.70 (new systems need the script re-run).
- Tests on the copy: `DB_PATH=~/.standardgraph/common_core_quality.db uv run --directory packages/common-core pytest ../../tests -q` -> 89 passed.

## 2026-10-19 - world-coverage pass (branch `world-coverage`, worktree ../standardgraph-world)

**Measuring unit:** `scripts/coverage_report.py` (run: `DB_PATH=~/.standardgraph/common_core.db uv run --directory packages/common-core python ../../scripts/coverage_report.py`).
Enrollment snapshot `data/world_enrollment.csv` = World Bank WDI SE.PRM.ENRL + SE.SEC.ENRL (UNESCO UIS), latest year per country, fetched 2026-10-19; gold sample `data/crosswalk_gold.csv` (52 hand-labelled math->ccss edges).

**Baseline (v1.6.2 DB, 175,738 std / 310 systems / 208,442 crosswalks):**
- Headline: **41.4%** of world K-12 pupils (585M of 1,415M) live in a country with a math curriculum in the DB; 33 countries. Science/ELA: 15 countries, 13.5%. Social studies 2 countries 4.4%. CS/arts/world-languages: US only, 3.5%.
- Hub crosswalk coverage (standards with >=1 crosswalk to subject hub): math 79.9%, science 58.1%, ELA 76.5%, social studies 32.0%, CS 36.8%; all 61.2%.
- Crosswalk precision (n=52, 4 intl math systems, single rater Claude): strict 37%, lenient (incl. partial) 71%. Small sample; directional.
- Biggest math gaps by pupils: China 207M, Indonesia 57M, Pakistan 45M, Bangladesh 32M, DR Congo 29M, Egypt 27M, Philippines 25M, Ethiopia 21M.
- Crosswalks are cosine over nomic-embed-text vectors (Ollama; local MacBook has the model), top-1 hub match >=0.70 via `crosswalk_engine/nlp_pass.py`; embeddings via `ingestion.shared.embed`.

**Phase 2/3 result (same day):** `docs/world-coverage-candidates.md` ranks 17 missing countries. Only **France** was truly low-lift (Etalab-2.0, text PDFs); everything else large is all-rights-reserved or unreachable (Turkey/Sri Lanka/Pakistan have good docs but no reuse terms; Vietnam/Russia have the best legal footing but need a human to fetch the official copy; China needs a legal read + OCR).
- Ingested `fr-men` (CP-3e, grades 1-9, 698 standards; lycee not done: education.gouv.fr annexes are behind Cloudflare). Pipeline: `scripts/france/parse_programmes.py` (deterministic) -> Claude translation -> `data/france_math_programmes.json` -> `ingestion.international.fetch_france` -> local-MacBook Ollama `nomic-embed-text` (no fleet needed, ~1 min) -> `relate.py --system fr-men` (new flag; leaves other systems alone) -> `nlp_pass --system fr-men`.
- Built into a copy: `~/.standardgraph/common_core_world-coverage.db` (176,436 std / 311 systems / 208,898 crosswalks). The live DB is untouched; tests: 85 pass + 2 skip on live DB, 87 pass on the copy.
- **After:** math pupils covered 41.35% -> 42.08% (34 countries); fr-men hub crosswalk coverage 65% (456/698; 0.70 cosine threshold), pulling math hub coverage 79.9% -> 79.6%; all-subject 61.2% unchanged. Gold precision (n=65 incl. 13 fr-men): strict 37%, lenient 72%; fr-men alone strict 5/13, lenient 10/13.
- Not done for fr-men: LLM quality scores on its 456 crosswalks (graph was 100% scored; now 456 unscored), direct_family edges (belongs to `iberian_continental`).
- To ship: promote the copy to the live DB, score the new edges, bump counts in README/CLAUDE.md/server.json (`/stats`), then HF upload (Ian only).

## 2026-10-19 - release-prep pass (branch `release-prep`, worktree ../standardgraph-release)

No written pre-release checklist existed (CLAUDE.md only has the publish steps), so I derived one
from the README promises, the registry manifests and the MCP input surface.

**Done**
- Tests: baseline 75 pass / 2 fail (needed `DB_PATH`; main tree's `data/common_core.db` symlink is absent in worktrees). Fixed: tests now honor `DB_PATH`; two stale fixtures (`al-ss.HG.14.a`, `fl-cs.7.08` no longer have precomputed rows after quality flagging) repointed to live rows. After: **82 passed, 0 failed** (`DB_PATH=~/.standardgraph/common_core.db uv run --directory packages/common-core pytest ../../tests -q`).
- Security pass on the 6 MCP tools: all SQL parameterized (only f-string SQL is a constant clause / `?` placeholder lists); FTS query is letters-only; no user-supplied filesystem paths (`/concept-map` serves one fixed file); no secrets in tracked files (regex scan clean; no .env/.db tracked). Fuzzed ids/systems/subject with SQLi, traversal, NUL, 200k chars, RTL: all clean errors. Gap fixed: `search_standards` `limit` unbounded (1e9 returned 1,569 rows) and `query` unbounded -> clamped 1-50 / 2,000 chars. Tests added.
- `server.json` was stale (1.2.3, "154,000+ / 300") -> 1.6.1, 175,000+/310. `smithery.yaml` description was stale ("20,000+ math / 75+") -> fixed.
- Live DB matches docs: 175,738 standards, 310 systems, 208,442 crosswalks. `uv build` OK, `twine check` PASSED on sdist+wheel (built to scratch dir, nothing uploaded).

**Not touched (dirty on main tree, another session's):** docs/overnight_source_decomposition_report.md, uv.lock, .claude/*, docs/spec_map_standard_scores.md.

**Ian-only steps, in order**
1. Merge `release-prep` into main (`git checkout main && git merge release-prep`) once the main tree's dirty files are settled.
2. Bump version: server code changed (search clamp) so 1.6.2. Edit `packages/common-core/pyproject.toml`, `server.json` (both version fields), and rename `[Unreleased]` in CHANGELOG.md to `[1.6.2] - <date>`; commit.
3. `cd packages/common-core && uv build && uvx twine check ../../dist/standardgraph-1.6.2*` then `TWINE_PASSWORD=<pypi token> uvx twine upload --username __token__ ../../dist/standardgraph-1.6.2*` (rotate token after).
4. DB unchanged since 1.6.1: no HuggingFace upload needed.
5. Registry: `mcp-publisher login github && mcp-publisher publish` (reads server.json); Smithery re-sync from smithery.yaml.
6. `git tag v1.6.2 && git push origin main --tags`; then decide public/announce (repo visibility is Ian's call).
7. Ship before OER (per notes).
