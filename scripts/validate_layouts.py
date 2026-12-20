#!/usr/bin/env python3
"""Validate layouts, skeletons, style presets and prompt rules."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from common import (
    LAYOUTS_DIR, ROOT, STYLES_PATH, TEMPLATES_PATH, load_json, skeleton_path,
)
from motion_layouts import validate_library

REQUIRED_COMMON = (
    "role", "skeleton_reference_rules", "design_quality", "design_language",
    "semantic_icons", "gradient_color", "image_text_balance", "typography",
    "chinese_linebreak", "text_safety", "annotation_ban", "negative",
)
REQUIRED_LAYOUT = (
    "schema_version", "id", "kind", "family", "status", "source", "canvas",
    "reading_order", "skeleton", "skeleton_prompt", "zones", "fit", "avoid",
)
HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
ID_RE = re.compile(r"^L-\d{2,}$")


def _validate_templates(templates: dict) -> list[str]:
    errors: list[str] = []
    if templates.get("version", 0) < 5:
        errors.append("prompt_templates.json version 必须 >= 5")
    common = templates.get("common") or {}
    for key in REQUIRED_COMMON:
        value = common.get(key)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"prompt_templates.common.{key} 缺失或为空")
    for err in validate_library(templates.get("motion_layouts")):
        errors.append(f"motion_layouts: {err}")
    gate = templates.get("design_gate") or {}
    items = gate.get("items")
    if not isinstance(items, list) or len(items) < 8:
        errors.append("design_gate.items 至少需要 8 条")
    else:
        for i, item in enumerate(items):
            if not isinstance(item, str) or not item.startswith("DG-"):
                errors.append(f"design_gate.items[{i}] 应以 DG- 开头")
    return errors


def _validate_styles(styles: dict) -> list[str]:
    errors: list[str] = []
    presets = styles.get("presets")
    if not isinstance(presets, list) or not presets:
        return ["styles.json presets 必须是非空列表"]
    ids: set[str] = set()
    for i, preset in enumerate(presets):
        if not isinstance(preset, dict):
            errors.append(f"styles[{i}] 不是对象")
            continue
        pid = preset.get("id")
        if not isinstance(pid, str) or not pid:
            errors.append(f"styles[{i}].id 缺失")
        elif pid in ids:
            errors.append(f"风格卡 id 重复：{pid}")
        ids.add(pid)
        for key in ("name", "mood", "design_language", "accent_rule"):
            if not isinstance(preset.get(key), str) or not preset[key].strip():
                errors.append(f"风格卡 {pid}: {key} 缺失或为空")
        colors = preset.get("colors") or {}
        for key in ("main", "accent", "background", "surface", "text"):
            if not HEX_RE.fullmatch(str(colors.get(key, ""))):
                errors.append(f"风格卡 {pid}: colors.{key} 不是 #RRGGBB")
    if styles.get("default") not in ids:
        errors.append(f"styles.default={styles.get('default')!r} 不在 presets 中")
    return errors


def _validate_layout(layout: dict, index: int) -> list[str]:
    errors: list[str] = []
    lid = layout.get("id", f"#{index}")
    for key in REQUIRED_LAYOUT:
        if key not in layout:
            errors.append(f"{lid}: 缺少字段 {key}")
    if not isinstance(lid, str) or not ID_RE.fullmatch(lid):
        errors.append(f"layout id 格式应为 L-01 这类编号，实际 {lid!r}")
    if not isinstance(layout.get("zones"), list) or not layout["zones"]:
        errors.append(f"{lid}: zones 必须是非空列表")
    else:
        for i, zone in enumerate(layout["zones"]):
            if not isinstance(zone, dict) or not zone.get("id") or not zone.get("role"):
                errors.append(f"{lid}: zones[{i}] 缺少 id/role")
    for key in ("fit", "avoid"):
        if not isinstance(layout.get(key), list) or not layout[key]:
            errors.append(f"{lid}: {key} 必须是非空列表")
    source = layout.get("source") or {}
    if source.get("canva_used_as_input") is not False:
        errors.append(f"{lid}: source.canva_used_as_input 必须明确为 false")
    try:
        sk = skeleton_path(layout)
        if not sk.is_file():
            errors.append(f"{lid}: 骨架图不存在 {layout.get('skeleton')}")
        else:
            try:
                from PIL import Image
                with Image.open(sk) as im:
                    if im.width < 800 or im.height < 450:
                        errors.append(f"{lid}: 骨架图分辨率过小 {im.size}")
                    im.verify()
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{lid}: 骨架图无法读取 {exc}")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"{lid}: {exc}")
    prompt_rel = layout.get("skeleton_prompt")
    if isinstance(prompt_rel, str) and prompt_rel:
        if not (ROOT / prompt_rel).is_file():
            errors.append(f"{lid}: skeleton_prompt 不存在 {prompt_rel}")
    for alt in layout.get("alternate_skeletons") or []:
        if not (ROOT / alt).is_file():
            errors.append(f"{lid}: alternate_skeleton 不存在 {alt}")
    return errors


def validate_all() -> tuple[list[str], dict]:
    errors: list[str] = []
    try:
        templates = load_json(TEMPLATES_PATH)
    except Exception as exc:  # noqa: BLE001
        return [f"无法读取 prompt_templates.json：{exc}"], {}
    errors += _validate_templates(templates)
    try:
        styles = load_json(STYLES_PATH)
        errors += _validate_styles(styles)
    except Exception as exc:  # noqa: BLE001
        errors.append(f"无法读取 styles.json：{exc}")
        styles = {}

    layouts: list[dict] = []
    seen: set[str] = set()
    for path in sorted(LAYOUTS_DIR.glob("L-*.json")):
        try:
            layout = load_json(path)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{path.name}: JSON 解析失败 {exc}")
            continue
        lid = layout.get("id")
        if isinstance(lid, str):
            if lid in seen:
                errors.append(f"layout id 重复：{lid}")
            seen.add(lid)
        errors += _validate_layout(layout, len(layouts))
        layouts.append(layout)
    if not layouts:
        errors.append("data/layouts 下没有任何 L-*.json")
    summary = {
        "ok": not errors,
        "layouts": len(layouts),
        "layout_ids": [x.get("id") for x in layouts],
        "skeletons": len(list((ROOT / "assets" / "skeletons").rglob("*.png"))),
        "styles": len(styles.get("presets", [])) if isinstance(styles, dict) else 0,
        "templates_version": templates.get("version"),
        "errors": errors,
    }
    return errors, summary


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    errors, summary = validate_all()
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(
            ("OK" if not errors else "FAILED")
            + f" — layouts={summary.get('layouts', 0)} skeletons={summary.get('skeletons', 0)} "
            + f"styles={summary.get('styles', 0)} templates=v{summary.get('templates_version')}"
        )
        for err in errors:
            print("ERROR:", err)
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
