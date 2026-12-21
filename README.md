# 面向新手的电路图元定位与交互解释辅助工具

> 参赛话题：**#嘉立创EDA AI生态热身赛**

一句话：导入嘉立创EDA专业版的工程/网表，左侧显示只读原理图（可高亮），右侧给出**可定位、可核查、防幻觉**的元件与模块解释——做小白看电路图时的“导游”。

## 当前状态

- [x] 比赛项目框架（目录、文档、验收表、测试骨架）
- [x] 3 个可运行的测试用例骨架
- [x] GitHub 仓库、自动上传脚本与 CI
- [x] 门电路测试样例网表入库（非门反馈偏置）
- [x] 三套仿真后端入仓：CircuitJS 网页仿真、Multisim、Proteus
- [ ] 解析器（`.eprj3` / 网表导入）
- [ ] 图元—引脚—网络映射与图结构
- [ ] 解释面板 + 图元联动
- [ ] 演示视频与最终提交

## 快速开始

```powershell
# 1. 环境自检
python --version

# 2. 运行测试（当前为框架自检，接入真实解析器后替换 fake_explain）
python tests/run_tests.py
```

预期输出：3 个用例全部 `PASS`，拒答用例 `1/1`，退出码 0。

## 仓库与自动上传

- 仓库：<https://github.com/KNUCLEUS/jlc_eda_ai>
- **首次配置（只需一次）**：保存 PAT 到 Windows 凭据管理器，之后不再要求登录：

```powershell
powershell -ExecutionPolicy Bypass -File scripts\set-token.ps1
```

> PAT 权限：Fine-grained 选本仓库 + `Contents: Read and write`、`Workflows: Read and write`、`Metadata: Read`；或 Classic 勾 `repo`、`workflow`。

- 一键上传（`git push` 被网络阻断时，走 GitHub API 上传整个目录）：

```powershell
powershell -ExecutionPolicy Bypass -File scripts\publish.ps1
```

> 凭据来自 Windows 凭据管理器（`git credential`）或环境变量 `GITHUB_TOKEN`（PAT），脚本不会在文件里保存 Token；上传同时会更新仓库 description（含比赛话题）与 topics。
> 仓库已配置 GitHub Actions（`.github/workflows/ci.yml`），每次 push 自动运行 `python tests/run_tests.py`。

## 目录结构

```
嘉立创/
├─ README.md                 # 本文件（中文说明，含比赛话题）
├─ LICENSE                   # LGPL-2.1
├─ docs/                     # 立项书、验收表、技术方案、演示脚本、复现说明、仿真后端手册
├─ sim_backend/              # 仿真后端：CircuitJS 网页端、multisimforge、proteus
├─ src/                      # 源码：parser / graph / explain / web / api
├─ data/                     # RAG 知识库：数模电芯片摘要（datasheets/）+ 课程框架（textbooks/）
├─ tests/                    # 3 个测试用例 + 人工标注 + 运行脚本
├─ examples/                 # 示例网表
├─ submissions/               # 外部投稿实例（网页原理图 / 嘉立创原理图 / PCB，PR 审核收录）
├─ demo/                     # 演示视频、截图
├─ scripts/                  # setup / run / check 脚本
├─ 参赛材料/                  # 提交清单、报名信息
└─ .github/                  # PR / Issue 模板
```

## 验收指标（详见 docs/02-目标验收表.md）

| 指标 | 目标 | 验证方式 |
|---|---|---|
| 核心模块与元件角色准确率 | ≥ 90% | 人工标注对照测试 |
| 无依据电路拒答率 | 100% | 残缺/超纲电路测试 |
| 新手任务完成率 | ≥ 80% | A/B 用户测试 |

## 项目边界

首期主体仍为**只读解析与交互解释**；仿真能力作为可插拔后端单列，默认使用 CircuitJS 网页仿真，按需调用本地 Multisim 或 Proteus，不影响主解析与讲解流程。

## 文档

- [立项申报书](docs/01-立项申报书.md)
- [目标验收表](docs/02-目标验收表.md)
- [技术方案](docs/03-技术方案.md)
- [演示视频脚本](docs/04-演示脚本.md)
- [复现说明](docs/05-复现说明.md)
- [评审要点对照](docs/06-评审要点对照.md)
- [开发计划](docs/07-开发计划.md)
- [工作流程与约束](docs/08-工作流程与约束.md)
- [数据模型与映射算法](docs/09-数据模型与映射算法.md)
- [工作日志](docs/10-工作日志.md)
- [Multisim 仿真后端使用手册](docs/11-Multisim仿真后端使用手册.md)
- [Proteus 仿真后端使用手册](docs/12-Proteus仿真后端使用手册.md)
- [仿真后端总览](sim_backend/README.md)

## 许可证

LGPL-2.1，见 [LICENSE](LICENSE)。