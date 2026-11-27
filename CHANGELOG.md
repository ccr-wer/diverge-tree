# 变更日志

本项目的所有重要变更都记录在本文件。

格式参考 Keep a Changelog，版本号遵循语义化版本。

## [1.0.0] - 2026-11-26

### 新增

- 三阶段工作流（发散 → 细化 → 动态工作树）的完整技能定义 `SKILL.md`
- 校验器 + 单文件 HTML 生成器 `build_tree.py`（纯 Python 标准库，离线可用）
- `tree.json` 数据规范 `references/schema.md`
- DSH 插件外壳：模型工具 `diverge_steps_tree` 与人类命令 `/diverge`
- 示例数据 `examples/cli-tool-tree.json` 及其生成的 HTML 工作树
- 插件入口 mock 测试 `test/entry.test.mjs`
