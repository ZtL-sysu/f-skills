---
name: phd-notion-sync
description: >-
  通过本机已登录 Notion 的 Google Chrome（AppleScript + JavaScript）将博士研究项目进展、论文成果、盲审结果与 GitHub 成稿仓库（如 full-paper）链接同步到 Notion 博士生协作空间（总页索引 + 一项目一子页结构）。当用户要求同步进展到 Notion、更新博士协作页、为新项目建 Notion 子页、或把成稿仓库链接挂到 Notion 时触发。触发词：同步 notion、更新 notion、博士生协作页、notion 进展、一项目一页。
---

# PhD Notion Sync（博士生协作页同步技能）

本技能用于将多项博士研究进展、实验证据、盲审结果与 GitHub 成稿仓库链接，规范地同步至 Notion 协作空间。

---

## 1. 核心架构：总页索引 + 一项目一子页（严禁混写）

- **总页（Hub）**：由用户在对话或本地配置中提供的 Notion 协作总页（如 `PhD-01｜博士生协作页`，URL 形如 `https://app.notion.com/p/<workspace>/<page-slug>-<PAGE_ID>`）。
- **硬性分治原则**：
  - 总页仅作为**个人总览与多项目导航索引**，记录成员基本信息、全部在研项目清单（含各自子页面链接、目标会议/期刊、当前状态、GitHub 成稿链接）及跨项目当前最高优先级事项。
  - **严格实行“一个项目一个独立子页面”**：每个独立研究项目/论文（例如 `CVPR2027｜<ProjectA>`、`APIN2026｜<ProjectB>`）必须在总页下拥有各自独立的子页面，**严禁将多个不同项目的任务、实验和周报混写在同一个页面的 `01/02/03` 中**。
  - 同步某个具体项目前，先检查总页是否已有该项目的子页面链接：
    - 已有子页面 → 直接进入对应子页面更新该项目的 `01/02/03`，并顺手刷新总页项目索引中该项目的“当前状态/最近更新日期”。
    - 尚无子页面 → 先在总页下新建该项目子页面（命名格式：`<Venue/Year>｜<项目简称>`），按第 3 节标准模板初始化栏目，并在总页索引中登记其链接。

---

## 2. 技术方案与硬性避坑规范

### 2.1 底层机制：macOS Google Chrome + AppleScript + Notion DOM
直接复用用户本机 **Google Chrome 已登录的 Notion 会话**，无需导出 Notion Integration Token：

1. **前置条件（仅首次需用户确认）**：
   - 用户已在 Google Chrome 中登录 Notion（对目标页面有编辑权限，页面无 `Sign up or login to edit` 横幅）。
   - Chrome 菜单栏已勾选：**查看 > 开发者 > 允许 Apple 事件中的 JavaScript**（`View > Developer > Allow JavaScript from Apple Events`）。
   - 若执行 `osascript` 返回错误码 `12`（JavaScript from Apple Events 已关闭），**严禁尝试绕过**，直接提示用户勾选该菜单项后继续。
2. **脚本调用规范**：
   - 使用系统 `/usr/bin/python3` 调用 `osascript -e 'on run argv ... execute t javascript (item 1 of argv) ...'`，避免 AppleScript 字符串转义破坏 JSON/中文/引号。
   - 可直接使用本技能内置脚本：`scripts/notion_chrome_sync.py`。

### 2.2 为什么必须用 `beforeinput` + `execCommand`（避坑清单）
- **不要直接改 `el.innerText` 或只派发合成 `ClipboardEvent('paste')`**：Notion 的 React 协调器会在 1–2 秒内把未走编辑器事务的 DOM 修改回滚。
- **正确写入序列**（已验证可触发 Notion 真实事务并实时同步至云端）：
  1. 先定位主页面滚动容器（页面内 `scrollHeight` 最大的 `.notion-scroller.vertical`，避免误滚左侧边栏），将目标 `[data-block-id="<uuid>"]` 滚动到视口内（**Notion 会虚拟化卸载屏外块**）。
  2. 在块内的 `[contenteditable="true"]` 上依次派发完整鼠标事件：`pointerdown` → `mousedown` → `pointerup` → `mouseup` → `click`，再 `.focus()`。
  3. 用 `Selection` / `Range` 选中目标文本。
  4. 若为替换：先派发 `new InputEvent('beforeinput', { bubbles: true, cancelable: true, inputType: 'deleteContentBackward' })`，若未被取消则调用 `document.execCommand('delete', false)`。
  5. 写入新文本：派发 `new InputEvent('beforeinput', { bubbles: true, cancelable: true, inputType: 'insertText', data: text })`，若未被取消则调用 `document.execCommand('insertText', false, text)`。
- **严禁在单次 `insertText` 中包含原始换行符 `\n`**：Notion 会截断 `\n` 之后的全部内容。同一块内多字段请使用 ` ｜ ` 或 `；` 分隔；需要多段/多条时应拆分为多个独立块。
- **Markdown/LaTeX 清洗**：Notion 普通文本块不自动渲染 `$...$`，写入前将数学符号转为干净的 Unicode 表达（如 `h=2`、`N=2,048`、`|B|∈{3,5}`、`≤0.57%`、`λ_0`），避免出现原始 LaTeX 源码。
- **强制云端持久化校验**：全部写入完成后等待 3–4 秒，重新读取所有目标块（如有第二个同页标签页，可在激活状态下跨标签页核对，或刷新页面后核对），确认无回滚、无 `MISSING` 后方可汇报完成。

