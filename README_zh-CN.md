<img src="docs/media/logo.svg" alt="Research Agent Workspace 标志" width="72" height="72">

# Research Agent Workspace

**让多个 AI 助手在本地接续科研任务，保留研究上下文，避免覆盖其他人刚保存的修改。**

**[English](README.md)** · **简体中文** · [使用指南](docs/guide.md) · [路线图](ROADMAP.md)

`v0.1.0` · [MIT](LICENSE) · Python 3.11+（含 SQLite） · 无需 API Key 或第三方 Python 包

## 适合什么场景

论文笔记、分析结果和图表经常在不同助手之间交接。新会话需要知道最新文件在哪里、上一个任务做了什么，以及文件是否已被其他人修改。Research Agent Workspace 把文件领取、工作稿和交接记录放在同一个本地目录中。

## 五分钟快速入门

在仓库根目录或解压后的源码目录运行：

```console
python tools/build.py
python examples/run_demo.py .local/dist/raws.pyz --transcript
```

示例从三条虚构阅读时长开始。Analyst 发布笔记，Verifier 读取交接，然后模拟外部编辑，触发过期版本写入保护。Verifier 用新基线重新领取，保留外部修改并完成笔记。演示核验原始数据和派生笔记，最终为两个任务完成、一个任务按预期阻塞、零活动锁。示例产物保存在 Git 忽略的 `.local/`。

![实际 CLI 摘录，包含任务交接、冲突拦截、接续发布、两项资产核验和零活动锁](docs/media/terminal-demo.svg)

要新建自己的项目，可将本地构建的 `raws.pyz` 放在当前目录，也可从 [v0.1.0 发行页下载](https://github.com/xzq-les/research-agent-workspace/releases/tag/v0.1.0)：

```console
python raws.pyz --version
python raws.pyz --root study init
python raws.pyz --root study resume
```

[手动完成第一次交接](docs/guide.md#install-and-initialize) · [复现终端演示图](docs/demo.md)

运行过虚构示例或尝试过本地交接？欢迎在 [Issues](https://github.com/xzq-les/research-agent-workspace/issues) 说明运行环境、尝试的流程、成功或失败的步骤。请只使用虚构或脱敏示例。

## 系统架构

```mermaid
flowchart LR
    A["Codex 或其他助手"] --> C["raws 命令行"]
    B["Antigravity 或其他助手"] --> C
    subgraph W["同一个本地科研工作区"]
        S["共享上下文与任务笔记"]
        D["SQLite 任务、锁、发布、审查与资产记录"]
        T["任务工作稿与修改前副本"]
        F["科研文件与受保护的 raw/ 输入"]
    end
    C --> S
    C --> D
    C --> T
    C --> F
```

## 双 Agent 工作流程

```mermaid
flowchart TD
    A["Agent A 领取文件并编辑工作稿"] --> P["核对基线后发布"]
    P --> H["结案并写下交接"]
    H --> B["Agent B 恢复上下文并领取接续任务"]
    B --> V{"目标文件仍匹配基线？"}
    V -->|匹配| D["发布、结案并核验资产溯源"]
    V -->|发生改写| R["保留外部版本并将旧任务标记为阻塞"]
    R --> N["从当前文件重新领取并合并"]
    N --> V
```

| 核心能力 | 实际功能 |
| --- | --- |
| 任务与交接 | 持久化任务归属、前序任务链接、共享上下文、状态和锁查询 |
| 版本校验与发布 | 原子化领取多文件、工作稿、SHA-256 校验、修改前副本及恢复记录 |
| 科研溯源 | 输出和输入指纹、可用性标签、处理方法及版本漂移检查 |
| 审查记录 | 复核者填写结论，并将结论关联到发布文件的指纹 |

## 接入 Codex 和 Antigravity

1. 在 Codex 或 Antigravity 的 **Local** 模式中打开同一个科研目录。只保留一个活动根目录，避免终端默认进入其他工作区。
2. 在程序所在目录运行 `python raws.pyz instructions`，将生成的规则加入科研项目自己的 `AGENTS.md`，并替换为实际 Python 启动命令。终端从其他目录启动时显式指定 `--root`。
3. 每次任务以 `resume` 开始，以 `finish` 结案。首次交接时，让第二个会话确认实际工作目录，并按任务编号读取前序任务。 [接入细节](docs/guide.md#tool-adapters)

## 常见问题与边界

- **可以跨设备同步或调用模型 API 吗？** 本工具用于同一个可信的本地文件系统。模型会话、账号和跨设备同步由其他工具处理。
- **会自动同行评审吗？** 复核者提供结论，CLI 记录结论并绑定到具体发布版本。
- **锁能保护哪些操作？** Windows 写入已有文件时使用独占句柄。POSIX 锁是建议性锁，多个文件逐一发布。版本冲突和未完成的发布可以从任务记录查到。 [冲突与恢复指南](docs/guide.md#interrupted-publication)
- **Windows 出现 `WinError 206` 怎么办？** 请改用路径较短的工作区或解压目录。v0.1.0 在层级很深的目录运行演示时可能触及 Windows 路径长度限制。
- **验证了哪些平台？** [GitHub 托管 CI](https://github.com/xzq-les/research-agent-workspace/actions/runs/49278119580) 在 Windows、Ubuntu、macOS 的 Python 3.11 和 3.12 六种环境中均成功完成任务，执行单元测试、程序构建、发行检查和演示图一致性验证。此前本地 Windows 因环境拒绝创建硬链接而跳过对应测试。CI 成功不代表已验证所有文件系统或 Office 客户端。真实 Office 交互仍待验证。 [验收细节](docs/development-log.md#public-release-verification)

[架构详情](docs/architecture.md) · [路线图](ROADMAP.md) · [贡献指南](CONTRIBUTING.md) · [安全说明](SECURITY.md)
