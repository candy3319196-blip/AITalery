# wz_data/ —— WZ 解析产物目录（生成物，不进 git）

本目录内容全部由 `tools/wz_import/` 从客户端 WZ 文件生成，每台机器可重建：

| 产物 | 来源 |
|---|---|
| `maple.sqlite` | `py tools/wz_import/import_wz.py --ndjson out/wz.ndjson` |
| `out/` | `node tools/wz_import/dump.mjs <客户端目录>` 的 NDJSON/PNG 中间产物 |

- 客户端 WZ 文件本身**不进 git**（版权 + 体积），放在本机任意目录，路径只在解包命令里传一次。
- 如需跨机器共享 sqlite（避免每台机器重新解包），可自行放网盘/附件，勿提交到仓库。
- 表结构见 [docs/WZ数据设计.md](../docs/WZ数据设计.md) 与 `tools/wz_import/schema.sql`。
- 私服对数据的改动（倍率、刷怪点、传送门调整）**不改这里**，记入 `docs/知识库/`。