---

## 3. 更新内容规范（每个项目子页标准结构）

每个项目子页面必须维护以下栏目，且**严格遵守只增不覆写历史记录、绝不篡改 PI 反馈**的原则：

### 基本信息块
- `成员姓名：<姓名> ｜ 角色：博士生 ｜ 当前研究项目：<完整英文/中文题目> ｜ 目标会议/期刊：<Venue Year>`

### `01 当前研究任务`
- **研究问题与目标**：一句话讲清核心科学问题、方法主线与验证目标。
- **当前任务与预期交付**：本阶段具体交付物（如实验 Suite、正文/附录页数与零警告编译、审稿回复等）。
- **截止时间**：投稿/节点 DDL 及本阶段完成日期。
- **当前状态**：量化当前阶段（例如：独立盲审分数、实验完成度、是否待 PI 决策）。

### `02 研究资料与成果`
- **相关论文与阅读笔记**：关联文献范围或手稿 `related.tex` / 笔记位置。
- **代码仓库、数据与实验目录链接**：
  - **GitHub 成稿仓库（如 `<owner>/full-paper`）自动核验规则（必做）**：每次同步前运行：
    ```bash
    gh api repos/<owner>/full-paper/contents --jq '.[].name'
    ```
    若仓库中存在该项目目录，**必须**把对应的 GitHub 目录链接（`https://github.com/<owner>/full-paper/tree/main/<ProjectDir>`）及关键子目录（`manuscript`、`code`、`experiments`）写入本栏；若本地有尚未推送的新一轮实验目录，一并注明本地路径与同步状态。
- **论文草稿、图表、PPT、实验结果链接**：列出 `main.pdf`、`supplement.pdf`（含页数与编译状态）、核心图表、盲审报告路径及对应 GitHub 链接。
- **版本或 commit、运行配置、指标与复现说明**：算力平台与任务 ID、关键量化指标、独立盲审分数变化（基线 → 最新，含面板分与各维细分）。

### `03 进展记录（按时间追加）`
- **铁律**：最新记录放在最上方，**不覆盖已有历史日期记录**（仅首次模板占位符 `YYYY-MM-DD｜成员更新` 可直接替换为首条真实日期记录）。
- 每条记录标题：`YYYY-MM-DD｜成员更新`，包含 5 个固定要点：
  1. **本阶段做了什么**：按实验模块/手稿改进编号列出，带具体样本量、关键数值与对比结论。
  2. **新结果与证据链接**：盲审分/核心指标汇总 + GitHub 成稿链接与本地产物路径。
  3. **遇到的困难 / 尚未验证的假设**：坦诚列出剩余短板或下一步冲刺空间。
  4. **需要 PI 反馈或决策的问题**：编号列出待拍板事项（如是否冲刺更高分、是否推送仓库、是否投稿）。
  5. **下一步计划与预计完成日期**：明确后续动作与时间节点。

### 保护区（严禁篡改）
- **`04 PI 反馈与研究决策`**：只读，严禁 Agent 修改或伪造 PI 意见。
- **`协作约定`**：遵守不上传密码、API Key、敏感数据或未授权第三方材料；**严禁将私人可编辑 Notion 链接提交到公开仓库**。

---

## 4. 内置工具脚本用法

脚本路径：`<SKILL_DIR>/scripts/notion_chrome_sync.py`（使用 `/usr/bin/python3` 运行）。

```bash
# 1. 列出当前 Chrome 中匹配的 Notion 页面及所有可见块 ID
/usr/bin/python3 <SKILL_DIR>/scripts/notion_chrome_sync.py \
  list --url-match "<PAGE_ID>"

# 2. 按 JSON 批量更新指定 block_id（并自动等待 3s 回读校验）
/usr/bin/python3 <SKILL_DIR>/scripts/notion_chrome_sync.py \
  update --url-match "<PAGE_ID>" --spec updates.json

# 3. 核验成稿仓库（如 <owner>/full-paper）中已有项目与链接
gh api repos/<owner>/full-paper/contents --jq '.[] | select(.type=="dir") | "\(.name)\t\(.html_url)"'
```

`updates.json` 格式示例：
```json
[
  {
    "block_id": "<notion-block-uuid>",
    "text": "论文草稿、图表、PPT、实验结果链接：GitHub 成稿目录 https://github.com/<owner>/full-paper/tree/main/<ProjectDir>/manuscript ..."
  }
]
```

---

## 5. 执行工作流 Checklist

1. **检查 GitHub 成稿仓库**：确认该项目是否已有成稿/代码目录并提取完整 GitHub URL。
2. **定位 Notion 页面**：确认操作的是**项目独立子页**还是**总页索引**；若新项目尚无子页，先创建独立子页并在总页挂链。
3. **整理并清洗内容**：去除原始 LaTeX `$` 与 `\n`，补全量化指标、GitHub 链接与本地路径。
4. **通过 Chrome AppleScript 写入**：逐块滚动到视口 → 鼠标点击聚焦 → `beforeinput` + `execCommand` 写入。
5. **云端持久化验证**：等待 3–4 秒后回读所有修改块，确认 100% 生效无回滚。
6. **汇报结果**：向用户输出已更新的页面链接、更新块清单及校验状态。
