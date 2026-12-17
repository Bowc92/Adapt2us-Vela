"""Local mission graph. No agent execution or remote calls."""
import sqlite3
from .assets import Inventory
from contextlib import closing

class Missions(Inventory):
    def __init__(self,path):
        self.path=path
        with closing(sqlite3.connect(path)) as db,db:
            db.execute("CREATE TABLE IF NOT EXISTS missions(workspace TEXT NOT NULL,id TEXT NOT NULL,goal TEXT NOT NULL,parent TEXT,status TEXT NOT NULL,PRIMARY KEY(workspace,id))")
        super().__init__(path)
    def create(self,workspace,id,goal,parent=None):
        if not all(isinstance(x,str) and 0<len(x)<=200 for x in (workspace,id)) or not isinstance(goal,str) or not 0<len(goal)<=4000:
            raise ValueError("Invalid mission")
        with closing(sqlite3.connect(self.path)) as db,db:
            if parent is not None and not db.execute("SELECT 1 FROM missions WHERE workspace=? AND id=?",(workspace,parent)).fetchone():
                raise ValueError("Parent missing in workspace")
            db.execute("INSERT INTO missions VALUES(?,?,?,?,?)",(workspace,id,goal,parent,"planned"))
    def list(self,workspace):
        if not workspace: raise ValueError("Workspace required")
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute("SELECT id,goal,parent,status FROM missions WHERE workspace=? ORDER BY id",(workspace,)).fetchall()
    def review(self,workspace,id):
        with closing(sqlite3.connect(self.path)) as db,db:
            n=db.execute("UPDATE missions SET status='reviewed' WHERE workspace=? AND id=? AND status='planned'",(workspace,id)).rowcount
            return n==1
