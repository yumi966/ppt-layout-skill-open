# ppt-layout-skill-open

**公开、原创、可协作的 PPT 信息图版式 Skill。**  
用「结构化版式 JSON + 自制极简骨架参考图 + 具体设计质量规则」，让 agent 检索版式、给用户看骨架预览、确认后组装提示词，再交给任意支持参考图的图像模型生成中文信息图。

- 仓库：<https://github.com/yumi966/ppt-layout-skill-open>
- 协议：MIT
- 状态：早期原型（3 个原创版式骨架 + v5 规则）；欢迎贡献原创骨架与布局

> 本仓库**不包含任何 Canva PDF、模板截图或第三方素材**。3 张骨架图是用通用结构提示词经 Gemini（Nano Banana 3）生成的原创灰模；没有用 Canva 素材作输入。

---

## 为什么需要这个仓库

- **直接依赖成品模板**：有版权和“AI 用途”条款风险；只换颜色/文字也可能仍是衍生表达。
- **只用极简灰模**：结构清楚了，但图像模型容易做成“白底素卡 + 小字标题 + 下半部大片空白”，设计感掉档。
- **本仓库的做法**：把“结构”和“设计质感”分开供给——
  - 结构化版式 JSON + 极简骨架图 → 管**位置、数量、对齐、阅读顺序**；
  - `design_gate`（DG-01…DG-09）+ `design_language` → 管**设计质量**，明确到主标题色块、卡片标题带、主体占高、留白重心；
  - `styles.json` 风格卡 → 管**配色与具体视觉手法**；
  - `motion_layouts` → 管**可选动线与版式增强**（三选一，不叠加）。

## 工作流

```text
用户给真实文案
  → search_layouts.py 选 2–3 个版式
  → preview_layout.py 看原创骨架预览
  → 等用户明确确认版式 id
  → prepare_generation.py --confirmed 生成 prompt.md + reference_skeleton.png + request.json
  → 交给任意支持参考图的图像模型
  → 按 DG-01…DG-09 + 文字准确性验收 → 记录结果
```

## 快速开始

```powershell
git clone https://github.com/yumi966/ppt-layout-skill-open.git
cd ppt-layout-skill-open
python -m pip install -r requirements.txt
python scripts/validate_layouts.py
```

检索与预览：

```powershell
python scripts/search_layouts.py --list-kinds
python scripts/search_layouts.py --kind 流程图 --query "四步 横向" --limit 3 --json
python scripts/preview_layout.py --id L-01 --id L-02 --json
```

**得到用户明确确认后**再组装请求：

```powershell
python scripts/prepare_generation.py --id L-01 `
  --brief .cache\briefs\brief.md --confirmed `
  --style C --motion auto --json
```

输出：`prompt.md`、`brief.md`、`reference_skeleton.png`、`request.json`（默认在 `./outputs/layout_runs/<时间>-<id>-<随机>/`）。

记录生成结果：

```powershell
python scripts/record_result.py --run-dir <request.json 所在目录> `
  --file <生成图片路径> --model "Gemini Nano Banana 3" --note "可选备注"
```

## 设计质量要求（v5 关键新增）

规则在 `data/prompt_templates.json`。`prepare_generation.py` 会自动把 `design_gate` 写进 `prompt.md`，要求生成时自检、验收时逐条检查。

| 编号 | 要求 |
|---|---|
| DG-01 | 主体占高：卡片/步骤主体区（含标题带）高度约占画面 **60–72%**，底部留白约 **6–10%**；不得卡片缩在画面上半部、下方超过 30% 空白 |
| DG-02 | 主标题锚点：主标题是大字号（短边 6–8.5%）并配明确大色块/标题带或强对比排版，不能是白底小字 |
| DG-03 | 卡片重量：每张卡片要有有重量的标题带、编号块或色块，不能只是细灰边框白卡 + 小字 |
| DG-04 | 字号层级：主标题 6–8.5%、卡片标题 3.7–4.5%、正文 2.8–3.3%、正文最小 2.7%（按短边比例） |
| DG-05 | 配色克制：1–2 主色 + 1 强调色 + 中性色；强调色只做图标/线条/小面积高亮或大号强调，不做小字 |
| DG-06 | 留白有重心：整体留白 ≥15%，但留白分布在四周与卡片之间，不是下半部大片空洞 |
| DG-07 | 中文断行：按词组/语义断行，**不拆词**，每行约 8–15 个汉字，每卡正文 2–4 行 |
| DG-08 | 动线克制：可选动线默认 `auto`；同一张图最多选 1 种，不得叠加；只有用户明确要求极简时才用 `none` |
| DG-09 | 视觉复核：结构/OCR 通过不等于设计通过；必须实际看生成图，像灰模填色或白卡 + 大片空白就判不通过并重生成 |

**为什么加这些**：2026-12-20 做过一次 `L-01` 灰模测试，结构、对齐、拆词都过了，但因为只给了灰模、关掉动线、没有具体设计语言，生成结果变成白底素卡 + 下半部大片空白，设计感明显低于旧成品参考图。教训就是：**“现代、克制、高级”这类形容词不够，必须有具体视觉手法和可检查的设计门槛**。

### 中文不得拆词断行

`common.chinese_linebreak` 已写入默认提示词：不得把「页码」拆成「页/码」、「图像」拆成「图/像」、「可用」拆成「可/用」、「候选页」拆成「候选/页」、「预览图」拆成「预览/图」、「模板规则」拆成「模板/规则」、「请求文件」拆成「请求/文件」。用户文案若给出推荐断行位置，优先遵守。

## 风格卡（`data/styles.json`）

| id | 名称 | 气质 | 主色 | 强调色 | 背景 |
|---|---|---|---|---|---|
| C（默认） | 靛蓝珊瑚 | 编辑质感 / 知性 / 稳重 | `#25214F` | `#F07868` | `#F5F2FA` |
| B | 墨绿暖橙 | 书卷 / 可信 / 温度 | `#173F35` | `#C76B3D` | `#FAF4E8` |
| A | 科技青蓝 | 科技 / 流程 / 系统感 | `#0B2A43` | `#18B7C9` | `#F2F8FC` |

