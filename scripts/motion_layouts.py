#!/usr/bin/env python3
"""可选动线与版式增强库：校验数据 + 组装提示词块。"""
from __future__ import annotations

import re
from typing import Any

OPTION_FIELDS = ("id", "name", "feel", "when_to_use", "visual", "prompt", "avoid")
_ID_RE = re.compile(r"M-\d{2,}")
_MODES = ("auto", "none")


def validate_library(lib: Any) -> list[str]:
    """返回问题列表；空列表表示这份动线库可以使用。"""
    errors: list[str] = []
    if not isinstance(lib, dict):
        return ["motion_layouts 缺失或不是对象"]

    for key in ("title", "selection_rule"):
        value = lib.get(key)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"motion_layouts.{key} 必须是非空字符串")

    boundaries = lib.get("boundaries")
    if not isinstance(boundaries, list) or not boundaries or not all(
        isinstance(x, str) and x.strip() for x in boundaries
    ):
        errors.append("motion_layouts.boundaries 必须是非空字符串列表")

    ext = lib.get("extension_standard")
    if not isinstance(ext, dict):
        errors.append("motion_layouts.extension_standard 缺失")
    else:
        for key in ("summary", "prompt_rule"):
            value = ext.get(key)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"extension_standard.{key} 必须是非空字符串")
        for key in ("fields", "rules"):
            value = ext.get(key)
            if not isinstance(value, list) or not value or not all(
                isinstance(x, str) and x.strip() for x in value
            ):
                errors.append(f"extension_standard.{key} 必须是非空字符串列表")

    options = lib.get("options")
    if not isinstance(options, list) or not options:
        errors.append("motion_layouts.options 必须是非空列表")
        return errors

    seen: set[str] = set()
    for i, opt in enumerate(options):
        if not isinstance(opt, dict):
            errors.append(f"options[{i}] 不是对象")
            continue
        for key in OPTION_FIELDS:
            value = opt.get(key)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"options[{i}].{key} 必须是非空字符串")
        oid = opt.get("id", "")
        if isinstance(oid, str):
            if not _ID_RE.fullmatch(oid):
                errors.append(f"options[{i}].id 格式应为 M-01 这类编号，实际 {oid!r}")
            if oid in seen:
                errors.append(f"方案 id 重复：{oid}")
            seen.add(oid)
    return errors


def option_ids(lib: dict) -> list[str]:
    return [
        o["id"] for o in lib.get("options", [])
        if isinstance(o, dict) and isinstance(o.get("id"), str)
    ]


def next_option_id(lib: dict) -> str:
    nums = []
    for oid in option_ids(lib):
        m = re.fullmatch(r"M-(\d+)", oid)
        if m:
            nums.append(int(m.group(1)))
    return f"M-{(max(nums) if nums else 0) + 1:02d}"


def get_option(lib: dict, oid: str) -> dict:
    key = str(oid).strip().upper()
    for opt in lib.get("options", []):
        if isinstance(opt, dict) and str(opt.get("id", "")).upper() == key:
            return opt
    raise ValueError(
        f"未知动线方案 id：{oid}。可选：" + "、".join(option_ids(lib)) + "；也可用 auto 或 none。"
    )


def _bullets(items: list[str]) -> str:
    return "\n".join(f"- {x.strip()}" for x in items)


def render_prompt_block(lib: dict, mode: str = "auto") -> str:
    """把动线库渲染成 prompt.md 里的一个要求块。

    mode:
      auto —— 列出全部方案，由模型按主题气质最多选 1 种；可不用，也可按扩展标准自创 1 种。
      none —— 本次不额外添加任何可选动线或版式增强。
      M-xx —— 用户已明确选定该方案，只使用这一种。
    """
    errors = validate_library(lib)
    if errors:
        raise ValueError("motion_layouts 数据无效：" + "；".join(errors))

    mode = str(mode or "auto").strip()
    title = lib["title"].strip()

    if mode.lower() == "none":
        return "\n".join([
            f"【{title}｜本次不使用】",
            "本次不额外添加任何可选动线或版式增强：不画背景曲线波浪、折线节点连接线、S 型渐变曲线轨道、曲线光带或节点连线；卡片与内容按参考页原有排布逻辑呈现，不做阶梯错落。保持画面干净、留白充足、文字安全。",
        ])

    boundaries = _bullets(lib["boundaries"])

    if mode.lower() == "auto":
        ext = lib["extension_standard"]
        lines = [
            f"【{title}】",
            "（可选加分项，不是必选项）",
            lib["selection_rule"].strip(),
            "",
            "可选方案（同一张图最多选用 1 种，不叠加）：",
        ]
        for opt in lib["options"]:
            lines.append(
                f"- {opt['id']}｜{opt['name']}（{opt['feel']}）：{opt['prompt'].strip()}"
            )
        lines += [
            "",
            "【通用边界｜必须逐条满足】",
            boundaries,
            "",
            "【扩展标准｜可按同一标准自创更多类型】",
            "内置三种只是起点。你也可以按同一标准自创更多类型的动线或版式增强，但必须同时满足下面的规则：",
            ext["prompt_rule"].strip(),
        ]
        return "\n".join(lines)

    opt = get_option(lib, mode)
    lines = [
        f"【{title}｜已选定 {opt['id']}】",
        "本次只使用下面这一种方案，不得改用或叠加其他方案；若与文字安全冲突，整体放弃动线、保文字。",
        f"{opt['id']}｜{opt['name']}（{opt['feel']}）：{opt['prompt'].strip()}",
        f"选用场景：{opt['when_to_use'].strip()}",
        f"注意：{opt['avoid'].strip()}",
        "",
        "【通用边界｜必须逐条满足】",
        boundaries,
    ]
    return "\n".join(lines)
