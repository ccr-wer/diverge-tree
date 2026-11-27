# 工作树数据 schema（tree.json）

唯一数据源。阶段 2 结束后按本格式写 JSON，阶段 3 的 `build_tree.py` 只认这个格式。

## 顶层结构

```json
{
  "project": "项目名（树图大标题）",
  "tagline": "一句话定位（≤30字）",
  "generated": "YYYY-MM-DD",
  "branches": [ /* 4–8 个一级分支 */ ]
}
```

## branch（分支，树第 2 层）

```json
{
  "id": "B1",
  "name": "分支名（≤15字）",
  "note": "一行说明（≤15字）",
  "capabilities": [ /* 3–6 个能力点 */ ]
}
```

## capability（能力点，树第 3 层）

```json
{
  "id": "FN-AL-01",
  "name": "能力名（≤20字）",
  "note": "一行说明（≤20字）",
  "dim_a": "做 | 不做 | 预留",
  "dim_b": "真实数据 | 假数据回放 | 仅界面静态展示 | 不适用",
  "steps": [ /* 3–8 个步骤 */ ]
}
```

- `dim_a`/`dim_b` 为能力点整体口径；步骤级可单独覆盖（不写则继承能力点）。
- 建议口径：id 中 `<分组>` 用两字母缩写，如 AL=处置链路、L1=第一级管理、L2D=二级日常、L2W=二级预警。

## step（步骤，树第 4 层，九列字段）

```json
{
  "id": "FN-AL-01-01",
  "name": "步骤名",
  "trigger": "触发条件",
  "actor": "执行角色",
  "action": "系统动作",
  "impl": "技术实现方式",
  "data": "数据/接口",
  "error": "异常分支（必须指向明确处理者或升级路径，不许写空话）",
  "dim_a": "（可选，覆盖能力点取值）",
  "dim_b": "（可选，覆盖能力点取值）"
}
```

## 硬性校验规则（build_tree.py 会强制检查，不过不生成）

1. `project`、`branches`、`capabilities`、`steps` 均非空；`name` 均非空。
2. 所有 id 全局唯一（branch/capability/step 一起查重）。
3. step id 必须以其所属 capability id 为前缀（如 FN-AL-01-01 ∈ FN-AL-01）。
4. `dim_a` / `dim_b` 只允许上表合法取值；缺省的 step 继承所属 capability。
5. 每个能力点 steps 数量 3–8；越界报错（刻意超出时在 JSON 加 `"allow_step_overflow": true` 顶层字段可放行为警告）。
6. 每个分支 capabilities 数量 3–6（越界仅警告，不阻断）。

## 最小示例

```json
{
  "project": "示例项目",
  "tagline": "一句话说明这个项目是什么",
  "generated": "2026-11-26",
  "branches": [
    {
      "id": "B1",
      "name": "告警处置",
      "note": "一条告警的完整旅程",
      "capabilities": [
        {
          "id": "FN-AL-01",
          "name": "事件统一生成",
          "note": "所有异常入口唯一",
          "dim_a": "做",
          "dim_b": "假数据回放",
          "steps": [
            {
              "id": "FN-AL-01-01",
              "name": "接收异常信号",
              "trigger": "感知层输出异常",
              "actor": "系统",
              "action": "写入事件并生成编号",
              "impl": "回放数据注入",
              "data": "事件表",
              "error": "信号缺失时丢弃并记录来源",
              "dim_a": "做",
              "dim_b": "假数据回放"
            },
            {
              "id": "FN-AL-01-02",
              "name": "生成事件记录",
              "trigger": "信号校验通过",
              "actor": "系统",
              "action": "落库并打演示标识",
              "impl": "演示数据带标识字段",
              "data": "事件表",
              "error": "落库失败重试三次后告警给总监"
            },
            {
              "id": "FN-AL-01-03",
              "name": "进入待去重队列",
              "trigger": "事件落库成功",
              "actor": "系统",
              "action": "投递给去重分级",
              "impl": "队列投递",
              "data": "去重队列",
              "error": "投递失败重试后转人工"
            }
          ]
        }
      ]
    }
  ]
}
```

## 进度备份文件（HTML「导出进度」按钮产出，非本 schema 的一部分）

```json
{ "project": "项目名", "exported": "ISO时间", "done": ["FN-AL-01-01", "..."] }
```
