"""Tutor-readiness fixes (docs/tutor-readiness-2026-12.md gaps 2, 3, 6)."""
import json

import numpy as np

from common_core import server as s

_tool = lambda f: getattr(f, "fn", f)


def test_c3_before_and_after_come_from_the_grade_band():
    out = json.loads(_tool(s.lookup_standard)("c3.D2.Civ.2.6-8", system="c3"))
    assert out["prerequisites"] == ["c3.D2.Civ.2.3-5"]
    assert out["successors"] == ["c3.D2.Civ.2.9-12"]
    assert out["prerequisites_method"] == "c3_band_sequence"

    path = json.loads(_tool(s.get_learning_path)("c3.D2.Civ.2.9-12", system="c3"))
    assert [n["id"].rsplit(".", 1)[1] for n in path["path"]] == ["K-2", "3-5", "6-8", "9-12"]

    first = json.loads(_tool(s.lookup_standard)("c3.D2.Civ.2.K-2", system="c3"))
    assert first["prerequisites"] == []


def test_min_score_lets_search_and_progression_say_nothing_here(monkeypatch):
    vec = np.random.default_rng(0).standard_normal(768).astype(np.float32)
    monkeypatch.setattr(s, "_embed_query", lambda text: vec)
    search = _tool(s.search_standards)
    assert len(json.loads(search("x", system="ngss", limit=3))) == 3
    assert json.loads(search("x", system="ngss", limit=3, min_score=1.01)) == []

    prog = _tool(s.get_progression)
    stages = json.loads(prog("x", system="ngss", min_score=-1))["stages"]
    assert stages and all("score" in st["standards"][0] for st in stages)
    assert json.loads(prog("x", system="ngss", min_score=1.01))["stages"] == []


def test_grade_range_widens_an_exact_grade(monkeypatch):
    vec = np.random.default_rng(0).standard_normal(768).astype(np.float32)
    monkeypatch.setattr(s, "_embed_query", lambda text: vec)
    got = json.loads(_tool(s.search_standards)("x", system="ngss", grade="1-5", limit=50))
    assert {r["grade"] for r in got} > {"3"} and {r["grade"] for r in got} <= {"1", "2", "3", "4", "5"}


def test_search_takes_several_systems_and_names_each(monkeypatch):
    vec = np.random.default_rng(0).standard_normal(768).astype(np.float32)
    monkeypatch.setattr(s, "_embed_query", lambda text: vec)
    search = _tool(s.search_standards)
    got = json.loads(search("x", system="ngss, csta", limit=50))
    assert {r["system"] for r in got} == {"ngss", "csta"}
    assert {r["system"] for r in json.loads(search("x", system=["c3"], limit=5))} == {"c3"}
    scores = [r["relevance_score"] for r in got]
    assert scores == sorted(scores, reverse=True)


def test_ngss_and_csta_have_validated_before_and_after():
    moon = json.loads(_tool(s.lookup_standard)("NGSS.MS-ESS1-1", system="ngss"))
    assert moon["prerequisites_method"] == "llm_validated"
    assert "NGSS.1-ESS1-1" in moon["prerequisites"] and moon["successors"]
    path = json.loads(_tool(s.get_learning_path)("NGSS.MS-ESS1-1", system="ngss"))
    assert path["path_length"] > 1 and path["path"][-1]["id"] == "NGSS.MS-ESS1-1"
    cs = json.loads(_tool(s.get_learning_path)("csta.2-AP-13", system="csta"))
    assert [n["id"] for n in cs["path"]][-2:] == ["csta.1B-AP-11", "csta.2-AP-13"]
