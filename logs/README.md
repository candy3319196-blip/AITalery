# logs — 运行日志与回放

| 文件 | 含义 |
|---|---|
| `status.json` | 机器人实时状态（AI 侧监控） |
| `run-<ts>-<taskid>.jsonl` | 任务执行日志，每步一行 |
| `alert-<ts>.json` | 异常告警（机器人停下等人工） |
| `replays/` | 关键帧截图回放 |

注：本目录为运行时产物，`README.md` 之外的内容可随时清理。
