-- WZ 数据资产表结构（与 docs/WZ数据设计.md 一致）
-- 由 tools/wz_import/import_wz.py 建表并灌入；查询 API 见 bot/world/loader.py

PRAGMA journal_mode = WAL;

CREATE TABLE IF NOT EXISTS maps (
  map_id INTEGER PRIMARY KEY,
  name TEXT,                -- String.wz mapName
  street TEXT,              -- String.wz streetName
  category TEXT,            -- 地图分类（人工/知识库后补）
  min_level INTEGER,        -- 人工/知识库后补
  return_map INTEGER        -- info/returnMap
);

CREATE TABLE IF NOT EXISTS footholds (
  map_id INTEGER, id INTEGER,
  x1 INTEGER, y1 INTEGER, x2 INTEGER, y2 INTEGER,
  layer INTEGER, prev INTEGER, next INTEGER,
  PRIMARY KEY (map_id, id)
);
CREATE INDEX IF NOT EXISTS idx_footholds_map ON footholds(map_id);

CREATE TABLE IF NOT EXISTS portals (
  map_id INTEGER, seq INTEGER,
  name TEXT, type INTEGER,  -- 0=spawn 2=visible 7=invisible 10=script ...
  x INTEGER, y INTEGER,
  to_map INTEGER, to_portal TEXT,
  PRIMARY KEY (map_id, seq)
);
CREATE INDEX IF NOT EXISTS idx_portals_map ON portals(map_id);

CREATE TABLE IF NOT EXISTS ropes (
  map_id INTEGER, id INTEGER, x INTEGER, y1 INTEGER, y2 INTEGER, layer INTEGER,
  PRIMARY KEY (map_id, id)
);

CREATE TABLE IF NOT EXISTS ladders (
  map_id INTEGER, id INTEGER, x INTEGER, y1 INTEGER, y2 INTEGER,
  PRIMARY KEY (map_id, id)
);

CREATE TABLE IF NOT EXISTS life (
  map_id INTEGER, type TEXT, id INTEGER,  -- type: m=怪物 n=NPC
  name TEXT, x INTEGER, y INTEGER, fh INTEGER,
  cy INTEGER, rx0 INTEGER, rx1 INTEGER, mobtime INTEGER,
  PRIMARY KEY (map_id, type, id)
);
CREATE INDEX IF NOT EXISTS idx_life_map ON life(map_id, type);

CREATE TABLE IF NOT EXISTS mobs (
  mob_id INTEGER PRIMARY KEY,
  name TEXT, level INTEGER, hp INTEGER, exp INTEGER,
  undead INTEGER, boss INTEGER
);

-- 怪物出没地图(foundAt, 无坐标; 坐标版在 life 表)
CREATE TABLE IF NOT EXISTS mob_maps (
  mob_id INTEGER, map_id INTEGER,
  PRIMARY KEY (mob_id, map_id)
);
CREATE INDEX IF NOT EXISTS idx_mob_maps_map ON mob_maps(map_id);

CREATE TABLE IF NOT EXISTS npcs (
  npc_id INTEGER PRIMARY KEY, name TEXT
);

CREATE TABLE IF NOT EXISTS skills (
  skill_id INTEGER PRIMARY KEY,
  job TEXT, name TEXT, max_level INTEGER
);

CREATE TABLE IF NOT EXISTS quests (
  quest_id INTEGER PRIMARY KEY, name TEXT,
  requirements_json TEXT, rewards_json TEXT
);

CREATE TABLE IF NOT EXISTS map_edges (
  from_map INTEGER, portal TEXT, to_map INTEGER, cost REAL DEFAULT 1.0
);
CREATE INDEX IF NOT EXISTS idx_edges_from ON map_edges(from_map);

-- String.wz 名称文本（kind: Map/Mob/Npc/Skill/Item）
CREATE TABLE IF NOT EXISTS strings (
  kind TEXT, id INTEGER, field TEXT, value TEXT,
  PRIMARY KEY (kind, id, field)
);
