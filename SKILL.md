---
name: ppt-layout-skill-open
description: 从原创的结构化版式与极简骨架中检索候选，展示骨架预览并等待用户确认后，组装带具体设计质量要求的中文信息图提示词，交给任意支持参考图的图像模型生成，并按设计自检验收。适用于流程图、时间轴、对比等 PPT 结构页。
whenToUse: 用户要生成信息图、PPT 结构页或视觉版式，或者要按版式骨架找参考、生成中文信息图提示词、扩展原创版式时使用。
---

# PPT 版式素材库（开放版）

本 Skill 不内置生图模型；它负责**找版式 → 展示骨架预览 → 等确认 → 组装提示词与请求 → 验收**。  
依赖见 `requirements.txt`（Pillow）。首次使用先 `python -m pip install -r requirements.txt`。

## 硬规则

1. **版式 id 与骨架必须来自本仓库。** 使用 `data/layouts/*.json` 与 `assets/skeletons/`；开始前 `python scripts/validate_layouts.py` 必须输出 `OK`。
2. **先给用户看骨架预览，再等确认。** 用 `preview_layout.py` 展示 2–3 个候选的 `markdown_image`，写明 id、类型、family、适配/不适合。得到用户明确选择后，才能加 `--confirmed`。
3. **不编造事实。** 标题、数字、日期、单位必须来自用户文案；用户没提供的不要补。
4. **只做带中文文字的成品信息图。** 图内不加脚注、小字说明、数据来源、水印、logo；出处写在图外。
5. **必须用图像模型生成，不用代码拼版式。** 图像模型需能接收“文本提示 + 参考图”。不能用 PIL/SVG/HTML 代码渲染冒充成品。
6. **默认 16:9、1920×1080。** 可调 `--aspect / --width / --height`。
7. **骨架只是结构锚点。** 它不是配色/风格参考；必须配合风格卡（默认 C）与 `design_gate` 使用，绝不能输出灰模或白底素卡。
8. **设计自检 DG-01…DG-09 是验收硬条件。** 只看结构对齐或 OCR 通过不算通过；必须实际看生成图（有视觉能力的模型或用户复核）。像灰模填色、白底素卡、下半部大片空白，判不通过并重生成。
9. **只用原创/已授权素材。** 不要把 Canva 或第三方未授权模板截图/PDF 上传给图像模型，也不要写进本仓库。

## 工作流

### 0. 更新与校验

```powershell
git pull --ff-only
python scripts/validate_layouts.py
```

必须看到 `OK — layouts=3 skeletons=4 styles=3 templates=v5`（数量可随扩展变化）。

### 1. 查版式候选

```powershell
python scripts/search_layouts.py --list-kinds
python scripts/search_layouts.py --kind 流程图 --query "四步 横向" --limit 3 --json
```

- `--kind`：图型；`--query`：空格分隔关键词。
- 看结果里的 `family`、`fit`、`avoid`、`motion_candidates`。
- 没有匹配就告诉用户，或放宽条件；不要硬凑。

### 2. 展示骨架预览并等确认

```powershell
python scripts/preview_layout.py --id L-01 --id L-02 --json
```

在回复里逐个展示 `markdown_image`，并写：

```text
候选 1｜id: L-01｜横向四步等宽卡片流｜流程图｜适配：四步流程、横向线性
```

**然后停下，等用户明确确认版式 id。** 未确认不能调用 `prepare_generation.py --confirmed`。

### 3. 确认后组装提示词与请求

把用户真实文案写入 UTF-8 文件（如 `.cache/briefs/brief.md`），再执行：

```powershell
python scripts/prepare_generation.py --id L-01 --brief .cache/briefs/brief.md --confirmed `
  --style C --motion auto --json
```

- `--style`：`C` 靛蓝珊瑚（默认）、`B` 墨绿暖橙、`A` 科技青蓝。
- `--motion`：`auto`（默认，由模型最多选 1 种，也可不用/自创）、`none`（仅用户要求极简时）、`M-01`/`M-02`/`M-03`。
- 输出目录默认 `./outputs/layout_runs/<时间>-<id>-<随机>/`，包含：
  - `prompt.md`：最终提示词（已含版式描述、风格卡、design_gate、中文断行规则、动线）；
  - `brief.md`：用户文案；
  - `reference_skeleton.png`：已确认版式的原创骨架；
  - `request.json`：结构化请求与输出路径。

检查 `prompt.md` 是否完整包含用户文案、版式 id/family、`DG-01`…`DG-09`、风格卡与动线要求。

### 4. 交给任意图像模型

读取 `request.json`，把 `prompt.md` 与 `reference_skeleton.png` 一起交给支持参考图的图像模型/工具：

- 目标尺寸用 `output.width`、`output.height`、`output.aspect_ratio`；
- 输出保存到 `output.file`；
- 不限定供应商；
- 若当前环境没有图像能力：明确告诉用户“未生成”，交付 prompt/request/骨架，不要假装。

### 5. 验收

必须逐条检查 `prompt_templates.json → design_gate.items`：

- DG-01 主体占高 60–72%、底部留白 6–10%；
- DG-02 主标题大色块/强对比锚点；DG-03 卡片有重量；
- DG-04 字号层级；DG-05 配色克制；DG-06 留白有重心；
- DG-07 中文不拆词；DG-08 动线最多 1 种；
- DG-09 **实际看图复核**。

同时检查：文字无重叠/遮挡/裁切/乱码；数字、日期与文案一致；图内没有脚注/来源/水印/logo。OCR 只能辅助——它可能漏字（例如把「01」漏读），不能只凭 OCR 下结论。

记录结果：

```powershell
python scripts/record_result.py --run-dir <run 目录> --file <生成图片路径> --model "<模型名>"
```

不通过时按具体问题重生成或让模型编辑，不要用代码拼图替代。

### 6. 扩展版式 / 风格 / 动线

- **新版本式**：在 `data/layouts/L-0x.json` 写结构化描述，`assets/skeletons/` 放原创极简骨架，`prompts/skeletons/` 放生成骨架的提示词；字段见 `CONTRIBUTING.md`。
- **风格卡**：`data/styles.json`，需包含色值、对比度、`design_language`、`accent_rule`。
- **动线**：`data/prompt_templates.json → motion_layouts.options`，按 `extension_standard` 的字段与通用边界写；`validate_layouts.py` 会校验。
- 所有新增内容必须原创或已获授权；`source.canva_used_as_input` 必须为 `false`。
- 提交前运行 `python scripts/validate_layouts.py` 与 `python -m unittest discover -s tests -v`。

## 关键文件

- `data/layouts/*.json`：结构化版式描述（唯一结构事实来源）
- `assets/skeletons/*.png`：原创极简骨架参考图
- `data/prompt_templates.json`：v5 规则（`common`、`design_gate`、`motion_layouts`）
- `data/styles.json`：A/B/C 风格卡
- `scripts/`：全部可执行流程
- `README.md` / `AGENT_BOOTSTRAP.md`：说明与启动文档
