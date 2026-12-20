#!/usr/bin/env python3
"""Record a generated image for a prepared request (size, model, note)."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

from common import write_json_atomic


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", required=True, help="prepare_generation.py 生成的运行目录")
    parser.add_argument("--file", required=True, help="生成的图片路径（相对路径先按当前目录、再按运行目录解析）")
    parser.add_argument("--model", default="unknown", help="生图模型/工具名")
    parser.add_argument("--note", default="")
    args = parser.parse_args(argv)

    run_dir = Path(args.run_dir).expanduser().resolve()
    req_path = run_dir / "request.json"
    if not req_path.is_file():
        print(f"找不到 request.json：{req_path}", file=sys.stderr)
        return 2
    request = json.loads(req_path.read_text(encoding="utf-8"))
    src = Path(args.file).expanduser()
    if not src.is_absolute():
        cand = Path.cwd() / src
        src = cand if cand.is_file() else run_dir / src
    if not src.is_file():
        print(f"生成的图片不存在：{src}", file=sys.stderr)
        return 2
    try:
        from PIL import Image
        with Image.open(src) as im:
            width, height = im.size
            im.verify()
    except Exception as exc:  # noqa: BLE001
        print(f"无法读取生成图片：{exc}", file=sys.stderr)
        return 2

    out_path = Path(request["output"]["file"])
    if src.resolve() != out_path.resolve():
        out_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, out_path)

    request["output"]["status"] = "generated"
    request["output"]["file"] = str(out_path)
    result = {
        "recorded_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "file": str(out_path),
        "width": width,
        "height": height,
        "model": args.model,
        "note": args.note,
    }
    request["result"] = result
    write_json_atomic(req_path, request)
    write_json_atomic(run_dir / "result.json", result)
    print(f"已记录生成结果：{out_path}（{width}×{height}，模型 {args.model}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
