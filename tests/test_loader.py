import sqlite3
import unittest

from bot.world import loader

SCHEMA = """
CREATE TABLE maps (map_id INTEGER PRIMARY KEY, name TEXT, street TEXT, category TEXT, min_level INTEGER);
CREATE TABLE portals (map_id INT, name TEXT, type INT, x INT, y INT, to_map INT, to_portal TEXT, script TEXT);
CREATE TABLE life (map_id INT, type TEXT, id INT, name TEXT, x INT, y INT, fh INT, mobtime INT);
CREATE TABLE map_edges (from_map INT, portal TEXT, to_map INT, cost REAL);
"""


def make_db():
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA)
    conn.executemany(
        "INSERT INTO map_edges VALUES (?, ?, ?, ?)",
        [(1, "right", 2, 1.0), (2, "right", 3, 1.0), (2, "top", 4, 9.0)],
    )
    conn.executemany(
        "INSERT INTO portals VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (1, "sp", 2, 100, 200, 2, "sp", None),
            (2, "sp", 2, 100, 200, 3, "sp", None),
            (2, "pt", 3, 500, 100, 4, "sp", None),
        ],
    )
    conn.executemany(
        "INSERT INTO life VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (2, "mob", 100100, "绿水灵", 300, 150, 5, 8),
            (2, "npc", 9200000, "希娜", 50, 200, 0, 0),
        ],
    )
    return conn


class TestLoader(unittest.TestCase):
    def setUp(self):
        self.conn = make_db()

    def test_load_graph_and_route(self):
        g = loader.load_graph(self.conn)
        cost, path = g.route(1, 3)
        self.assertEqual(cost, 2.0)
        self.assertEqual(path, [1, 2, 3])
        cost, steps = g.route_with_portals(1, 4)
        self.assertEqual(cost, 10.0)
        self.assertEqual(steps, [(1, "right", 2), (2, "top", 4)])

    def test_portal_info(self):
        portals = loader.portal_info(self.conn, 2)
        self.assertEqual(len(portals), 2)
        self.assertEqual(portals[0]["name"], "sp")
        self.assertEqual(portals[1]["to_map"], 4)

    def test_life_on_map_filters_kind(self):
        mobs = loader.life_on_map(self.conn, 2, "mob")
        npcs = loader.life_on_map(self.conn, 2, "npc")
        self.assertEqual([m["name"] for m in mobs], ["绿水灵"])
        self.assertEqual([n["name"] for n in npcs], ["希娜"])
        self.assertEqual(loader.life_on_map(self.conn, 999, "mob"), [])

    def test_load_graph_from_path(self):
        import tempfile
        from pathlib import Path

        tmp = Path(tempfile.mkdtemp()) / "t.sqlite"
        self.conn2 = sqlite3.connect(str(tmp))
        self.conn2.executescript(SCHEMA)
        self.conn2.execute("INSERT INTO map_edges VALUES (7, 'p', 8, 2.0)")
        self.conn2.commit()
        self.conn2.close()
        g = loader.load_graph(tmp)
        self.assertEqual(g.route(7, 8), (2.0, [7, 8]))


if __name__ == "__main__":
    unittest.main()
