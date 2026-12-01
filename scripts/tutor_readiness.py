"""Tutor-readiness probe: replay what a kid-tutor agent would ask, with timings.

Calls the MCP tool functions in-process (same code path as the server), so the
times are server time without MCP/stdio overhead. Results: docs/tutor-readiness-2026-12.md

  # StandardGraph (run from this repo)
  DB_PATH=~/.standardgraph/common_core_slim.db uv run --directory packages/common-core \
      python ../../scripts/tutor_readiness.py sg
  # OER MCP (run with the oer-mcp repo's environment)
  OER_DATA_DIR=~/projects/oer-mcp/data OLLAMA_BASE_URL=http://localhost:11434 \
      uv run --directory ~/projects/oer-mcp python ~/projects/standardgraph/scripts/tutor_readiness.py oer
"""
import json
import sys
import time

# (case, kid's words, tutor's curriculum rephrase, [(system, hub name)], OER grade-6 standard to fetch)
CASES = [
    ("redstone", "how does minecraft redstone work", "logic gates and circuits; electric current in a circuit",
     ["csta", "ngss"], "NGSS.4-PS3-2"),
    ("moon", "why does the moon change shape", "phases of the moon; Earth-sun-moon system",
     ["ngss"], "NGSS.MS-ESS1-1"),
    ("pokemon", "how does a pokemon card get its price", "supply and demand, scarcity, price; ratios and percent",
     ["c3", "ccss"], "CCSS.MATH.6.RP.A.3"),
    ("bridge", "how does a bridge hold weight", "balanced and unbalanced forces; engineering design of structures",
     ["ngss"], "NGSS.MS-PS2-2"),
    ("election", "how do they count the votes in the election", "elections, voting and representation; civic participation",
     ["c3", "ccss"], "CCSS.MATH.6.SP.B.5"),
]
GRADES = ["3", "6", "HS"]


def timed(fn, **kw):
    t = time.perf_counter()
    try:
        out = fn(**kw)
    except Exception as e:  # report, don't die: a tutor sees this as a failed call
        out = {"error": repr(e)}
    ms = (time.perf_counter() - t) * 1000
    if isinstance(out, str):
        try:
            out = json.loads(out)
        except ValueError:
            out = {"text": out}
    return ms, out


def brief(out, n=12):
    """First list of dicts in the response, trimmed to id + text."""
    if isinstance(out, list):
        out = {"results": out}
    if not isinstance(out, dict):
        return out
    if out.get("stages"):  # get_progression: one line per grade stage
        return {"key": "stages", "n": len(out["stages"]), "rows": [
            f"g{st['grade']}: " + " | ".join(f"{x['id']} {x['text'][:60]}" for x in st["standards"][:2]) for st in out["stages"]]}
    if "error" in out:
        return out["error"]
    for k, v in out.items():
        if isinstance(v, list) and v and isinstance(v[0], dict):
            rows = []
            for r in v[:n]:
                rid = r.get("id") or r.get("standard_id") or r.get("chunk_id") or r.get("to_id")
                txt = r.get("standard_text") or r.get("text") or r.get("description") or r.get("title") or ""
                extra = {x: r[x] for x in ("grade", "relevance_score", "score", "similarity", "source", "grade_band", "content_type", "confidence") if x in r}
                rows.append(f"{rid} {extra} {str(txt)[:110]}")
            return {"key": k, "n": len(v), "rows": rows}
    return {k: (v if not isinstance(v, (list, dict)) else f"<{type(v).__name__} {len(v)}>") for k, v in out.items()}


def show(label, ms, out):
    print(f"\n[{ms:7.0f} ms] {label}")
    b = brief(out)
    if isinstance(b, dict) and "rows" in b:
        print(f"   {b['key']}: {b['n']}" + (f"  mode={out.get('search_mode')}" if "search_mode" in out else ""))
        for r in b["rows"]:
            print("   -", r)
    else:
        print("   ", json.dumps(b, default=str)[:600])


def run_sg():
    from common_core import server as s
    tool = lambda f: getattr(f, "fn", f)  # FastMCP wraps tools; unwrap if needed
    search, prog, path, mapper, lookup = map(tool, (s.search_standards, s.get_progression, s.get_learning_path, s.map_standard, s.lookup_standard))
    for case, kid, tutor, systems, _ in CASES:
        print(f"\n===== {case} =====")
        for system in systems:
            for q, who in ((kid, "kid"), (tutor, "tutor")):
                top6 = None
                for g in GRADES:
                    ms, out = timed(search, query=q, system=system, grade=g, limit=3)
                    show(f"search_standards[{who}] {system} g{g}: {q!r}", ms, out)
                    if g == "6" and who == "tutor":
                        b = brief(out)
                        if isinstance(b, dict) and b.get("rows"):
                            top6 = b["rows"][0].split()[0]
                if who == "tutor":
                    ms, out = timed(prog, concept=q, system=system)
                    show(f"get_progression {system}: {q!r}", ms, out)
                    if top6:
                        ms, out = timed(path, target=top6, system=system)
                        show(f"get_learning_path {system} target={top6}", ms, out)
                        print("    raw keys:", {k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in out.items()} if isinstance(out, dict) else out)
                        ms, out = timed(mapper, standard_id=top6, from_system=system, to_system="uk-nc" if system == "ccss" else "ca-sci" if system == "ngss" else "tx-ss" if system == "c3" else "fl-cs")
                        show(f"map_standard {top6} -> other system", ms, out)


def run_oer():
    from oer_server import server as s
    tool = lambda f: getattr(f, "fn", f)
    search, fetch, cov, lpath = map(tool, (s.search_content, s.fetch_for_standard, s.check_coverage, s.get_learning_path))
    bands = {"3": "K-5", "6": "6-8", "HS": "9-12"}
    for case, kid, tutor, systems, std in CASES:
        print(f"\n===== {case} =====")
        for q, who in ((kid, "kid"), (tutor, "tutor")):
            for g in GRADES:
                ms, out = timed(search, query=q, grade_band=bands[g], limit=3)
                show(f"search_content[{who}] band={bands[g]}: {q!r}", ms, out)
        system = "ngss" if std.startswith("NGSS") else "ccss"
        ms, out = timed(fetch, standard_id=std, limit=3, include_content=False)
        show(f"fetch_for_standard {std}", ms, out)
        ms, out = timed(cov, standard_id=std, system=system)
        show(f"check_coverage {std}", ms, out)
        ms, out = timed(lpath, standard_id=std, system=system)
        show(f"get_learning_path {std}", ms, out)


def run_oer_ncsa():
    """Same probe with only the NC-SA DB searched (science + social studies live there).
    Shows what search_content would return if core results did not crowd it out."""
    from oer_server import queries
    queries.attached_schemas = lambda conn: ["ncsa"]
    run_oer()


if __name__ == "__main__":
    {"sg": run_sg, "oer": run_oer, "oer-ncsa": run_oer_ncsa}[sys.argv[1]]()
