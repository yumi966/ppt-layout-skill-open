#!/usr/bin/env python3
"""Shared helpers for the open ppt-layout-skill."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(
    os.environ.get("PPT_LAYOUT_OPEN_ROOT") or Path(__file__).resolve().parent.parent
).resolve()
DATA_DIR = ROOT / "data"
LAYOUTS_DIR = DATA_DIR / "layouts"
TEMPLATES_PATH = DATA_DIR / "prompt_templates.json"
STYLES_PATH = DATA_DIR / "styles.json"


def load_json(path: Path | str) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_templates() -> dict[str, Any]:
    return load_json(TEMPLATES_PATH)


def load_styles() -> dict[str, Any]:
    return load_json(STYLES_PATH)


def load_layouts() -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for path in sorted(LAYOUTS_DIR.glob("L-*.json")):
        layout = load_json(path)
        layout["_path"] = str(path)
        items.append(layout)
    return items


def get_layout(layout_id: str) -> dict[str, Any]:
    layouts = load_layouts()
    for layout in layouts:
        if layout.get("id") == layout_id:
            return layout
    ids = "、".join(str(x.get("id")) for x in layouts)
    raise KeyError(f"未知版式 id：{layout_id}。可选：{ids}")


def get_style(style_id: str) -> dict[str, Any]:
    styles = load_styles()
    for preset in styles.get("presets", []):
        if preset.get("id") == style_id:
            return preset
    ids = "、".join(str(x.get("id")) for x in styles.get("presets", []))
    raise KeyError(f"未知风格卡 id：{style_id}。可选：{ids}")


def skeleton_path(layout: dict[str, Any]) -> Path:
    rel = layout.get("skeleton", "")
    p = Path(rel)
    if p.is_absolute():
        raise ValueError(f"版式 {layout.get('id')} 的 skeleton 不允许绝对路径：{rel}")
    path = (ROOT / p).resolve()
    try:
        path.relative_to(ROOT)
    except ValueError:
        raise ValueError(f"版式 {layout.get('id')} 的 skeleton 越出仓库：{rel}")
    return path


def source_label(layout: dict[str, Any]) -> str:
    return f"{layout['id']}｜{layout['family']}（{layout['kind']}）"


def write_json_atomic(path: Path | str, value: Any) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            json.dump(value, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
