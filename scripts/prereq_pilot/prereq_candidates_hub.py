#!/usr/bin/env python3
"""Candidate prerequisite pairs for a non-maths hub (NGSS, CSTA).

Same recipe as prereq_candidates.py (strictly lower grade, cosine floor, top-k,
cross-domain allowed), plus every earlier-grade standard that shares the target's
strand code (NGSS core idea 'ESS1', CSTA concept 'AP'): the frameworks' own
progressions run along those strands, so they are candidates whatever the cosine.

  uv run python scripts/prereq_pilot/prereq_candidates_hub.py <db> <system> <out.json>
"""
import json
import re
import sqlite3
import sys

import numpy as np

DB, SYSTEM, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
FLOOR, TOP_K = 0.60, 4
GRADE_ORDER = ["K", "1", "2", "3", "4", "5", "6", "7", "8", "HS"]
gkey = GRADE_ORDER.index
STRAND = {"ngss": r"-([A-Z]+\d)-", "csta": r"-([A-Z]+)-"}[SYSTEM]


def strand(sid):
    m = re.search(STRAND, sid)
    return m.group(1) if m else None


conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
rows = conn.execute(
    "SELECT s.id, s.grade, s.domain, s.standard_text, e.vector, e.dimensions "
    "FROM standards s JOIN embeddings e ON e.standard_id = s.id WHERE s.system=?", (SYSTEM,)
).fetchall()
dim = rows[0][5]
dt = np.float16 if len(rows[0][4]) == dim * 2 else np.float32
mat = np.frombuffer(b"".join(r[4] for r in rows), dtype=dt).reshape(len(rows), dim).astype(np.float32)
mat /= np.linalg.norm(mat, axis=1, keepdims=True) + 1e-9
S = mat @ mat.T

out = []
for i, (tid, tg, tdom, ttext, *_ ) in enumerate(rows):
    lower = [j for j in range(len(rows)) if gkey(rows[j][1]) < gkey(tg)]
    by_cos = sorted((j for j in lower if S[i, j] >= FLOOR), key=lambda j: -S[i, j])[:TOP_K]
    # same strand: the nearest earlier grade that has it (the next rung down), top-k by cosine
    same = [j for j in lower if strand(rows[j][0]) == strand(tid)]
    if same:
        top = max(gkey(rows[j][1]) for j in same)
        same = sorted((j for j in same if gkey(rows[j][1]) == top), key=lambda j: -S[i, j])[:TOP_K]
    for j in dict.fromkeys([*by_cos, *same]):
        out.append({
            "key": f"{tid}|{rows[j][0]}", "target_id": tid, "prereq_id": rows[j][0],
            "target_grade": tg, "prereq_grade": rows[j][1],
            "target_domain": tdom, "prereq_domain": rows[j][2],
            "target_text": ttext, "prereq_text": rows[j][3],
            "cosine": round(float(S[i, j]), 4), "same_strand": j in same,
        })
json.dump(out, open(OUT, "w"), ensure_ascii=False, indent=0)
print(f"{SYSTEM}: {len(rows)} standards, {len(out)} candidate pairs, "
      f"{sum(c['same_strand'] for c in out)} same-strand, "
      f"{len({c['target_id'] for c in out})} targets with a candidate")
