from pathlib import Path

PROMPT_DIR = Path(__file__).parent

_cache: dict[str, str] = {}


def load_prompt(name: str) -> str:
    if name not in _cache:
        _cache[name] = (PROMPT_DIR / name).read_text(encoding="utf-8")
    return _cache[name]


def render_insight(prospect: str, playbooks: str, rolling_summary: str,
                   transcript: str) -> str:
    return load_prompt("v1_insight.txt").format(
        prospect=prospect, playbooks=playbooks or "(none)",
        rolling_summary=rolling_summary or "(none yet)", transcript=transcript)


def render_summary(prospect: str, transcript: str) -> str:
    return load_prompt("v1_summary.txt").format(prospect=prospect, transcript=transcript)
