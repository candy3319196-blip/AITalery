# WZ 数据资产设计（wz_data/）

阶段 0 从客户端 WZ 文件离线解析，产出 `wz_data/maple.sqlite`（+ JSON 导出），供 `bot/world/` 查询。
解析工具：HaRepacker / WzComparerR2 导出 XML，或 Python WZ 解析库；**私服改动需人工核对后覆盖**。

## 表结构（草稿）

```sql
-- 地图
maps(map_id INTEGER PRIMARY KEY, name TEXT, street TEXT, category TEXT, min_level INTEGER)

-- 平台（foothold，地图几何核心）
footholds(map_id INT, id INT, x1 INT, y1 INT, x2 INT, y2 INT, layer INT)

-- 传送门（跨图导航的关键）
portals(map_id INT, name TEXT, type INT, x INT, y INT, to_map INT, to_portal TEXT, script TEXT)

-- 绳索 / 梯子（爬升路径）
ropes(map_id INT, id INT, x INT, y1 INT, y2 INT, layer INT)
ladders(map_id INT, id INT, x INT, y1 INT, y2 INT)

-- 刷怪点与 NPC 站位
life(map_id INT, type TEXT, id INT, name TEXT, x INT, y INT, fh INT, mobtime INT)

-- 怪物 / NPC / 技能 / 任务（基础数据）
mobs(mob_id INT PRIMARY KEY, name TEXT, level INT, hp INT, exp INT, undead INT)
npcs(npc_id INT PRIMARY KEY, name TEXT, script TEXT)
skills(skill_id INT PRIMARY KEY, name TEXT, max_level INT)
quests(quest_id INT PRIMARY KEY, name TEXT, requirements_json TEXT, rewards_json TEXT)

-- 地图连通图（导航：Dijkstra/BFS 的边）
map_edges(from_map INT, portal TEXT, to_map INT, cost REAL)
```

## 使用约定

- `bot/world/` 提供查询 API：`get_map(id)`、`footholds(map)`、`portals(map)`、`route(from_map, to_map)`。
- 平台可达图在阶段 2 由 footholds 构建；跳跃可行性与角色跳跃高度用实测数据校准。
- 私服改动（刷怪率、传送门调整、自制地图）单独记入 `docs/知识库/地图与怪物要点.md`，不直接改 WZ 原始导出。
