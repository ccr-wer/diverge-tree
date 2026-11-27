# 发布检查单（PUBLISH.md）

本项目**不发布到 npm**，通过 GitHub Releases 分发 tgz 包。发布前逐项过一遍。

## 一、发布前必改 / 核对

1. **package.json 仓库信息**：`repository`、`homepage`、`bugs` 三处应指向 `https://github.com/ccr-wer/diverge-tree`。
2. **LICENSE 版权行**：与 GitHub 仓库里已有的 MIT LICENSE 保持一致（`Copyright (c) 2026 ccr-wer`）。
3. **版本号**：首次发布 `v1.0.0`，之后遵循语义化版本（破坏性变更升主版本）。

## 二、发布前验证

```bash
# 入口语法与注册行为
node --check index.js
node test/entry.test.mjs

# 生成器端到端（示例数据 → HTML）
python skills/diverge-steps-tree/scripts/build_tree.py examples/cli-tool-tree.json -o _smoke.html
# 打开 _smoke.html 确认树图正常，然后删除

# 核对 tgz 清单
npm pack --dry-run
```

tgz 清单必须包含：`index.js`、`cordis.patch.yml`、`skills/` 三件套、`examples/`、`README.md`、`LICENSE`、`CHANGELOG.md`。

## 三、发布到 GitHub Release

```bash
# 1. 生成 tgz
npm pack     # 产出 dsh-skill-diverge-steps-tree-1.0.0.tgz

# 2. 打 tag 并推送
git tag v1.0.0
git push origin v1.0.0

# 3. 建 Release，把 tgz 作为附件上传
gh release create v1.0.0 dsh-skill-diverge-steps-tree-1.0.0.tgz \
  --repo ccr-wer/diverge-tree --title "v1.0.0" --notes-file CHANGELOG.md
```

## 四、发布后

- Topics 已打：`dsh-plugin`、`agent-skills`、`workflow`、`skill`、`task-tree`、`mindmap`、`plan-and-execute`。
- 开发者按 README 里对应平台的段落安装；DSH 用户下载 Release 的 tgz 挂载。

## 五、给想挂到本机桌面端的用户（未走市场时）

桌面端挂载用 GitHub Release 分发的 tgz 包（与本机已成功挂载的插件同款方式）：

1. 得到包：从 [GitHub Releases](https://github.com/ccr-wer/diverge-tree/releases) 下载 `dsh-skill-diverge-steps-tree-1.0.0.tgz`；
2. 在桌面端所用 profile 的 `package.json` 的 `dependencies` 增加：`"dsh-skill-diverge-steps-tree": "file:<tgz 绝对路径>"`；
3. 在同文件的 `dsh.profile.bundles` 数组追加包名 `"dsh-skill-diverge-steps-tree"`；
4. 在 profile 目录执行 `npm install`（让链接与锁文件真正落地，缺这步不会生效；不需要访问 npm 官方源）；
5. 重启桌面端验证。

> 注意：改的是**你的桌面端实际在用的那个 profile**，不要照搬示例里的目录名。不确定时看已装插件在哪个 profile 的 `node_modules` 里。

## 六、关于跨平台的 Codex / WorkBuddy / Claude Code

这些平台不需要 tgz，也不读 DSH 的外壳代码——直接从仓库复制 `skills/diverge-steps-tree/` 到各自技能目录即可（命令见 README）。**一份技能内容，多处安装**，不要在仓库里放多份副本。
