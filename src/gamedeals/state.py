import json
from pathlib import Path
from typing import Any, Dict, Set


DEFAULT_STATE_PATH = Path("data/state.json")


def _ensure_dir(path: Path) -> None:
    if path.parent and not path.parent.exists():
        path.parent.mkdir(parents=True, exist_ok=True)


def load_state(path: Path = DEFAULT_STATE_PATH) -> Dict[str, Set[str]]:
    if not path.exists():
        return {"epic": set(), "humble": set(), "bundles": set(), "steam": set()}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return {
            "epic": set(raw.get("epic", [])),
            "humble": set(raw.get("humble", [])),
            "bundles": set(raw.get("bundles", [])),
            "steam": set(raw.get("steam", [])),
        }
    except Exception:
        return {"epic": set(), "humble": set(), "bundles": set(), "steam": set()}


def save_state(state: Dict[str, Set[str]], path: Path = DEFAULT_STATE_PATH) -> None:
    _ensure_dir(path)
    serializable: Dict[str, Any] = {
        "epic": sorted(state.get("epic", set())),
        "humble": sorted(state.get("humble", set())),
        "bundles": sorted(state.get("bundles", set())),
        "steam": sorted(state.get("steam", set())),
    }
    path.write_text(json.dumps(serializable, indent=2), encoding="utf-8")
