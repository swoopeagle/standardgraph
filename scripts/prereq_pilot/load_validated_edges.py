#!/usr/bin/env python3
"""Load LLM-validated prerequisite edges from a JSONL file into a StandardGraph DB.

Each line: {"target_id", "prereq_id", "system", "label": "HARD"|"SOFT", "cosine", "reason"}
(prereq_id is a prerequisite of target_id). Idempotent: rows are upserted as
method='llm_validated', upgrading any grade_heuristic row for the same pair, with
the same encoding as the CCSS pilot (HARD=0.9, SOFT=0.5, notes 'llm_prereq ...').
Mirror successor rows are written only if the DB stores successors (the release
DB does not; the server derives them).

  uv run python scripts/prereq_pilot/load_validated_edges.py <db> data/prereq_edges/ngss_csta.jsonl
"""
import json
import sqlite3
import sys

CONF = {"HARD": 0.9, "SOFT": 0.5}
UPSERT = """
INSERT INTO standard_relationships
    (source_id, target_id, relationship, system, confidence_score, notes, method, flagged_for_review)
VALUES (?, ?, ?, ?, ?, ?, 'llm_validated', 0)
ON CONFLICT(source_id, target_id, relationship) DO UPDATE SET
    confidence_score = excluded.confidence_score, notes = excluded.notes,
    method = 'llm_validated', flagged_for_review = 0
"""


def main(db, path):
    con = sqlite3.connect(db)
    ids = {r[0] for r in con.execute("SELECT id FROM standards")}
    mirror = con.execute(
        "SELECT 1 FROM standard_relationships WHERE relationship='successor' LIMIT 1").fetchone()
    n = skipped = 0
    for line in open(path):
        e = json.loads(line)
        if e["target_id"] not in ids or e["prereq_id"] not in ids:
            skipped += 1
            continue
        note = f"llm_prereq cosine={e['cosine']:.4f} {e['label'].lower()}: {e['reason']}"
        args = (e["system"], CONF[e["label"]], note)
        con.execute(UPSERT, (e["target_id"], e["prereq_id"], "prerequisite", *args))
        if mirror:
            con.execute(UPSERT, (e["prereq_id"], e["target_id"], "successor", *args))
        n += 1
    con.commit()
    print(f"{db}: upserted {n} edges ({'with' if mirror else 'no'} successor mirrors), skipped {skipped} unknown ids")
    for row in con.execute(
        "SELECT system, COUNT(*), COUNT(DISTINCT source_id) FROM standard_relationships "
        "WHERE method='llm_validated' AND relationship='prerequisite' GROUP BY 1"):
        print("  validated prerequisite rows:", row)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
