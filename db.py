import sqlite3, os, json
from datetime import datetime

class Database:
    def __init__(self, path="gensses.db"):
        self.path = path
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init()

    def _init(self):
        self.conn.executescript("""
        CREATE TABLE IF NOT EXISTS messages(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS memories(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content TEXT UNIQUE NOT NULL,
            source TEXT DEFAULT 'user',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS knowledge(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            url TEXT UNIQUE,
            snippet TEXT,
            content TEXT,
            query TEXT,
            source TEXT DEFAULT 'google',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS learning_runs(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            query TEXT,
            status TEXT,
            result_count INTEGER DEFAULT 0,
            created_at TEXT NOT NULL
        );
        """)
        self.conn.commit()

    def add_message(self, role, content):
        self.conn.execute("INSERT INTO messages(role,content,created_at) VALUES(?,?,?)",
                          (role, content, datetime.now().isoformat(timespec="seconds")))
        self.conn.commit()

    def messages(self, limit=None):
        q="SELECT role,content,created_at FROM messages ORDER BY id"
        params=()
        if limit:
            q="SELECT role,content,created_at FROM messages ORDER BY id DESC LIMIT ?"
            params=(limit,)
        rows=list(self.conn.execute(q,params))
        if limit: rows.reverse()
        return [dict(r) for r in rows]

    def add_memory(self, content, source="user"):
        if not content.strip(): return
        self.conn.execute("INSERT OR IGNORE INTO memories(content,source,created_at) VALUES(?,?,?)",
                          (content.strip(),source,datetime.now().isoformat(timespec="seconds")))
        self.conn.commit()

    def memories(self):
        return [dict(r) for r in self.conn.execute("SELECT * FROM memories ORDER BY id")]

    def add_knowledge(self, title, url, snippet, content, query, source="google"):
        self.conn.execute("""INSERT INTO knowledge(title,url,snippet,content,query,source,created_at)
                             VALUES(?,?,?,?,?,?,?)
                             ON CONFLICT(url) DO UPDATE SET
                             title=excluded.title,snippet=excluded.snippet,content=excluded.content,
                             query=excluded.query,source=excluded.source""",
                          (title,url,snippet,content,query,source,datetime.now().isoformat(timespec="seconds")))
        self.conn.commit()

    def search_knowledge(self, terms, limit=8):
        terms=[t.lower() for t in terms if len(t)>2]
        rows=[dict(r) for r in self.conn.execute(
            "SELECT * FROM knowledge ORDER BY id DESC LIMIT 300")]
        def score(r):
            blob=(r.get("title","")+" "+r.get("snippet","")+" "+r.get("content","")).lower()
            return sum(blob.count(t) for t in terms)
        return sorted(rows,key=score,reverse=True)[:limit]

    def add_learning_run(self, query, status, count):
        self.conn.execute("INSERT INTO learning_runs(query,status,result_count,created_at) VALUES(?,?,?,?)",
                          (query,status,count,datetime.now().isoformat(timespec="seconds")))
        self.conn.commit()

    def close(self):
        self.conn.close()
