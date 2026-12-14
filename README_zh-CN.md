# Research Agent Workspace

[English](README.md) · [使用指南](docs/guide.md) · [技术架构](docs/architecture.md)

让多个 AI 助手在同一个本地目录接续科研工作。助手领取指定文件，编辑工作稿，校验版本后发布，留下后续会话能直接读取的交接。适用于文献笔记、派生数据、图表和论文修订。

运行需要自带 SQLite 的 Python 3.11 或更新版本。可以直接使用单文件程序，无需 Python 第三方库、API 密钥或后台进程。

## 运行虚构示例

```console
python tools/build.py
python examples/run_demo.py .local/dist/raws.pyz
```

示例生成三条虚构阅读时长。一个执行者发布统计笔记，第二个读取交接并补充样本数，复核者对特定版本记录审查，程序最后校验资产和锁。所有产物留在被 Git 忽略的 `.local/`。

## 创建自己的工作区

```console
python .local/dist/raws.pyz --root .local/my-study init
python .local/dist/raws.pyz --root .local/my-study resume
python .local/dist/raws.pyz instructions
```

将生成的 `raws.pyz` 复制到所需位置即可在独立环境运行。把 `instructions` 生成的规则加入目标项目规则，并替换为实际 CLI 启动方式。项目背景、证据边界和待办可记录在本地 `.raws/context.md`。

0.1.0 提供任务锁、预发布版本校验、历史副本、故障恢复、任务交接、科研资产登记和针对具体文件版本的复核记录。Windows 使用独占文件句柄，POSIX 使用建议性锁。当前实测覆盖和待验证平台见[开发记录](docs/development-log.md)。使用细节见[指南](docs/guide.md)，待开发事项见[路线图](ROADMAP.md)。
