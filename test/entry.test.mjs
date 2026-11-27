// 插件入口测试：用 mock ctx 验证注册行为与工具返回。
// 运行：node test/entry.test.mjs
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'

const require = createRequire(import.meta.url)
const pkg = require('../package.json')
const mod = await import(`file://${join(dirname(fileURLToPath(import.meta.url)), '..').replace(/\\/g, '/')}/index.js`)

let failed = 0
function check(name, cond) {
  console.log(`${cond ? 'PASS' : 'FAIL'}  ${name}`)
  if (!cond) failed++
}

// 1. 模块形状：Cordis 约定
check('export const name 与 cordis.patch.yml 的 insert.id 一致',
  mod.name === 'diverge-steps-tree')
const patch = readFileSync(new URL('../cordis.patch.yml', import.meta.url), 'utf8')
check('cordis.patch.yml 声明了 id: diverge-steps-tree',
  patch.includes('id: diverge-steps-tree'))
check('cordis.patch.yml 的 name 为包名', patch.includes(`name: ${pkg.name}`))
check('导出 apply 函数', typeof mod.apply === 'function')

// 2. mock ctx：工具与命令注册
const captured = { tools: [], commands: [] }
const ctx = {
  tools: { register(t) { captured.tools.push(t) } },
  commands: { register(c) { captured.commands.push(c) } },
}
mod.apply(ctx)
check('注册了 1 个模型工具', captured.tools.length === 1)
check('注册了 1 个人类命令', captured.commands.length === 1)

const tool = captured.tools[0]
check('工具名为 diverge_steps_tree', tool.name === 'diverge_steps_tree')
check('工具有描述', typeof tool.description === 'string' && tool.description.length > 10)
check('参数 schema 要求 topic', tool.parameters?.required?.includes('topic'))

const r1 = await tool.execute({ topic: '智慧社区' })
check('工具返回包含工作流标题', r1.includes('发散 → 细化 → 动态工作树'))
check('工具返回透传主题', r1.includes('智慧社区'))
check('工具返回包含 SKILL.md 全文', r1.includes('阶段 1：发散'))

const r2 = await tool.execute({})
check('缺参时给出兜底文案', r1.length > 0 && r2.includes('（未提供）'))

// 3. 技能文件随包完整性
const skill = readFileSync(new URL('../skills/diverge-steps-tree/SKILL.md', import.meta.url), 'utf8')
check('SKILL.md 存在且非空', skill.length > 500)
const gen = readFileSync(new URL('../skills/diverge-steps-tree/scripts/build_tree.py', import.meta.url), 'utf8')
check('build_tree.py 存在且非空', gen.length > 1000)
const schema = readFileSync(new URL('../skills/diverge-steps-tree/references/schema.md', import.meta.url), 'utf8')
check('schema.md 存在且非空', schema.length > 500)

// 4. 命令处理器
const cmd = captured.commands[0]
check('命令名为 diverge', cmd.name === 'diverge')
const c1 = await cmd.handler({ rawInput: '测试主题' })
check('命令返回含用法与主题', c1.includes('diverge-steps-tree') && c1.includes('测试主题'))

if (failed > 0) {
  console.error(`\n${failed} 项未通过`)
  process.exit(1)
}
console.log('\n全部通过')
