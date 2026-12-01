# Tutor-readiness and state of release, 2026-12-01

Question: could StandardGraph and the OER MCP be the backbone of a fast, interest-led tutor
for kids, where the curriculum is tracked silently underneath? And what is left before
StandardGraph 1.6.3 is actually shipped?

Short answers:

- **Release:** there is nothing left to merge. `slim-db`, `more-countries` and
  `harder-countries` are all already in `main` (0 commits ahead each). What is missing is the
  publishing: every remaining step is an upload or a tag, and all of them are Ian's. Two
  public things are broken today (installer link, hosted endpoint).
- **Tutor:** speed is fine (every call under 100 ms warm). The standards side works when the
  tutor asks in curriculum words and the standard exists. "What comes before and after" only
  works for maths. "What do I hand the kid next" only works for maths; for science and social
  studies it returns nothing or maths junk at grades 3 and 6.

Probe script: `scripts/tutor_readiness.py` (commands in its docstring). Run against the
release-candidate DB `~/.standardgraph/common_core_slim.db` and the four OER DBs in
`~/projects/oer-mcp/data/`, local Ollama `nomic-embed-text`, on the MacBook.

## 1. State of release (StandardGraph)

### What is true today

| Thing | State | Checked how |
|---|---|---|
| `main` | version 1.6.3 in `pyproject.toml`, `server.json`, CHANGELOG; contains all three branches | `git log main..<branch>` empty for `slim-db`, `more-countries`, `harder-countries` (also `world-coverage`, `crosswalk-quality`, `release-prep`, `release-1.6.3`) |
| GitHub repo | **public** | `gh repo view` |
| PyPI | **1.6.1** (1.6.2 and 1.6.3 never uploaded) | pypi.org JSON |
| HuggingFace | only the July file `common_core.db` (last modified 2026-07-19); **`common_core_v2.db` is not there** | HF API + HEAD request = 404 |
| `install.sh` on public `main` | downloads `common_core_v2.db` -> **404 since 2026-10-20** | curl |
| Hosted endpoint `standardgraph.walkmakewalk.com/mcp` | **HTTP 530** (Cloudflare cannot reach the tunnel) on 2026-12-01 | curl |
| Git tags | latest is `v1.6.1` | `git tag` |
| Release DB | `~/.standardgraph/common_core_slim.db`, 887,980,032 B, sha256 `9b9d9411e608f550...`; 175,046 standards / 307 systems / 173,485 crosswalks (101,689 served); `integrity_check` ok | sqlite |
| Tests on the release DB | **132 passed** on `main` today | `DB_PATH=~/.standardgraph/common_core_slim.db uv run --directory packages/common-core pytest ../../tests -q` |
| Withheld systems | none of `ca-bc fi-oph rw-reb ke-kicd ug-ncdc ng-nerdc pl-men cn-moe ru-fop` are in the release DB; `br-bncc` is maths only (the older ingest), the statute-route non-maths rows are not loaded | sqlite |
| Local live DB `~/.standardgraph/common_core.db` | still the July 1.6.1 file (175,738 / 310); Claude Desktop serves this through PyPI 1.6.1 | MCP instructions, file date |

So the branches needed nothing from this session. No merge was made because none was owed.

### What stands between here and shipped (all Ian, in this order)

1. **Upload the DB to HuggingFace** as `common_core_v2.db`. This also fixes the 404 in the
   public installer. Needs the HF token (rotate after).
   `uvx huggingface-cli upload swoopeagle/standardgraph ~/.standardgraph/common_core_slim.db common_core_v2.db --repo-type dataset`
2. **PyPI 1.6.3.** `cd packages/common-core && uv build && uvx twine check ../../dist/standardgraph-1.6.3*`, then `uvx twine upload --username __token__ ../../dist/standardgraph-1.6.3*` (rotate the token after). The 1.6.3 server still reads the old float32 file, so the order of 1 and 2 does not break existing installs.
3. **Tag and registries.** `git tag v1.6.3 && git push origin main --tags`; `mcp-publisher login github && mcp-publisher publish`; Smithery re-sync.
4. **Hosted endpoint.** It is down regardless of the release (530). Bring the tunnel back on Mini 2, then point `DB_PATH` at the v2 file and upgrade the package in `~/sg-serve-env`.
5. **Local DBs** (not outward-facing, but it overwrites a 2 GB file a running server has open, so left for a deliberate moment): make `common_core_harder.db` the pipeline DB (it has scans 2 and 3; the current `common_core.db` does not), and point Claude Desktop's `DB_PATH` at the slim file.
6. **Housekeeping:** six merged worktrees (`standardgraph-{slim,scan,harder,quality,world,release}`) and their branches can go. `main` has two modified files and three untracked ones from an older session (`uv.lock`, `docs/overnight_source_decomposition_report.md`, `.claude/*`, `docs/spec_map_standard_scores.md`); they have sat there since at least 2026-10-19 and were not touched.

