# AI MapleStory — 冒险岛 v083 通用 AI 智能体

对冒险岛 **v083 私服**的通用自动化智能体：自动打怪 / 特定任务 / 固定副本。

- **技术路线**：A —— 纯视觉 + 模拟按键（已定）
- **起步形态**：半自动 —— AI 下指令，机器人执行，异常停下等人工（已定）
- **开发环境**：本机 Windows；机器人是独立 Python 程序，AI 会话（DSH）负责设计、迭代、指挥与监控

## 当前状态（2026-11-27）

- [x] 蓝皮书 v0.1 — [docs/蓝皮书.md](docs/蓝皮书.md)
- [x] 项目骨架 + 指挥通道契约 + 任务 DSL 设计
- [x] 指挥通道执行链 dry-run 可跑通（planner/executor + predicates + safety/guard + control/keys，含单元测试）
- [ ] 阶段 0：等待用户提供服务器/角色信息与截图（见 [docs/阶段0信息清单.md](docs/阶段0信息清单.md)）
- [ ] 阶段 1：感知与执行 MVP（原地打怪 + 自动吃药）

## 目录

```
docs/                 蓝皮书、任务DSL设计、知识库（服务器规则/地图要点）
bot/                  机器人程序（perception/world/control/planner/safety）
inbox/                指挥通道：AI 写任务 JSON，机器人顺序执行
tasks/                任务/副本脚本（DSL 实例）
assets/               截图样本库与 UI 模板
wz_data/              WZ 解析产物（阶段 0 起积累）
logs/                 运行日志、status.json、告警与回放
```

## 快速开始（占位）

```powershell
powershell -ExecutionPolicy Bypass -File scripts\selfcheck.ps1   # 新机器一键自检+装依赖
python bot/main.py                                  # dry-run：扫描 inbox 并执行第一个任务
python bot/main.py --task tasks\example.kill-task.json  # 直接执行指定任务
python -m unittest discover -s tests -v             # 跑单元测试
```

- 当前默认 **dry-run**：动作只记录不发出；`--live` 才真实按键（需先 `pip install -r bot/requirements.txt`）。
- 任务脚本格式见 [docs/任务DSL设计.md](docs/任务DSL设计.md)；执行器已实现 check/wait/rest/use/buff/kill，其余 op 阶段 2+ 接入。
- Web 控制台：`pip install -r web/requirements.txt && python -m web.app` → http://本机IP:8800（远程访问走 Tailscale，见 [docs/云端部署与Web控制台.md](docs/云端部署与Web控制台.md)）。

## 核心文档

- [docs/蓝皮书.md](docs/蓝皮书.md) — 总体设计
- [蓝皮书_冒险岛AI智能体.md](蓝皮书_冒险岛AI智能体.md) — 蓝皮书 v2.0(含调研/选型/路线图)
- [docs/进度快照.md](docs/进度快照.md) — 当前进度与恢复清单(换机器必看)
- [docs/云端部署与Web控制台.md](docs/云端部署与Web控制台.md) — 家里机器当私有云 + 远程安排任务
- [docs/阶段0信息清单.md](docs/阶段0信息清单.md) — 需要用户提供什么
- [docs/任务DSL设计.md](docs/任务DSL设计.md) — 任务脚本格式
- [docs/WZ数据设计.md](docs/WZ数据设计.md) — WZ 数据资产表结构
- [docs/知识库/](docs/知识库/) — 服务器规则 / 客户端数据解析 / 跑环任务 / Boss档案模板
- [inbox/README.md](inbox/README.md) — 半自动指挥通道契约
