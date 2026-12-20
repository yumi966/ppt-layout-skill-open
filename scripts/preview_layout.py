#!/usr/bin/env python3
"""Print a preview of one or more original layout skeletons."""
from __future__ import annotations

import argparse
import json
import sys

from common import get_layout, skeleton_path, source_label


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--id", action="append", required=True, help="版式 id，可重复，如 --id L-01 --id L-02")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    previews = []
    for layout_id in args.id:
        try:
            layout = get_layout(layout_id)
            path = skeleton_path(layout)
        except (KeyError, ValueError) as exc:
            print(str(exc), file=sys.stderr)
            return 2
        if not path.is_file():
            print(f"骨架图不存在：{path}", file=sys.stderr)
            return 2
        label = source_label(layout)
        previews.append({
            "id": layout["id"],
            "kind": layout.get("kind"),
            "family": layout.get("family"),
            "source_label": label,
            "skeleton": layout.get("skeleton"),
            "skeleton_abs": str(path),
            "markdown_image": f"![{label}](<{path}>)",
            "fit": layout.get("fit", []),
            "avoid": layout.get("avoid", []),
            "motion_candidates": layout.get("motion_candidates", []),
        })

    if args.json:
        print(json.dumps({"previews": previews}, ensure_ascii=False, indent=2))
    else:
        for p in previews:
            print(p["markdown_image"])
            print(f"id: {p['id']}｜{p['kind']}｜{p['family']}｜适配：{'、'.join(p['fit'])}")
            if p["avoid"]:
                print(f"不适合：{'、'.join(p['avoid'])}")
            print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
