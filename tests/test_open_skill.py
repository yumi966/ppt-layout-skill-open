from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))


def run_script(name: str, *args: str, env_root: Path | None = None, input_text: str | None = None):
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    if env_root is not None:
        env["PPT_LAYOUT_OPEN_ROOT"] = str(env_root)
    return subprocess.run(
        [sys.executable, "-X", "utf8", str(SCRIPTS / name), *args],
        cwd=str(ROOT), env=env, capture_output=True, text=True, encoding="utf-8",
        input=input_text,
    )


class LayoutDataTests(unittest.TestCase):
    def test_validate_layouts(self):
        r = run_script("validate_layouts.py", "--json")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        data = json.loads(r.stdout)
        self.assertTrue(data["ok"])
        self.assertEqual(data["layouts"], 3)
        self.assertEqual(data["layout_ids"], ["L-01", "L-02", "L-03"])
        self.assertEqual(data["skeletons"], 4)
        self.assertEqual(data["styles"], 3)
        self.assertEqual(data["templates_version"], 5)

    def test_search_and_preview(self):
        r = run_script("search_layouts.py", "--kind", "流程图", "--query", "四步 横向", "--limit", "3", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        d = json.loads(r.stdout)
        self.assertGreaterEqual(d["count"], 1)
        self.assertEqual(d["results"][0]["id"], "L-01")

        r = run_script("search_layouts.py", "--kind", "时间轴", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["results"][0]["id"], "L-02")

        r = run_script("preview_layout.py", "--id", "L-01", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        p = json.loads(r.stdout)["previews"][0]
        self.assertEqual(p["id"], "L-01")
        self.assertTrue(Path(p["skeleton_abs"]).is_file())
        self.assertIn("L-01", p["markdown_image"])
        self.assertIn("L-01", p["source_label"])

    def test_kinds_and_unknown(self):
        r = run_script("search_layouts.py", "--list-kinds", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        kinds = json.loads(r.stdout)
        self.assertIn("流程图", kinds)
        self.assertIn("时间轴", kinds)
        self.assertIn("对比", kinds)
        r = run_script("preview_layout.py", "--id", "L-99")
        self.assertEqual(r.returncode, 2)
        self.assertIn("未知版式", r.stderr)

    def test_l01_skeleton_is_v2(self):
        layout = json.loads((ROOT / "data" / "layouts" / "L-01.json").read_text(encoding="utf-8"))
        self.assertEqual(layout.get("skeleton_version"), 2)
        self.assertTrue((ROOT / layout["v1_archive"]).is_file())
        facts = " ".join(layout["verification"]["facts"])
        self.assertIn("58.2%", facts)
        self.assertIn("骨架 v2", facts)


class PromptRuleTests(unittest.TestCase):
    def test_v5_rules_include_design_gate_and_chinese_linebreak(self):
        t = json.loads((ROOT / "data" / "prompt_templates.json").read_text(encoding="utf-8"))
        self.assertEqual(t["version"], 5)
        c = t["common"]
        for key in ["design_language", "chinese_linebreak", "skeleton_reference_rules"]:
            self.assertTrue(c.get(key), key)
        text = json.dumps(t, ensure_ascii=False)
        for phrase in ["60–72%", "大色块", "不拆词", "视觉复核", "白底素卡", "M-01", "S 型渐变曲线轨道", "阶梯错落与曲线光带"]:
            self.assertIn(phrase, text)
        gate = t["design_gate"]["items"]
        self.assertEqual(len(gate), 9)
        self.assertTrue(all(x.startswith("DG-") for x in gate))
        self.assertEqual([o["id"] for o in t["motion_layouts"]["options"]], ["M-01", "M-02", "M-03"])

    def test_styles_have_design_language_and_contrast(self):
        s = json.loads((ROOT / "data" / "styles.json").read_text(encoding="utf-8"))
        self.assertEqual([x["id"] for x in s["presets"]], ["C", "B", "A"])
        self.assertEqual(s["default"], "C")
        for p in s["presets"]:
            self.assertIn("标题带", p["design_language"])
            self.assertIn("不做小字", p["accent_rule"])
            self.assertTrue(p["contrast"]["text_on_background"].endswith(":1"))


class PrepareTests(unittest.TestCase):
    _brief = (
        "标题：测试标题\n\n"
        "01｜检索候选\n按图型与关键词检索版式索引，仅筛选可用模板页，输出候选页记录。\n\n"
        "02｜预览确认\n将参考页渲染为预览图，标注文件名与页码，经人工确认后才继续。\n\n"
        "03｜组装提示词\n读取真实文案与模板规则，生成提示词、参考图和结构化请求文件。\n\n"
        "04｜生图验收\n交给支持参考图的图像模型生成成品图，记录结果并完成视觉验收。\n"
    )

    def test_prepare_refuses_without_confirmation(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            brief = td / "brief.md"
            brief.write_text(self._brief, encoding="utf-8")
            r = run_script("prepare_generation.py", "--id", "L-01", "--brief", str(brief), "--out-dir", str(td / "runs"))
            self.assertEqual(r.returncode, 2)
            self.assertIn("拒绝执行", r.stderr)
            self.assertFalse((td / "runs").exists())

    def test_prepare_builds_prompt_and_records_result(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            brief = td / "brief.md"
            brief.write_text(self._brief, encoding="utf-8")
            r = run_script(
                "prepare_generation.py", "--id", "L-01", "--brief", str(brief), "--confirmed",
                "--out-dir", str(td / "runs"), "--json",
            )
            self.assertEqual(r.returncode, 0, r.stderr)
            req = json.loads(r.stdout)
            self.assertEqual(req["options"]["style"], "C")
            self.assertEqual(req["options"]["motion"], "auto")
            prompt = req["prompt"]
            for phrase in [
                "【版式骨架｜L-01 横向四步等宽卡片流（流程图）】",
                "【设计自检", "DG-01", "DG-09", "中文断行", "不得出现",
                "C 靛蓝珊瑚", "#25214F", "#F07868",
                "M-01｜背景曲线波浪与折线节点", "M-02｜S 型渐变曲线轨道", "M-03｜阶梯错落与曲线光带",
                "测试标题", "按图型与关键词检索版式索引",
            ]:
                self.assertIn(phrase, prompt, phrase)
            self.assertTrue(Path(req["reference"]["copied_to"]).is_file())
            self.assertTrue(Path(req["prompt_file"]).is_file())
            self.assertEqual(req["output"]["status"], "pending")

            from PIL import Image
            out_path = Path(req["output"]["file"])
            Image.new("RGB", (1920, 1080), "white").save(out_path)
            r2 = run_script("record_result.py", "--run-dir", req["run_dir"], "--file", str(out_path), "--model", "test-model")
            self.assertEqual(r2.returncode, 0, r2.stderr)
            req2 = json.loads((Path(req["run_dir"]) / "request.json").read_text(encoding="utf-8"))
            self.assertEqual(req2["output"]["status"], "generated")
            self.assertEqual(req2["result"]["width"], 1920)
            self.assertEqual(req2["result"]["model"], "test-model")
            self.assertTrue((Path(req["run_dir"]) / "result.json").is_file())

    def test_motion_and_style_modes(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            brief = td / "brief.md"
            brief.write_text(self._brief, encoding="utf-8")
            base = ["prepare_generation.py", "--id", "L-01", "--brief", str(brief), "--confirmed"]

            r = run_script(*base, "--motion", "M-02", "--out-dir", str(td / "m02"), "--json")
            self.assertEqual(r.returncode, 0, r.stderr)
            req = json.loads(r.stdout)
            self.assertIn("已选定 M-02", req["prompt"])
            self.assertIn("S 型渐变曲线轨道", req["prompt"])
            self.assertNotIn("M-01｜", req["prompt"])
            self.assertNotIn("M-03｜", req["prompt"])

            r = run_script(*base, "--motion", "none", "--out-dir", str(td / "none"), "--json")
            self.assertEqual(r.returncode, 0, r.stderr)
            req = json.loads(r.stdout)
            self.assertIn("本次不使用", req["prompt"])
            self.assertNotIn("M-01｜", req["prompt"])

            r = run_script(*base, "--style", "B", "--motion", "auto", "--out-dir", str(td / "b"), "--json")
            self.assertEqual(r.returncode, 0, r.stderr)
            req = json.loads(r.stdout)
            self.assertEqual(req["options"]["style"], "B")
            self.assertIn("B 墨绿暖橙", req["prompt"])
            self.assertIn("#173F35", req["prompt"])

            r = run_script(*base, "--motion", "M-99", "--out-dir", str(td / "bad"))
            self.assertEqual(r.returncode, 2)
            self.assertIn("未知动线方案", r.stderr)

            r = run_script(*base, "--style", "Z", "--out-dir", str(td / "bad2"))
            self.assertEqual(r.returncode, 2)
            self.assertIn("未知风格卡", r.stderr)


if __name__ == "__main__":
    unittest.main()
