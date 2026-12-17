"""OmniVal inventory tied to existing VELA missions. No remote lookups."""
from contextlib import closing
import sqlite3

CONDITIONS = ("unknown", "new", "good", "fair", "repair", "retired")


def _text(value, limit=200):
    if (not isinstance(value, str) or not value.strip() or len(value) > limit
            or any(ord(char) < 32 for char in value)):
        raise ValueError("Invalid inventory text")
    return value


def _connect(path):
    db = sqlite3.connect(path)
    db.execute("PRAGMA foreign_keys=ON")
    return db


def _mission(db, workspace, mission):
    row = db.execute("SELECT goal,status FROM missions WHERE workspace=? AND id=?",
                     (_text(workspace), _text(mission))).fetchone()
    if not row:
        raise ValueError("Unknown mission in this workspace")
    return row


class Inventory:
    def __init__(self, path):
        self.path = path
        with closing(_connect(path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS assets (
                workspace TEXT NOT NULL, mission TEXT NOT NULL, id TEXT NOT NULL,
                label TEXT NOT NULL, parent TEXT, condition TEXT NOT NULL,
                PRIMARY KEY(workspace,mission,id),
                FOREIGN KEY(workspace,mission) REFERENCES missions(workspace,id),
                FOREIGN KEY(workspace,mission,parent) REFERENCES assets(workspace,mission,id),
                CHECK(parent IS NULL OR id<>parent))""")
            db.execute("""CREATE TABLE IF NOT EXISTS estimates (
                seq INTEGER PRIMARY KEY AUTOINCREMENT, workspace TEXT NOT NULL, mission TEXT NOT NULL,
                asset TEXT NOT NULL, usd_cents INTEGER NOT NULL CHECK(usd_cents>=0),
                source TEXT NOT NULL, recorded TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(workspace,mission,asset) REFERENCES assets(workspace,mission,id))""")
            db.execute("""CREATE INDEX IF NOT EXISTS estimate_history
                ON estimates(workspace,mission,asset,seq)""")

    def add_asset(self, workspace, mission, key, label, *, parent=None, condition="unknown"):
        _text(key)
        _text(label, 300)
        if condition not in CONDITIONS:
            raise ValueError("Invalid condition")
        with closing(_connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            _mission(db, workspace, mission)
            # New assets only point to existing parents. Parent links are immutable.
            if parent is not None and not db.execute(
                    "SELECT 1 FROM assets WHERE workspace=? AND mission=? AND id=?",
                    (workspace, mission, _text(parent))).fetchone():
                raise ValueError("Missing parent in this mission")
            db.execute("INSERT INTO assets VALUES(?,?,?,?,?,?)",
                       (workspace, mission, key, label, parent, condition))

    def estimate(self, workspace, mission, key, usd_cents, source):
        if type(usd_cents) is not int or not 0 <= usd_cents <= 10**14:
            raise ValueError("Use nonnegative integer USD cents")
        with closing(_connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            _mission(db, workspace, mission)
            if not db.execute("SELECT 1 FROM assets WHERE workspace=? AND mission=? AND id=?",
                              (workspace, mission, _text(key))).fetchone():
                raise ValueError("Unknown asset in this mission")
            db.execute("""INSERT INTO estimates(workspace,mission,asset,usd_cents,source)
                          VALUES(?,?,?,?,?)""", (workspace, mission, key, usd_cents, _text(source, 500)))

    def inventory(self, workspace, mission):
        """Roll up known leaf estimates. Never sum an assembly and its parts together."""
        with closing(_connect(self.path)) as db:
            db.execute("BEGIN")
            goal, status = _mission(db, workspace, mission)
            params = (workspace, mission)
            rows = db.execute("""SELECT id,label,parent,condition FROM assets
                                 WHERE workspace=? AND mission=? ORDER BY id""", params)
            nodes = {key: dict(id=key, label=name, parent=parent, condition=condition,
                               children=[], estimates=[]) for key, name, parent, condition in rows}
            for key, cents, source, at in db.execute("""
                    SELECT asset,usd_cents,source,recorded FROM estimates
                    WHERE workspace=? AND mission=? ORDER BY seq""", params):
                nodes[key]["estimates"].append(dict(usd_cents=cents, source=source, recorded_utc=at))
        roots = []
        for node in nodes.values():
            if node["parent"] is None:
                roots.append(node["id"])
            else:
                nodes[node["parent"]]["children"].append(node["id"])
        # Iterate instead of recursing so long assemblies remain readable.
        order, stack = [], [(key, 0) for key in reversed(roots)]
        while stack:
            key, depth = stack.pop()
            node = nodes[key]
            node["depth"] = depth
            order.append(node)
            stack.extend((child, depth + 1) for child in reversed(node["children"]))
        if len(order) != len(nodes):
            raise ValueError("Invalid assembly graph")
        for node in reversed(order):
            children = [nodes[k] for k in node["children"]]
            history = node["estimates"]
            node["known_cents"] = (sum(c["known_cents"] for c in children) if children
                                   else history[-1]["usd_cents"] if history else 0)
            node["missing"] = (sum(c["missing"] for c in children) if children else int(not history))
        return dict(format="vela.inventory.v1", goal=goal, status=status, assets=order,
                    known_cents=sum(nodes[k]["known_cents"] for k in roots),
                    missing=sum(nodes[k]["missing"] for k in roots))
