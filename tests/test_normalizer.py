"""Tests for matcher.taxonomy.normalizer."""

import json
from pathlib import Path

import pytest

from matcher.taxonomy.normalizer import extract_skills

TAXONOMY_PATH = Path(__file__).resolve().parents[1] / "data" / "taxonomy.json"
EMPTY = {"canonical_skills": [], "matched_aliases": []}


def skills(text):
    return extract_skills(text)["canonical_skills"]


def test_cpp_and_csharp():
    assert skills("C++") == ["cpp"]
    assert skills("C#") == ["csharp"]


def test_dotnet():
    assert skills(".NET") == ["dotnet"]


@pytest.mark.parametrize("text", ["Node.js", "NodeJS", "node js"])
def test_nodejs_spellings(text):
    assert skills(text) == ["nodejs"]


def test_duplicates_collapse():
    assert skills("Node.js, NodeJS, node js") == ["nodejs"]


@pytest.mark.parametrize("text", ["sklearn", "scikit learn", "scikit-learn"])
def test_scikit_learn_spellings(text):
    assert skills(text) == ["scikit-learn"]


def test_golang():
    assert skills("Golang") == ["go"]


def test_matched_aliases_keep_raw_strings():
    result = extract_skills("python, Python, py")
    assert result["canonical_skills"] == ["python"]
    assert result["matched_aliases"] == ["python", "Python", "py"]


def test_canonical_skills_sorted():
    assert skills("React, Docker, AWS") == ["aws", "docker", "react"]


@pytest.mark.parametrize("text", ["", "   \n\t "])
def test_empty_input(text):
    assert extract_skills(text) == EMPTY


def test_irrelevant_text():
    assert extract_skills("I enjoy hiking and cooking on weekends.") == EMPTY


def test_google_does_not_match_go():
    assert "go" not in skills("Google")


def test_good_leadership_does_not_match_go():
    assert "go" not in skills("good leadership")


def test_react_does_not_match_r():
    assert skills("React") == ["react"]


def test_google_sheets_returns_nothing():
    assert skills("Google Sheets & good leadership") == []


def test_r_programming():
    assert skills("R programming") == ["r"]


def test_r_and_d_does_not_match_r():
    assert "r" not in skills("R&D")


def test_go_to_market_does_not_match_go():
    assert "go" not in skills("Go-to-market")


def test_lowercase_verb_go_does_not_match():
    assert "go" not in skills("we go far")


def test_go_before_full_stop():
    assert skills("Experienced in Go.") == ["go"]


def test_result_keys():
    assert set(extract_skills("Python")) == {"canonical_skills", "matched_aliases"}


@pytest.mark.parametrize("value", [None, 42, ["python"], b"python"])
def test_non_string_raises(value):
    with pytest.raises(TypeError):
        extract_skills(value)


def test_taxonomy_size():
    taxonomy = json.loads(TAXONOMY_PATH.read_text(encoding="utf-8"))
    assert len(taxonomy) >= 60
    assert sum(len(aliases) for aliases in taxonomy.values()) >= 80


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Python-based APIs", ["python"]),
        ("AWS-certified", ["aws"]),
        ("HTML&CSS", ["css", "html"]),
    ],
)
def test_long_aliases_touch_hyphen_and_ampersand(text, expected):
    assert skills(text) == expected

