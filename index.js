// dsh-skill-diverge-steps-tree — 发散-细化-动态工作树技能插件
//
// 机制对齐官方 feature→mechanism 表（docs/cookbook/extension-cookbook.md）：
//   Skills = section + tool registration；调用时 inject() 技能内容。
// 本插件把 skills/diverge-steps-tree/SKILL.md 的三阶段工作流作为模型工具
// diverge_steps_tree 的结果注入（模型拿到指令后按流程执行），另提供 /diverge
// 人类命令输出用法。注册写法对齐本机已装插件 dsh-github-flow 的实测约定：
//   - ctx.tools.register({ name, description, parameters: JSON-Schema, execute })
//   - ctx.commands.register({ name, description, handler({ rawInput }) })
// 两个接缝都做防御式探测，任一缺失不影响另一接缝与技能文件本身。

import { readFileSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

export const name = 'diverge-steps-tree'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const SKILL_PATH = path.join(__dirname, 'skills', 'diverge-steps-tree', 'SKILL.md')

function loadSkillText() {
  try {
    return readFileSync(SKILL_PATH, 'utf8').trim()
  } catch {
    return ''
  }
}

function createDivergeTool() {
  return {
    name: 'diverge_steps_tree',
    description:
      '把一个项目/产品/需求发散枚举场景并拆成详细步骤，最终生成动态工作树图（自包含交互式 HTML）。' +
      '当用户要求「发散」「工作分解」「步骤树/任务树/工作树图」「项目拆解」「看清每步进度」时调用本工具' +
      '获取完整三阶段工作流指令，然后严格按指令执行（阶段间需用户确认）。',
    parameters: {
      type: 'object',
      properties: {
        topic: {
          type: 'string',
          description: '要发散拆解的项目主题或需求描述',
        },
      },
      required: ['topic'],
    },
    async execute({ topic } = {}) {
      const skill = loadSkillText()
      if (!skill) {
        return '技能文件缺失：skills/diverge-steps-tree/SKILL.md 未随包安装，请检查插件完整性。'
      }
      return [
        `# 本次主题：${(topic || '（未提供）').trim()}`,
        '',
        '请严格按以下工作流执行，产出 tree.json 与 HTML 工作树两样，不生成任何 Word/PDF/计划文档：',
        '',
        skill,
      ].join('\n')
    },
  }
}

export function apply(ctx) {
  // 模型工具：发散工作流注入
  if (ctx?.tools && typeof ctx.tools.register === 'function') {
    ctx.tools.register(createDivergeTool())
  }

  // 人类 Slash 命令：/diverge <主题>
  if (ctx?.commands && typeof ctx.commands.register === 'function') {
    ctx.commands.register({
      name: 'diverge',
      description: '发散当前主题并生成动态工作树（diverge-steps-tree）',
      async handler({ rawInput } = {}) {
        const lines = [
          '### diverge-steps-tree 使用方式',
          '',
          '直接对 Agent 说：**用发散工作流拆解「<你的主题>」，做成工作树**。',
          'Agent 会调用 diverge_steps_tree 工具获取三阶段工作流，依次完成：',
          '',
          '1. **发散**：按「角色 × 生命周期 × 异常」切面枚举，4–8 个分支 × 3–6 个能力点，先给你确认',
          '2. **细化**：每个能力点 3–8 步、九列字段、两维口径（做/不做/预留 × 真实/回放/静态）',
          '3. **生成**：运行 scripts/build_tree.py 产出 tree.json + 自包含 HTML 工作树',
          '',
          '树图支持折叠、勾选进度（浏览器本地保存）、搜索过滤、按口径着色。',
          '',
        ]
        const topic = (rawInput || '').trim()
        if (topic) lines.push(`本次输入的主题：${topic}`, '', '请在对话里让我开始拆解这个主题。')
        return lines.join('\n')
      },
    })
  }
}
