#!/usr/bin/env python3
"""After explicit user confirmation, build prompt + request from a layout and its skeleton."""
from __future__ import annotations

import argparse
import json
import math
import shutil
import sys
import uuid
from datetime import datetime
from pathlib import Path

from common import (
    get_layout, get_style, load_styles, load_templates, skeleton_path, source_label,
    write_json_atomic,
)
from motion_layouts import render_prompt_block

ZONE_LABELS = {
    "role": "角色",
    "position": "位置",
    "count": "数量",
    "arrangement": "排布",
    "slot_layout": "槽位",
    "connectors": "连接",
    "nodes": "节点数",
    "node_spacing": "节点间距",
    "node_labels": "节点编号",
    "labels": "栏标签",
    "items_per_column": "每栏要点数",
    "item_layout": "要点结构",
    "alignment": "对齐",
    "width_share": "宽度占比",
    "design_requirement": "设计要求",
}


def _aspect_from_size(width: int, height: int) -> str:
    g = math.gcd(width, height)
    return f"{width // g}:{height // g}"


def _zone_lines(zone: dict) -> list[str]:
    lines = []
    for key, value in zone.items():
        if key == "id":
            continue
        label = ZONE_LABELS.get(key, key)
        if isinstance(value, list):
            value = "、".join(str(x) for x in value)
        elif isinstance(value, dict):
            value = json.dumps(value, ensure_ascii=False)
        lines.append(f"  - {label}：{value}")
    return lines


