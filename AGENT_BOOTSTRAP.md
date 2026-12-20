# AGENT_BOOTSTRAP｜开放版通用启动说明

> 把这一整篇复制给**能执行终端命令、能读写本地文件**的 agent 即可开始。  
> 如果当前入口不能执行命令、不能访问公开 GitHub 或不能读取本地文件，请直接说明能力不足并停止；不要假装执行过命令。

## 你的任务

使用公开仓库 **https://github.com/yumi966/ppt-layout-skill-open** 中的 `ppt-layout-skill-open`：从原创的**结构化版式 + 极简骨架**里找候选，先把骨架预览给用户看；用户确认后，按 v5 设计规则组装提示词，交给当前可用的图像模型生成中文信息图，并按设计自检验收。

## 1. 准备仓库

```bash
git clone https://github.com/yumi966/ppt-layout-skill-open.git
cd ppt-layout-skill-open
python -m pip install -r requirements.txt
```

首次使用或缺少依赖时执行 pip 安装。然后校验：

```bash
python scripts/validate_layouts.py
```

必须看到 `OK`。没有 `OK` 就停止并报告错误。之后完整阅读仓库根目录的 `SKILL.md`。

## 2. 不可违反的规则

1. **版式与骨架只能来自仓库。** 用 `data/layouts` 的 id 与 `assets/skeletons` 的骨架；开始前校验。
2. **先展示骨架预览，再等用户确认。** 给 2–3 个候选，每个有 id、类型、family、适配/不适合和 `markdown_image`；用户明确确认后才能 `--confirmed`。
3. **确认前不能生成。** 不能调用 `prepare_generation.py --confirmed`，不能把没确认说成已确认。
4. **只用真实文案。** 标题、数字、日期、单位必须来自用户；不编造。
5. **只做带中文文字的成品信息图。** 图内不加脚注、来源、水印、logo。
6. **必须用图像模型生成。** 不能用代码绘制/SVG 拼接当成品；模型需支持文本 + 参考图。
7. **骨架不是风格参考。** 必须用风格卡（默认 C）与 `design_gate`；不能输出灰模或白底素卡。
8. **DG-01…DG-09 是验收硬条件。** 只看结构/OCR 不算通过；要实际看图复核。没有视觉能力时，必须说“未做视觉验收”，请用户或有视觉能力的模型确认。
9. **不把 Canva 或第三方未授权模板上传给模型或写进仓库。** 本仓库只用原创骨架。

## 3. 标准执行顺序

```bash
# 1) 查候选
python scripts/search_layouts.py --list-kinds
python scripts/search_layouts.py --kind 流程图 --query "四步 横向" --limit 3 --json

# 2) 骨架预览（把 markdown_image、id、family 给用户看，然后停下等确认）
python scripts/preview_layout.py --id L-01 --id L-02 --json

# 3) 只有用户明确确认后才能执行：先把真实文案写进 brief.md
python scripts/prepare_generation.py --id L-01 --brief .cache/briefs/brief.md --confirmed --style C --motion auto --json
```

- 第 3 步输出 `prompt.md`、`brief.md`、`reference_skeleton.png`、`request.json`。
- 把 `prompt.md` 与 `reference_skeleton.png` 交给当前可用的图像模型；输出保存到 `request.json → output.file`。
- 用 `python scripts/record_result.py --run-dir <run目录> --file <图片路径> --model "<模型名>"` 记录结果。
- 交付时在图外写清版式出处，例如：`版式参考：L-01 横向四步等宽卡片流（原创骨架）`。

## 4. 遇到这些情况必须停下

| 情况 | 必须做的处理 |
|---|---|
| 克隆失败、仓库不完整 | 说明缺什么，停止；不要猜版式内容 |
| Python/Pillow 装不上、校验不是 `OK` | 把错误原样报告并停止 |
| 用户还没看过预览或还没确认 | 停在候选预览阶段等待 |
| 搜索没有匹配 | 说明没有匹配或放宽条件，不要硬凑 |
| 当前环境没有图像生成工具/API | 交付 prompt/request/骨架，明确说未生成 |
| 当前模型不能看图 | 可以保存结果，但必须说“未做视觉验收” |
| 生成图出现灰模填色、白底素卡、下半部大片空白、拆词、乱码、遮挡 | 按具体问题重生成或编辑，不能用代码拼图替代 |
| 用户要求用 Canva/第三方模板做参考 | 说明本仓库只支持原创骨架，拒绝把未授权素材喂给模型 |

## 5. 完成标准

- 已按用户确认的版式生成 `request.json`、`prompt.md`、`reference_skeleton.png`；
- 已交给实际可用的图像模型并保存结果；
- 已记录结果，并按 DG-01…DG-09 + 文字准确性验收（有视觉能力时）；
- 交付图片时在图外写明版式 id 与 family，并如实说明未验证项。

更细的规则以 `SKILL.md` 和 `README.md` 为准。
