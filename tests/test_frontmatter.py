"""Every skill/template frontmatter must parse as YAML (F-001)."""

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def frontmatter(path):
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return None
    end = text.find("\n---", 3)
    if end == -1:
        return None
    return text[3:end]


def test_frontmatter_is_valid_yaml():
    files = (sorted((ROOT / "skills").rglob("*.md"))
             + sorted((ROOT / "templates").rglob("*.md")))
    checked = 0
    for path in files:
        fm = frontmatter(path)
        if fm is None:
            continue
        data = yaml.safe_load(fm)
        assert isinstance(data, dict), f"{path}: frontmatter is not a mapping"
        checked += 1
    assert checked >= 8, f"only {checked} frontmatter files checked"
