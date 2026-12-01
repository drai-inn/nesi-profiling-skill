import re
from importlib.metadata import entry_points
from pathlib import Path

from pydantic_ai_skills import discover_skills


def installed_skill_dir() -> Path:
    (ep,) = entry_points(group="rse_agent.skills.nesi", name="nesi-profiling")
    return Path(str(ep.load()()))


def test_entry_point_skill_is_discovered():
    skills = discover_skills(installed_skill_dir())
    assert [s.name for s in skills] == ["nesi-profiling"]


def test_every_referenced_file_is_installed():
    root = installed_skill_dir()
    text = "\n".join(p.read_text() for p in [root / "SKILL.md", *root.glob("references/*.md")])
    for ref in set(re.findall(r"references/[\w-]+\.md", text)):
        assert (root / ref).is_file(), ref