def build_prompt(layout, templates, brief, style, motion, aspect, width, height, extra="") -> str:
    c = templates["common"]
    gate = templates.get("design_gate") or {}
    lines = [
        c["role"].strip(),
        "",
        "【骨架参考图使用规则】",
        c["skeleton_reference_rules"].strip(),
        "",
        f"【版式骨架｜{layout['id']} {layout['family']}（{layout['kind']}）】",
        f"阅读顺序：{layout.get('reading_order', '')}；画幅基准：{layout['canvas'].get('aspect_ratio', '')}，"
        f"安全边距：{layout['canvas'].get('safe_margin', '')}。",
        "结构化版式描述（唯一结构依据）：",
    ]
    for zone in layout["zones"]:
        lines.append(f"- {zone['id']}：")
        lines.extend(_zone_lines(zone))
    lines += [
        "",
        "【用户文案｜必须逐字准确使用，不得编造】",
        brief.strip(),
        "",
        "只使用以上文案中的事实、数字、日期和名称；用户没有提供的事实、数字或单位不得自行编造。",
        "",
        f"【风格卡｜{style['id']} {style['name']}（{style['mood']}）】",
        f"配色：主色 {style['colors']['main']}；强调色 {style['colors']['accent']}；背景 {style['colors']['background']}；"
        f"卡片/面板底色 {style['colors']['surface']}；文字 {style['colors']['text']}。",
        f"对比度参考：主文字/底 {style.get('contrast', {}).get('text_on_background', '')}；"
        f"强调色/底 {style.get('contrast', {}).get('accent_on_background', '')}。",
        style["design_language"].strip(),
        style["accent_rule"].strip(),
        "",
        "【质感、层次与设计感】",
        c["design_quality"].strip(),
        c["design_language"].strip(),
        "",
        f"【{gate.get('title', '设计自检（生成时必须满足）')}】",
    ]
    lines += [f"- {item}" for item in gate.get("items", [])]
    lines += [
        "",
        "【语义联动图标】",
        c["semantic_icons"].strip(),
        "",
        render_prompt_block(templates["motion_layouts"], motion),
        "",
        "【渐变与配色】",
        c["gradient_color"].strip(),
        "",
        "【图文配比与留白】",
        c["image_text_balance"].strip(),
        "",
        "【字体与字号】",
        c["typography"].strip(),
        "",
        "【中文断行】",
        c["chinese_linebreak"].strip(),
        "",
        "【文字安全与防遮挡】",
        c["text_safety"].strip(),
        "",
        "【禁止附加小字】",
        c["annotation_ban"].strip(),
    ]
    if extra and extra.strip():
        lines += ["", "【用户补充要求（优先于默认风格）】", extra.strip()]
    lines += [
        "",
        "【负向约束】",
        "不得出现：" + c["negative"] + "。",
        "",
        "【输出规格】",
        f"最终生成一张完整的中文成品信息图，画幅 {aspect}，目标分辨率 {width}×{height} 像素，"
        "四周保留至少 5% 安全边距。只输出图片，不附加图外解释。",
    ]
    return "\n".join(lines).strip() + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--id", required=True, help="用户已确认的版式 id，如 L-01")
    parser.add_argument("--brief", required=True, help="用户真实文案文件（UTF-8）；传 - 从 stdin 读")
    parser.add_argument("--confirmed", action="store_true", help="用户已看过骨架预览并明确确认版式后才能传")
    parser.add_argument("--style", help="风格卡 id：C 靛蓝珊瑚 / B 墨绿暖橙 / A 科技青蓝；不传用默认 C")
    parser.add_argument("--motion", default="auto", help="可选动线：auto（默认）/ none / M-01 / M-02 / M-03 等")
    parser.add_argument("--aspect", help="画幅，如 16:9、4:3、1:1；不传按宽高推算")
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--extra", default="", help="其他补充要求")
    parser.add_argument("--out-dir", help="输出目录；默认 ./outputs/layout_runs/<时间>-<id>")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    if not args.confirmed:
        print("拒绝执行：必须先把骨架预览和版式 id 交给用户，得到明确确认后，才能加 --confirmed 继续。", file=sys.stderr)
        return 2
    if args.width <= 0 or args.height <= 0:
        print("宽高必须为正整数", file=sys.stderr)
        return 2

    try:
        templates = load_templates()
        styles = load_styles()
        style_id = (args.style or styles.get("default") or "C").strip().upper()
        style = get_style(style_id)
        layout = get_layout(args.id.strip())
        sk = skeleton_path(layout)
    except (KeyError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    if not sk.is_file():
        print(f"骨架图不存在：{sk}", file=sys.stderr)
        return 2

    if args.brief == "-":
        brief = sys.stdin.read()
    else:
        try:
            brief = Path(args.brief).read_text(encoding="utf-8")
        except OSError as exc:
            print(f"读取文案失败：{exc}", file=sys.stderr)
            return 2
    if not brief.strip():
        print("文案为空，先向用户确认内容再继续。", file=sys.stderr)
        return 2

    width, height = args.width, args.height
    aspect = args.aspect or _aspect_from_size(width, height)
    motion_mode = (args.motion or "auto").strip()
    if motion_mode.lower() in ("auto", "none"):
        motion_mode = motion_mode.lower()
    else:
        motion_mode = motion_mode.upper()

    try:
        prompt = build_prompt(
            layout, templates, brief, style, motion_mode, aspect, width, height, args.extra
        )
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    now = datetime.now().astimezone()
    stamp = now.strftime("%Y%m%d-%H%M%S")
    run_id = f"{stamp}-{layout['id']}-{uuid.uuid4().hex[:6]}"
    out_root = Path(args.out_dir).expanduser() if args.out_dir else (Path.cwd() / "outputs" / "layout_runs")
    run_dir = (out_root / run_id).resolve()
    run_dir.mkdir(parents=True, exist_ok=True)

    (run_dir / "prompt.md").write_text(prompt, encoding="utf-8")
    (run_dir / "brief.md").write_text(brief, encoding="utf-8")
    ref_copy = run_dir / "reference_skeleton.png"
    shutil.copyfile(sk, ref_copy)

    request = {
        "schema_version": 1,
        "request_id": run_id,
        "created_at": now.isoformat(timespec="seconds"),
        "confirmed_by_user": True,
        "layout": {
            "id": layout["id"],
            "kind": layout.get("kind"),
            "family": layout.get("family"),
            "reading_order": layout.get("reading_order"),
            "skeleton": layout.get("skeleton"),
            "skeleton_prompt": layout.get("skeleton_prompt"),
            "source": layout.get("source"),
            "zones": layout.get("zones"),
            "source_label": source_label(layout),
        },
        "reference": {"skeleton": str(sk), "copied_to": str(ref_copy)},
        "options": {
            "style": style["id"], "style_name": style["name"], "motion": motion_mode,
            "aspect": aspect, "width": width, "height": height, "extra": args.extra,
        },
        "prompt_file": str((run_dir / "prompt.md").resolve()),
        "prompt": prompt,
        "output": {
            "aspect_ratio": aspect, "width": width, "height": height,
            "file": str((run_dir / "output.png").resolve()), "status": "pending",
        },
        "provider": "any image-generation model or tool that accepts a text prompt and a reference image",
        "run_dir": str(run_dir),
    }
    write_json_atomic(run_dir / "request.json", request)

    if args.json:
        print(json.dumps(request, ensure_ascii=False, indent=2))
    else:
        print(f"已生成生图请求：{run_dir}")
        print("prompt.md   最终提示词")
        print("brief.md    用户文案")
        print("reference_skeleton.png  已确认版式的原创骨架")
        print("request.json 结构化请求与输出路径")
        print(f"目标输出：{width}×{height}，画幅 {aspect}，风格卡 {style['id']} {style['name']}，动线 {motion_mode}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