每张风格卡不只有色值，还有具体的 `design_language`：主标题用深色大色块/标题带、卡片用深色标题带 + 强调色编号块/折角、同色系渐变背景、极轻阴影/叠层等。强调色对浅底对比度偏低，只可用于图标、线条、小面积高亮或大号强调，**不做小字**。

## 可选动线与版式增强（三选一，不叠加）

| id | 方案 | 适合气质 |
|---|---|---|
| M-01 | 背景曲线波浪与折线节点 | 科技 / 流程 / 系统感 |
| M-02 | S 型渐变曲线轨道 | 编辑 / 智库 / 叙事感 |
| M-03 | 阶梯错落与曲线光带 | AI / 产品发布 / 递进成长感 |

- `--motion auto`（默认）：把三种方案 + 通用边界 + 扩展标准交给模型，最多选 1 种，也可不用，或按同一标准自创 1 种；
- `--motion none`：明确不用（仅当用户要求极简或画面确实拥挤时）；
- `--motion M-02`：指定方案。
- 通用边界：不得穿/压标题、正文、图标、留白区、安全区；低透明度（约 10–22%）、线宽约 2–4px @1920×1080；禁止多条交叉线、花哨纹理、廉价霓虹发光、重 3D、过度阴影、玻璃拟态。

扩展标准在 `data/prompt_templates.json → motion_layouts.extension_standard`。

## 目录结构

```text
ppt-layout-skill-open/
├─ SKILL.md                        # 正式 agent 工作流
├─ AGENT_BOOTSTRAP.md              # 其他 agent 的启动说明
├─ README.md
├─ CONTRIBUTING.md
├─ LICENSE                         # MIT
├─ requirements.txt                # Pillow
├─ data/
│  ├─ prompt_templates.json        # v5：通用规则 + design_gate + motion_layouts
│  ├─ styles.json                  # A/B/C 风格卡（色值 + design_language）
│  └─ layouts/
│     ├─ L-01.json                 # 横向四步等宽卡片流（流程图）
│     ├─ L-02.json                 # 横向五节点上下交替时间轴
│     └─ L-03.json                 # 左右双栏等权对比
├─ assets/skeletons/               # 原创极简灰模骨架（16:9，1344×756）
├─ prompts/skeletons/              # 生成骨架用的原始文本提示词
├─ docs/archive/                   # L-01 v1 骨架与提示词归档
├─ examples/L-01-四步工作流/        # v5 生成测试：brief / prompt-v5 / output-v5 / RESULTS
├─ scripts/
│  ├─ common.py
│  ├─ motion_layouts.py
│  ├─ validate_layouts.py
│  ├─ search_layouts.py
│  ├─ preview_layout.py
│  ├─ prepare_generation.py
│  └─ record_result.py
└─ tests/test_open_skill.py        # 9 个本地测试
```

## 当前状态与已知边界

- 已实现：3 个原创版式骨架、3 张风格卡、3 种可选动线、v5 提示词规则（含设计自检 9 条）、检索/预览/确认门槛/请求组装/结果记录脚本、9 个测试。
- **L-01 骨架已更新到 v2**：深色主标题带、四张卡片深色标题带 + 大号编号 01–04 + 每卡 4 条正文占位行；卡片区 y≈246–685、高 440px = 58.2%（v1 约 36%），底部留白约 9.4%。仍略低于 DG-01 的 60–72%；v1 骨架与提示词归档在 `docs/archive/`。
- **v5 首次生成测试结果见 [examples/L-01-四步工作流/RESULTS.md](examples/L-01-四步工作流/RESULTS.md)**：C 靛蓝珊瑚、深色主标题带、四张深色卡片标题带都已出现；但 DG-01（约 58.1%，下限 60%）与 DG-07（仍有多处中文拆词、每卡 5 行正文）未通过；DG-09 视觉复核仍待有视觉能力者确认。
- **v5 测试只做了一轮**；后续需要继续改骨架/提示词后再测。v1 的“白底素卡 + 下方大片空白”教训与本轮改进见 RESULTS。
- 没有内置生图 API；实际生图交给支持文本 + 参考图的模型/工具（例如 Gemini）。没有视觉能力时，必须请用户或有视觉能力的模型做 DG-09 视觉复核。
- 本仓库为公开原创素材；请不要提交 Canva 或其他未授权模板的截图/PDF。

## 贡献

欢迎提交新的原创版式、风格卡或动线方案。请先读 [CONTRIBUTING.md](CONTRIBUTING.md)，并确保：

```powershell
python scripts/validate_layouts.py
python -m unittest discover -s tests -v
```

都通过，且 `source.canva_used_as_input` 为 `false`。

## License

[MIT](LICENSE) © 2026 yumi966 and contributors
