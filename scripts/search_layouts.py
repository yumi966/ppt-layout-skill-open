#!/usr/bin/env python3
"""Search original layout skeletons by kind and keywords."""
from __future__ import annotations

import argparse
import json
import sys

from common import load_layouts, source_label


def score_layout(layout: dict, terms: list[str]) -> int:
    blob = " ".join([
        str(layout.get("kind", "")),
        str(layout.get("family", "")),
        " ".join(layout.get("fit") or []),
        " ".join(layout.get("avoid") or []),
    ]).lower()
    return sum(1 for t in terms if t and t.lower() in blob)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kind", help="图型，如 流程图 / 时间轴 / 对比")
    parser.add_argument("--query", default="", help="空格分隔的关键词，如 '四步 横向'")
    parser.add_argument("--limit", type=int, default=3)
    parser.add_argument("--list-kinds", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    layouts = load_layouts()
    if args.list_kinds:
        kinds = sorted({l.get("kind", "") for l in layouts if l.get("kind")})
        if args.json:
            print(json.dumps(kinds, ensure_ascii=False))
        else:
            print("\n".join(kinds))
        return 0

    terms = [t for t in (args.query or "").split() if t]
    scored: list[tuple[int, dict]] = []
    for layout in layouts:
        if args.kind and layout.get("kind") != args.kind:
            continue
        score = score_layout(layout, terms) if terms else 0
        if terms and score == 0:
            continue
        scored.append((score, layout))
    scored.sort(key=lambda x: (-x[0], x[1].get("id", "")))
    items = []
    for score, layout in scored[: max(0, args.limit)]:
        items.append({
            "id": layout.get("id"),
            "kind": layout.get("kind"),
            "family": layout.get("family"),
            "fit": layout.get("fit", []),
            "avoid": layout.get("avoid", []),
            "skeleton": layout.get("skeleton"),
            "motion_candidates": layout.get("motion_candidates", []),
            "score": score,
            "source_label": source_label(layout),
        })
    result = {"count": len(items), "results": items}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif items:
        for item in items:
            print(f"{item['id']}｜{item['family']}｜{item['kind']}｜skeleton={item['skeleton']}")
    else:
        print("没有匹配的版式；请放宽 --kind / --query，或补充原创版式。")
    return 0 if items else 1


if __name__ == "__main__":
    sys.exit(main())
