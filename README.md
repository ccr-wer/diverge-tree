# dsh-skill-diverge-steps-tree

**发散 · 细化 · 动态工作树** —— 把一个模糊的想法，拆成一张可勾选进度的交互式步骤树。

先宽度优先发散枚举场景（角色 × 生命周期 × 异常三个切面），再把每个能力点细化为 3–8 步九列字段步骤（两维口径：**做/不做/预留 × 真实/回放/静态**），最后用自带生成器产出**自包含交互式 HTML 工作树**：四层可折叠、步骤勾选进度（localStorage 持久化、可导出/导入）、搜索自动展开、按口径着色、可打印。

对标开源 superpowers（brainstorm → writing-plans → executing-plans）与 plan-mode 的「先计划再执行」范式。关键差异：**不生成 Word/计划文档，只生成动态树图**——数据与视图分离，`tree.json` 可随时手改，HTML 由它重新生成。

> 打开 [`examples/cli-tool-tree.html`](examples/cli-tool-tree.html)（由 `examples/cli-tool-tree.json` 生成）即可看到最终产物长什么样：折叠、勾选、搜索、过滤、进度条。

## 包结构

```
dsh-skill-diverge-steps-tree/
├── index.js                  # DSH 插件入口：注册模型工具 + /diverge 命令
├── cordis.patch.yml          # DSH bundle 声明（insert { id, name }）
├── skills/diverge-steps-tree/# Agent Skills 标准技能（跨平台通用件）
│   ├── SKILL.md              #   三阶段工作流定义
│   ├── scripts/build_tree.py #   校验器 + 单文件 HTML 生成器（纯标准库）
│   └── references/schema.md  #   tree.json 数据规范
├── examples/                 # 示例数据与生成的 HTML
├── test/                     # 插件入口 mock 测试
└── PUBLISH.md                # 发布检查单
```

## 安装

### DSH（DeepSeek Harness）

本项目**不发布到 npm**，从 [GitHub Releases](https://github.com/ccr-wer/diverge-tree/releases) 下载 `dsh-skill-diverge-steps-tree-1.0.0.tgz` 挂载。

安装后 Agent 多出一个 `diverge_steps_tree` 模型工具，用户侧多出一条 `/diverge` 命令。挂载步骤见 `PUBLISH.md`：profile 的 `dependencies` 用 `file:<tgz 路径>` 指向下载的 tgz，`dsh.profile.bundles` 登记包名 `dsh-skill-diverge-steps-tree`，然后在 profile 目录 `npm install` 并重启（这里的 `npm install` 只是让 npm 建立本地链接，不需要访问 npm 源）。

### Codex

```bash
cp -r skills/diverge-steps-tree ~/.codex/skills/
```

之后在对话中用 `$diverge-steps-tree` 调用。

### Claude Code 及任何支持 Agent Skills 标准的宿主

```bash
cp -r skills/diverge-steps-tree ~/.claude/skills/   # Claude Code 示例
```

技能内容是标准 `SKILL.md`，不带任何宿主专属字段，复制到对应技能目录即可。

### WorkBuddy

把 `skills/diverge-steps-tree/` 整个目录复制到 `~/.workbuddy/skills/`。

## 使用

对 Agent 说一句自然语言即可：

> 用发散工作流拆解「社区适老化监测系统」，做成工作树

Agent 会依次执行三个阶段：

1. **发散**：按「角色 × 生命周期 × 异常」切面宽度优先枚举，汇总为 4–8 个分支 × 每支 3–6 个能力点，先给你确认（宁可多列，列完再剪）；
2. **细化**：每个能力点拆 3–8 步，每步九列字段（编号/名称/触发/角色/动作/实现/数据/异常/结论），结论用两维口径，禁止「部分覆盖」「视情况而定」这类模糊表述；
3. **生成**：把结果写成 `tree.json`，运行生成器产出自包含 HTML。

也可以跳过 Agent 手工使用：

```bash
python skills/diverge-steps-tree/scripts/build_tree.py examples/cli-tool-tree.json -o my_tree.html
```

生成器内置校验：编号唯一、口径合法取值、闭环检查（能力点末步必须追到终态）。数据不合法会精确报错并拒绝产出——树图永远由合法数据生成。

## 数据格式

完整规范见 [`skills/diverge-steps-tree/references/schema.md`](skills/diverge-steps-tree/references/schema.md)。要点：

- 顶层：`project` / `tagline` / `generated` / `branches[]`
- 分支：`id` / `name` / `note` / `capabilities[]`
- 能力点：`id`（建议 `FN-<分组>-<序号>`，全局唯一）/ `name` / `note` / `dim_a` / `dim_b` / `steps[]`
- 步骤：`id`（能力编号+两位序号）/ `name` / `trigger` / `actor` / `action` / `impl` / `data` / `error`；步骤级可用 `dim_a`/`dim_b` 覆盖能力点口径，不写则继承
- 两维口径合法取值：
  - `dim_a` 本期做不做：`做 / 不做 / 预留`
  - `dim_b` 演示到什么程度：`真实数据 / 假数据回放 / 仅界面静态展示 / 不适用`

改 JSON 后重跑生成器即可，HTML 永远是派生物。

## 开发与测试

```bash
node --check index.js          # 入口语法
node test/entry.test.mjs       # 注册行为与工具返回（mock ctx）
python skills/diverge-steps-tree/scripts/build_tree.py examples/cli-tool-tree.json -o _smoke.html
```

环境要求：Node ≥ 20（仅 DSH 插件外壳需要）、Python ≥ 3.8（生成器，纯标准库）。

## 设计说明

- **为什么产物是树图而不是计划文档**：文档是一次性的，树是活的——步骤可勾选、进度可积累、缺口一眼可见（未定义节点红色标注），适合作为长周期项目的执行底账。
- **为什么两维口径**：「做不做」和「演示到什么程度」是两个独立决策，揉在一个括号里必然自相矛盾；拆开后每个功能点都有唯一、可审计的取值。
- **为什么校验器挡在生成前面**：图的欺骗性远大于表格——数据错了图照样好看，所以非法数据宁可报错也不出图。

## 来源与署名

工作流沉淀自「静默守望」项目（社区适老化无感监测与两级管理系统）的场景发散与 254 步细化实践。

## License

[MIT](LICENSE)
