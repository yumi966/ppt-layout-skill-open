# 贡献指南

感谢你愿意贡献原创版式。本仓库只接受**原创或已获授权**的骨架与版式；**不要**提交 Canva 或其他第三方模板的 PDF、截图、描图或换色版本。

## 新增一个版式（L-0x）

1. 在 `data/layouts/` 新建 `L-0x.json`（下一个可用编号）。
2. 在 `assets/skeletons/` 放原创极简骨架 PNG（16:9，建议 ≥1344×756，灰度线框）。
3. 在 `prompts/skeletons/` 放生成骨架用的原始文本提示词。
4. 运行：

```powershell
python scripts/validate_layouts.py
python -m unittest discover -s tests -v
```

5. 提交 Pull Request。

### 布局 JSON 必填字段

| 字段 | 说明 |
|---|---|
| `schema_version` | 目前为 `1` |
| `id` | `L-01` 这类编号，唯一 |
| `kind` | 图型：流程图 / 时间轴 / 对比 / SWOT / 路线图 / 漏斗 / 鱼骨 / 层级 / 数据 / 架构 / 列表 等 |
| `family` | 版式族名，如“横向四步等宽卡片流” |
| `status` | `prototype` 或 `ready` |
| `source` | 必须含 `origin`、`created`、`license`，且 `canva_used_as_input` 为 `false` |
| `canvas` | 至少含 `aspect_ratio`、`safe_margin` |
| `reading_order` | 阅读顺序 |
| `skeleton` | 相对仓库根的骨架路径 |
| `skeleton_prompt` | 生成骨架的提示词路径 |
| `zones` | 至少一个区域，每个有 `id`、`role` |
| `fit` / `avoid` | 非空列表，供检索与说明 |

### 骨架要求

- 16:9，灰度，无彩色/渐变/阴影/图标；只用灰块、细线和少量编号/标签；
- 必须原创：自己绘制或由视觉模型按你的通用提示词生成；不要描摹未授权模板；
- 建议按 `DG-01` 让主体内容占画面约 60–72%，底部留白 6–10%；
- 在 `prompts/skeletons/` 留存生成提示词，方便复现与审查。

## 风格卡

编辑 `data/styles.json`，保留 `id`、`name`、`mood`、`colors`（`main/accent/background/surface/text` 为 `#RRGGBB`）、`contrast`、`design_language`、`accent_rule`。强调色对浅底对比度低时，必须写明只用于图标/线条/小面积高亮或大号强调，不做小字。

## 动线 / 版式增强

在 `data/prompt_templates.json → motion_layouts.options` 添加方案，必须字段齐全、id 唯一（`M-01`、`M-04`…），并遵守 `motion_layouts.boundaries`。`validate_layouts.py` 会调用 `validate_library()` 校验。

## 规则修改

改 `prompt_templates.json` 时请保持 `version` 递增，并确保 `tests/test_open_skill.py` 中关于 `design_gate`、`chinese_linebreak` 的断言仍然成立或同步更新测试。

## 提交信息

建议使用：`add: L-04 纵向步骤卡片流`、`fix: 收紧设计自检` 等。