### Blocked on Ian or counsel (none of these block 1.6.3)

- The withheld list (`data/withheld_systems.txt`) and the statute-route systems (China, Brazil non-maths, Russia, Poland) stay out until counsel answers. Not touched here.
- Sweden is in the release on "CC0 via link"; the 2026-10-20 note says to confirm with Skolverket.
- Open from scan 2: held `au-acara` / `uk-nc` maths came through an aggregator, not the official files.
- Permission emails sent 2026-10-20 (BC, Finland, Rwanda): no answers recorded.

### OER MCP, for comparison

Already published: repo public, PyPI `oer-mcp` 1.1.0 matches the repo version, four DBs on HuggingFace (2026-07-15). Clean tree apart from an untracked `AGENTS.md`. Nothing unmerged. "Ship StandardGraph before OER" is moot; OER is out, and the StandardGraph on PyPI is one DB generation behind what OER was aligned against in July (fine, the schema did not change).

## 2. Tutor-readiness test

Method: for each rabbit hole, two phrasings (the kid's own words, and a one-line rewrite into curriculum words that a tutor model would produce), searched in the relevant hub at grades 3, 6 and HS (the DB has one `HS` grade, there is no separate grade 9). Then `get_progression`, `lookup_standard` / `get_learning_path` on the grade-6 hit for before and after, and OER `search_content` per grade band plus `fetch_for_standard`. About 170 calls in total, counting a second OER pass with only the NC-SA DB searched. Relevance was judged by reading the results (Claude, one rater).

| Rabbit hole | Standards at 3 / 6 / HS | Before and after | Resource to hand over | Verdict |
|---|---|---|---|---|
| **Minecraft redstone** (CSTA, NGSS) | CSTA has no logic or circuit standard at any grade; best hits score 0.53-0.57 and are wrong (network security, debugging). NGSS: grade 3 marginal (`3-PS2-3` electric/magnetic interactions, 0.57); grade 6 wrong; HS right (`HS-PS2-5` current and magnetic field, 0.70). The real elementary anchor, `4-PS3-2` (energy moved by electric currents), is grade 4, so a grade-3 search cannot see it. | CSTA: no relationship edges at all. NGSS: "previous grade, same domain" guesses only; no successors. | K-5 and 6-8: maths junk (speedometer, dials on a meter). 9-12: OpenStax College Physics "Ohm's Law: Resistance and Simple Circuits" exists but only surfaces when the core DB is excluded (see gap 1). `fetch_for_standard NGSS.4-PS3-2`: 0. | Mostly junk. Honest answer is "this is off the US K-8 curriculum", and the tools do not say so. |
| **Why the moon changes shape** (NGSS) | Grade 3: nothing right (0.57, life cycles and climates); the real ones are `1-ESS1-1` and `5-ESS1-2`. Grade 6: `MS-ESS1-1` at 0.84, exactly right. HS: `HS-ESS1-4` orbital motion, 0.63, fair. | `get_progression` gets grades 1, 5, 6, HS right and pads K, 2, 3, 4 with unrelated standards, with no scores to tell them apart. Before: grade-5 Earth-science list by heuristic (two of five relevant). After: none. | No astronomy content exists. `fetch_for_standard NGSS.MS-ESS1-1`: 0. Closest is College Physics "Tides" at 9-12. | Standards good at 6. Nothing to hand over. |
| **How a Pokemon card gets its price** (C3 economics, CCSS maths) | C3: grade 3 weak (0.62, "resources used to produce goods"); grade 6 right (`D2.Eco.6.6-8` supply and demand, 0.69); HS fair (`D2.Eco.4.9-12` competition, 0.64). CCSS: grade 3 junk; grade 6 right (`6.RP.3.c` percent, 0.69); HS fair (`HSF.LE.A.1.c`, 0.66). | **CCSS works:** `6.RP.3.c` has 6 validated prerequisites and 6 successors (`7.RP.3` next). The full path back to K is 68 standards, too long to use raw. C3: no edges. | **Maths works:** `fetch_for_standard CCSS.MATH.6.RP.3.c` gives OpenStax Prealgebra "Understand Percent" worked examples (LLM-verified) and IM Grade 6 lessons (publisher-tagged). Economics: 0 aligned to the C3 standard; an AP Microeconomics supply-and-demand chapter exists at 9-12 but is hidden by gap 1. | The one case that works end to end, on the maths half only. |
| **How a bridge holds weight** (NGSS) | Grade 3: `3-PS2-1` balanced and unbalanced forces, 0.74, right (and rank 1 even for the kid's own words, at 0.51). Grade 6: `MS-ETS1-1` engineering design, 0.65, fair; `MS-PS2-2` (the forces standard) not in the top 3. HS: `HS-PS2-3`, `HS-ETS1-2`, 0.65, partial. | Heuristic previous-grade lists only; no successors. | `fetch_for_standard NGSS.MS-PS2-2` returns OpenStax College Physics (Newton's first law), a college text tagged 9-12 and aligned by raw embedding. Nothing at K-5 or 6-8. | Standards fair. Resource is the wrong reading level. |
| **A news story: how the votes get counted** (C3 civics) | Right at all three: `D2.Civ.2.3-5` (0.72), `D2.Civ.11.6-8` / `D2.Civ.2.6-8` (0.73, 0.70), `D2.Civ.2.9-12` (0.76). | None in the graph. (C3 repeats each indicator across bands, so `Civ.2.3-5 -> Civ.2.6-8 -> Civ.2.9-12` is derivable from the IDs, but the server does not do it.) | 0 aligned to any C3 civics standard tried. Sociology "Voter Participation" exists at 9-12, hidden by gap 1. Nothing K-8. | Standards good. Nothing to hand over below high school. |

### Patterns

- **Kid words do not work as queries.** Raw phrasings score 0.45-0.52 and are mostly wrong (redstone -> encryption; moon -> inherited traits). The same topic in curriculum words scores 0.63-0.84 when a matching standard exists. The tutor model has to translate first; that costs nothing extra if it is told to.
- **There is a usable relevance line, but the server does not draw it.** In this sample every correct hit scored 0.63 or more and nearly all junk 0.60 or less. `search_standards` always returns its top k, and `get_progression` fills every grade with something and returns no score, so the tutor cannot tell "taught in grade 5" from "nothing here, have a filler".
- **The grade filter is exact.** NGSS and most frameworks teach a topic at some grades and not others; asking for grade 3 hides the grade 1, 4 and 5 standards that are the real answer.
- **Before and after is maths only.** Relationship edges by hub: CCSS 2,016 LLM-validated + 1,922 heuristic; CCSS-ELA 3,047 heuristic; NGSS 475 heuristic on 72 of 208 standards; C3 0; CSTA 0. `get_learning_path` at default strength returned a path of length 1 for every non-maths target.
- **OER below high school is maths only.** Science is 7 OpenStax college texts (band `9-12`/`college`), social studies 8 more. NGSS alignments cover 111 standards, of which 7 are below middle school; C3 alignments cover 48.
- **IDs differ between the two servers' callers.** StandardGraph's CCSS IDs drop the cluster letter in grades 6-8 (`CCSS.MATH.6.RP.3`) and keep it elsewhere (`CCSS.MATH.3.MD.B.3`). Passing the official `6.RP.A.3` to OER gives a silent 0 from `fetch_for_standard` and `unknown_standard` from `check_coverage` and `get_learning_path`.

### Timings

Server time, in-process, warm, local Ollama for the query embedding. MCP stdio adds a few ms; a remote host adds its network.

| Tool | Calls | Median | Max |
|---|---|---|---|
| SG `search_standards` | 48 | 17 ms | 66 ms |
| SG `get_progression` | 8 | 18 ms | 20 ms |
| SG `lookup_standard` / `get_learning_path` | 18 | 1 ms | 5 ms |
| SG `map_standard` | 8 | 28 ms | 56 ms |
| OER `search_content` (4 DBs) | 30 | 53 ms | 240 ms (first call of a process: 789 ms) |
| OER `fetch_for_standard` | 5 | 17 ms | 18 ms |
| OER `check_coverage` / `get_learning_path` | 10 | 5 ms | 8 ms |

Two things that are slow:

- **OER with its default config on any machine but Mini 2: 3.0-3.4 s per search.** `OLLAMA_BASE_URL` defaults to the fleet's link-local address (`169.254.1.1`); every call waits out the 3 s timeout, then falls back to keyword search, and the failure is not remembered. Measured twice in a row.
- **Round trips, not server time.** One rabbit hole took 8-12 tool calls (one system and one grade per search). At 17 ms each the servers are not the cost; a model turn per call is.

## 3. Gap list, ranked

Ranked by what it unlocks for the tutor against the work it takes.

| # | Change | Where | Size |
|---|---|---|---|
| 1 | **Fix the cross-database merge in `search_content`.** `queries.py` concatenates each DB's ranked list and runs `_rrf([merged])` on the single list, which keeps concatenation order, so core (all maths) always outranks ncsa. Every science and social-studies chunk is unreachable by search unless a filter happens to exclude core. Fuse the per-DB lists by rank instead. | OER | small |
| 2 | **Say "nothing here".** Return the score in `get_progression`, drop stages under a floor (about 0.62 on this sample; tune it), and add a `min_score` to `search_standards`. Then an empty result means the topic is off-curriculum at that grade, which is what a tutor needs to know. | SG | small |
| 3 | **Nearby grades.** Let `grade` take a band or `+-1/2` so a grade-3 search can return the grade 1, 4 or 5 standard that actually holds the topic. | SG | small |
| 4 | **Default the OER embedder to localhost and remember a failed embed** for a minute, so a missing Ollama costs 3 s once, not on every call. | OER | small |
| 5 | **Accept both CCSS ID spellings** (with and without the cluster letter) in OER lookups; return `unknown_standard` from `fetch_for_standard` too, not a silent 0. | OER (or normalise in SG) | small |
| 6 | **C3 before/after from the IDs.** The same indicator number runs K-2 -> 3-5 -> 6-8 -> 9-12; write those as edges. | SG | small |
| 7 | **One call per rabbit hole.** `search_standards` over several systems and grades at once (or a `systems=[...]`, `grades=[...]` pair), to cut 8-12 round trips to 2-3. | SG | medium |
| 8 | **Real NGSS progressions.** Replace the previous-grade heuristic with validated edges (NGSS publishes its own DCI progressions; the CCSS method was LLM validation), and return successors. CSTA the same way, smaller. | SG | medium |
| 9 | **K-8 science and social-studies content.** Without it the tutor has nothing to hand a grade 3 or 6 kid outside maths, whatever else is fixed. This is an ingest of new openly licensed sources, each needing a licence read first. It is the biggest gap and the only large one. | OER | large |

Not a server change: the tutor model must rewrite the kid's words into curriculum terms before searching, and must be allowed to say "this is not on your school's list, it is still worth doing" (redstone).

Gaps 1-6 are about a week of small fixes and would make the maths path solid and the science/social path honest. Gap 9 decides whether this is a maths tutor or a general one.

### Flag: crosswalk rows are not human-verified

0 of 173,485 crosswalk rows have been checked by a person. The quality numbers that exist (strict 46 %, lenient 91 % on served rows after the 0.75 floor) come from Claude labelling against a rubric, not from a teacher.

**Does it matter for a tutor? Mostly no, in one place yes.**

- None of the five cases needed `map_standard`. Searching a hub, walking a progression and fetching content never touch a crosswalk row. A tutor that tracks progress against the hub frameworks (CCSS, NGSS, C3, CSTA) is unaffected.
- It matters as soon as progress is reported in the kid's own system ("this covered Texas 6.4B", "this is Year 7 in England"). That sentence rests on an unverified row that is an exact match less than half the time. Fine for a silent internal estimate; not fine printed in a report a parent or teacher will rely on, without a hand check or an "approximately".
- The unverified layer that touches this use more is on the OER side: science and social-studies content is aligned to NGSS and C3 by raw embedding with no verify pass (only CCSS got one). `NGSS.HS-ESS1-4` returned three chunks scored 0.65-0.70, the "light" band. That is the "what do I hand the kid" answer, so it deserves the check before the crosswalks do.
