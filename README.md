# 施肥方式 × 土壤 CT 孔隙网络：AI4S 可复现项目

本项目面向“不同施肥方式对土壤孔隙结构的影响（基于土壤 CT 的孔隙网络模型）”这一真实科研课题，交付四部分内容：

1. 复现已发表研究的核心图表与统计结论；
2. 一个可在项目仓库中发现和调用的自建 SKILL；
3. 从二值 CT 掩膜到孔隙度、连通性、骨架孔喉图与图表的完整分析代码；
4. 可部署到 GitHub Pages 的中文交互报告。

在线报告：[https://yx-0511.github.io/soil-ct-fertilization-ai4s/](https://yx-0511.github.io/soil-ct-fertilization-ai4s/)。仓库源码：[https://github.com/YX-0511/soil-ct-fertilization-ai4s](https://github.com/YX-0511/soil-ct-fertilization-ai4s)。静态入口为 [`site/index.html`](site/index.html)，页面无外部 CDN 依赖，所有数据与图表都随仓库保存。

离线审阅版分析报告见 [`REPORT.md`](REPORT.md)。

## 科学基准与证据等级

项目使用两篇直接相关的已发表论文：

- **主复现论文**：Ding T, Guo Z, Yu Z, Li J, Liu J, Peng X. *Soil macropore structure plays divergent roles in fresh and decomposed particulate organic matter*. Communications Earth & Environment 6, 648 (2025). DOI: [10.1038/s43247-025-02648-9](https://doi.org/10.1038/s43247-025-02648-9)。论文比较五个中国长期施肥试验点的 Control/NPK/NPKM，使用 CT 定量团聚体孔隙度、孔径分布、表面积密度、连接概率与距孔隙距离。
- **孔网方法锚点**：Yu X, Hong C, Peng G, Lu S. *Response of pore structures to long-term fertilization by a combination of synchrotron radiation X-ray microcomputed tomography and a pore network model*. European Journal of Soil Science 69, 290–302 (2018). DOI: [10.1111/ejss.12513](https://doi.org/10.1111/ejss.12513)。论文直接使用同步辐射 CT 与孔隙网络模型，报告单施 NPK 降低 C/I 比和网络复杂度，有机物料配施改善孔结构。

报告严格区分三个层级：

| 层级 | 内容 | 本项目的处理 |
|---|---|---|
| 精确出版数据 | Ding et al. (2025) Table 1 | 逐项转录均值与显著性字母 |
| 矢量数字化 | Ding et al. (2025) Figure 1a/1b/1c | 从出版社 PDF 的矢量矩形、坐标刻度和误差帽数字化，保留原图字母 |
| 3D 计算示例 | CK/NPK/NPKM 三个 96³ 合成孔隙体 | 仅验证连通域、C/I、CP、骨架压缩与交互工作流；所有图表标记 `synthetic` |

论文给出的 Figshare 数据文件在当前执行环境返回 HTTP 403，因此本项目没有取得作者原始重复样本，也没有在数字化均值上伪造 ANOVA。自动检查还发现：论文正文称 NPKM 除 LC 外提高连接概率，但 Table 1 中 JX 为 NPK `0.44 a`、NPKM `0.24 ab`、Control `0.07 b`；NPKM 与 Control 共享字母 `b`。该项目保留并明确提示这一统计细微差别。

## 主要复现结果

- NPKM 相对 Control 的表面积密度在五个站点全部显著提高，平均描述性增幅为 **+121.5%**。
- LC 与 JX 的距孔隙距离分别从 55.73 降至 38.75 µm、从 103.20 降至 74.22 µm，缩减 **30.5%** 与 **28.1%**，与论文报告的约 30.5% 和 28.0% 一致。
- NPKM 在五个站点均显著提高 `<30 µm` 孔隙度；`30–100 µm` 除 LC 外显著；`>100 µm` 在 JX、MC 显著。
- 在确定性合成孔网中：NPK 的 C/I 最低（0.060）、连接概率最低（0.032）、交汇节点和环路为 0；NPKM 的表面连通孔隙度最高（2.98%）、连接概率最高（0.692）、交汇节点 19 个、独立环路 10 个。这些数值用于验证工作流，不是田间实测结果。

## 一键复现

要求 Python 3.12。建议使用虚拟环境：

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

python -m pip install -r requirements.txt
python skills/soil-ct-fertilization-pore-network/scripts/run_workflow.py --demo
```

同一流程也可由下列命令启动：

```bash
python analysis/run_pipeline.py
python analysis/validate_project.py
```

运行后将重建：

- `derived/benchmark_results.json`、`derived/npkm_vs_control_effects.csv`
- `derived/pn_benchmark_metrics.csv`、`derived/pn_benchmark_graphs.json`
- `derived/qa_report.json`
- `logs/workflow_invocation.json`
- `site/assets/figures/*`、`site/data/site-data.js`

## 自定义 SKILL

SKILL 名称为 `soil-ct-fertilization-pore-network`，包含：

- 任务目标、输入契约、分析与绘图步骤、统计护栏、质量门禁和输出格式；
- `references/input-schema.md`：真实 CT 掩膜清单规范；
- `references/method-notes.md`：C/I、CP、连通域与骨架图定义；
- `references/statistical-guardrails.md`：试验单元、假设检查、多重比较与证据分级；
- `scripts/run_workflow.py`：工作流入口和调用日志。

仓库保存两份对应文件：

- [`skills/soil-ct-fertilization-pore-network/SKILL.md`](skills/soil-ct-fertilization-pore-network/SKILL.md)：面向作业交付的显式路径；
- [`.agents/skills/soil-ct-fertilization-pore-network/SKILL.md`](.agents/skills/soil-ct-fertilization-pore-network/SKILL.md)：Codex 官方仓库作用域路径。

两者内容一致，并由 `analysis/validate_project.py` 检查。格式遵循 [OpenAI Codex Agent Skills 官方文档](https://developers.openai.com/codex/skills)：每个 skill 是带 `name` 与 `description` frontmatter 的 `SKILL.md` 目录，可附带 `scripts/` 与 `references/`。

## 使用自己的土壤 CT 数据

先将灰度体分割并重采样为各向同性二值孔隙掩膜。支持 `.npy` 或带 `pore` 键的 `.npz`：

```bash
python analysis/run_ct_manifest.py \
  --manifest data/your_ct_manifest.csv \
  --output-dir derived/ct_user_results
```

清单字段见 [`data/template_ct_manifest.csv`](data/template_ct_manifest.csv) 与 [`skills/soil-ct-fertilization-pore-network/references/input-schema.md`](skills/soil-ct-fertilization-pore-network/references/input-schema.md)。项目自带三个 `synthetic` 示例掩膜用于验证入口。

重要边界：

- 一个三维样品是一个计算单位，一个田间小区/团聚体才是推断统计的试验单元；不能把体素当重复。
- 裁剪边界会改变“表面连通孔隙”，必须在所有处理间使用同一 ROI 规则并记录。
- 本项目骨架压缩图适合筛查与教学；若需要最大球半径分布、毛管压力、渗透率或扩散模拟，应接入专用 PNM 软件。

## 项目结构

```text
soil-ct-fertilization-ai4s/
├── .agents/skills/soil-ct-fertilization-pore-network/  # 官方 Codex 发现路径
├── skills/soil-ct-fertilization-pore-network/          # 交付镜像与规范说明
├── analysis/                                           # 指标、复现、示例生成、校验
├── data/                                               # 派生摘要数据、孔网模板与示例掩膜
├── derived/                                            # 自动生成的结果与 QA
├── logs/                                               # 工作流调用记录
├── site/                                               # GitHub Pages 静态站点
├── .github/workflows/pages.yml                         # Pages 部署工作流
├── requirements.txt
└── README.md
```

## 发布到 GitHub Pages

仓库内已配置 `.github/workflows/pages.yml`，仅上传 `site/` 目录，使用 GitHub 官方动作：

- `actions/configure-pages@v5`
- `actions/upload-pages-artifact@v4`
- `actions/deploy-pages@v4`

部署步骤：

1. 在 GitHub 新建公开仓库，例如 `soil-ct-fertilization-ai4s`。
2. 将本目录作为仓库根目录推送到 `main` 分支。
3. 在仓库 **Settings → Pages → Build and deployment → Source** 选择 **GitHub Actions**。
4. 等待 `Deploy GitHub Pages` 工作流完成，访问 `https://<用户名>.github.io/soil-ct-fertilization-ai4s/`。

命令行示例：

```bash
git init -b main
git add .
git commit -m "Add reproducible soil CT fertilization AI4S workflow"
gh repo create soil-ct-fertilization-ai4s --public --source=. --remote=origin --push
```

项目已于 2026-12-19 推送到公开仓库并完成 GitHub Pages 部署。`main` 分支推送后由 `.github/workflows/pages.yml` 自动上传 `site/`；线上首页、脚本、数据与图表均已通过 HTTP 200 和无头浏览器验证。部署记录见 `logs/deployment_status.json`。

## 引用与许可边界

引用本项目时请同时引用两篇原始论文。Ding et al. (2025) 论文为开放获取（CC BY-NC-ND 4.0）；本项目不重新分发论文 PDF，只保存带 DOI 和数字化方法的派生数值与原创图表。
