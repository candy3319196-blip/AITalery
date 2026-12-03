# 任务 DSL 设计（草稿 v0.1）

> 半自动形态的指挥契约：AI 把自然语言任务翻译成本文定义的 JSON 任务脚本，放入 `inbox/`；
> 机器人按步骤顺序执行，每步支持超时、重试与前置条件。执行器自阶段 1 起逐步实现各 `op`。

## 1. 命令结构

```json
{
  "id": "唯一标识",
  "name": "人类可读名称",
  "steps": [ { "op": "...", "...": "..." } ]
}
```

## 2. 操作原语 op

| op | 关键参数 | 说明 | 实现阶段 |
|---|---|---|---|
| `check` | condition | 断言状态（血蓝/地图/背包） | 1 |
| `buff` | skill, when | 上增益并维持循环 | 1 |
| `kill` | mob, count, map | 在指定地图打 N 只怪 | 1（原地）→ 3（寻怪） |
| `use` | item, when | 吃药/道具，如 `when: "hp<60%"` | 1 |
| `rest` | seconds | 原地休息/坐椅子 | 1 |
| `wait` | seconds | 延时 | 1 |
| `collect` | item, count | 捡取掉落 | 2 |
| `move` | map, portal | 地图内移动 / 进传送门跨图 | 2 |
| `goto_npc` | npc, map | 走到 NPC 身边 | 2 |
| `talk` | option | NPC 对话并选择选项（OCR） | 3 |
| `accept_quest` / `complete_quest` | quest | 接/交任务 | 3~4 |
| `dungeon` | script | 执行 `tasks/dungeon/<脚本>.json` 副本脚本 | 4 |

## 3. 通用步骤字段

| 字段 | 说明 | 默认 |
|---|---|---|
| `when` | 前置条件表达式，不满足则跳过 | 无 |
| `timeout` | 单步超时（秒），超时视为失败 | 60 |
| `retry` | 失败重试次数 | 2 |
| `on_fail` | 失败处置：`stop`（停下等人工）/ `skip` / `goto_step` | stop |

## 4. 条件表达式（草稿）

变量：`hp` / `mp` / `exp` / `map` / `pos` / `item_count(物品)` / `buff_active(技能)` / `mob_visible(怪物)`
运算符：`> < >= <= == != and or not`
例：`hp<60%`、`map == '训练场I' and buff_active(圣甲术)`

## 5. 示例

见 [tasks/example.kill-task.json](../tasks/example.kill-task.json)。

## 6. 后续演进

- **任务链（阶段 4）**：任务数据从 `Quest.wz` 提取，AI 据此生成步骤序列并叠加私服改动。
- **副本脚本（阶段 4）**：`dungeon` op 指向 `tasks/dungeon/<副本名>.json`，内部可嵌套 wave/boss/loot 步骤。
- **回放与审计**：每步执行结果写 `logs/run-*.jsonl`，AI 侧可复盘。
