---
name: f-github-fullpaper-upload
description: 将科研论文（LaTeX 源码、编译 PDF、实验代码、结果台账、CCFA 评审报告与洁净投稿包）定向同步并上传到私有 GitHub 仓库 ZtL-sysu/full-paper，严格遵循该仓库 README.md 的目录结构、安全隐私、文件大小、洁净重编与多机同步规范。触发词：f-github-fullpaper-upload、上传 full-paper、同步到 fullpaper、传到 github 论文仓库、多机同步论文。
---

# f-github-fullpaper-upload

将当前论文项目安全、规范地同步到私有 GitHub 仓库 **`ZtL-sysu/full-paper`**（`main` 分支），确保在任意一台电脑上拉取后即可直接编译、续写、审稿或投稿。

## 固定目标与权威规则

- **目标仓库**：`https://github.com/ZtL-sysu/full-paper`（私有仓库，默认分支 `main`）
- **默认本地路径**：`${FULL_PAPER_ROOT:-$HOME/code/phd-project/full-paper}`（若本机位于其他路径，先检索复用；不存在则 `git clone`）
- **权威规则**：每次上传前必须先读取目标仓库根目录的 `README.md` 与 `.gitignore`，以其中的最新规则为准。

## 标准执行流程

### 1. 拉取并同步最新远端状态
1. 检查 `gh auth status` 确认已登录 `ZtL-sysu`。
2. 进入本地 `full-paper` 仓库（若无则克隆），执行：
   ```bash
   git pull --rebase origin main
   git status
   ```
   若工作区有未提交改动，先确认来源，避免覆盖其他论文或引发二进制 `.pdf`/`.zip` 冲突。

### 2. 确定论文目录名
- **新增论文**：按仓库约定使用 `<VenueYear-Short-Title>/`（如 `Neurocomputing2026-DGTMC-OneStep-GCN-SNN/`）。
- **更新已有论文**：直接同步到已有顶层目录，保留历史评审报告与校验记录，不删除既有 provenance 文件。

### 3. 按 `full-paper/README.md` 组装自包含目录
确保目录内所有路径均为**相对路径**（禁止硬编码 `/Users/...` 或 `C:\...`）：

```text
<VenueYear-Short-Title>/
├── README.md              # 论文状态、核心结论、一键编译命令、投稿前清单
├── DATASETS.md            # 外部数据集来源、许可与获取方式（严禁上传原始数据）
├── EXPERIMENTS.md         # 论断-实验-台账映射表、GPU/任务 ID、复现命令
├── SHA256SUMS.txt         # 本目录全部已提交文件的 SHA-256 校验清单
├── manuscript/            # 仅保留被引用的 .tex/.bib/sections/tables/figures + 最新 main.pdf
├── code/                  # 实验、分析、画图与制表脚本
├── experiments/           # 原始结果台账（JSONL/CSV/JSON）、哈希清单、运行配置（无数据集）
└── docs/                  # 锁定协议、pipeline-state.md、ccfa-review-reports/、洁净投稿 ZIP
```

### 4. 强制推送前安全与质量门禁
运行自带检查脚本（或等价命令）并全部通过后才允许 `git commit`：
```bash
bash ~/.config/magpie/library/skills/f-github-fullpaper-upload/scripts/check_upload_ready.sh "<full-paper>/<PaperDir>"
```
必须满足以下 5 项硬性门禁：
1. **零敏感信息**：无 `.env`、`credentials.json`、API token、私钥、`config.toml`。
2. **零原始数据与大文件**：无 `.npz`/`.pt`/`.pth`/`.ckpt`/`.h5`/`.safetensors`；无超过 **50 MB** 的文件（绝对禁止超过 GitHub 100 MB 限制）。
3. **无编译垃圾与未引用旧稿**：排除 `*.aux`、`*.bbl`、`*.blg`、`*.fls`、`*.fdb_latexmk`、`*.out`、`*.synctex.gz`、`__pycache__`、`.DS_Store` 及未被引用的旧表/旧图。
4. **洁净目录重编通过**：将 `manuscript/` 复制到临时空目录执行 `latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex`，0 报错，且与提交的 `manuscript/main.pdf` 一致。
5. **生成 `SHA256SUMS.txt`**：覆盖论文目录下除 `SHA256SUMS.txt` 外的所有待提交文件。

### 5. 更新根 `README.md` 论文状态看板
在 `full-paper/README.md` 的 **Section 1（Paper Status Dashboard）** 中新增或更新该论文条目：
- 论文目录链接、目标期刊/会议、当前状态与最新 CCFA 评分、核心 PDF / 投稿 ZIP 路径、下一步待办。

### 6. 提交、推送与回报
1. 仅暂存目标论文目录与根 `README.md`：
   ```bash
   git add README.md "<PaperDir>/"
   git commit -m "Add <PaperDir> (<status/score>)"   # 或 Update <PaperDir>: <summary>
   git push origin main
   ```
2. 若用户明确要求标记投稿版本，同步打 tag 并推送：
   ```bash
   git tag submit-<short-name>-<YYYYMMDD>
   git push origin main --tags
   ```
3. 向用户简洁汇报：目标仓库与 Commit SHA、上传文件数与总大小、洁净重编结果、`SHA256SUMS.txt` 状态、以及根 `README.md` 看板更新情况。

## 禁止事项
- 严禁将 `full-paper` 仓库改为公开或提交任何凭证/密钥。
- 严禁上传原始数据集、模型权重或超过 50 MB 的可再生大文件。
- 严禁在 `.tex` 修改后未重新编译 `main.pdf` 就直接推送（必须保持 `.tex` 与 `.pdf` 同步）。
- 严禁使用 `git push --force`。
