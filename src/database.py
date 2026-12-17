import os
import sqlite3
from contextlib import closing

PATH = os.path.join(os.getenv("FLET_APP_STORAGE_DATA") or ".", "mypinklife.db")


def run(sql, params=()):
    with closing(sqlite3.connect(PATH)) as con:
        con.execute("PRAGMA foreign_keys = ON")
        with con:
            return con.execute(sql, params).fetchall()


def init():
    run("""CREATE TABLE IF NOT EXISTS money (
        id INTEGER PRIMARY KEY, description TEXT NOT NULL, category TEXT NOT NULL,
        cents INTEGER NOT NULL, day TEXT NOT NULL)""")
    run("""CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY, title TEXT NOT NULL, day TEXT,
        done INTEGER NOT NULL DEFAULT 0)""")
    run("CREATE TABLE IF NOT EXISTS habits (id INTEGER PRIMARY KEY, name TEXT NOT NULL)")
    run("""CREATE TABLE IF NOT EXISTS habit_log (
        habit_id INTEGER REFERENCES habits(id) ON DELETE CASCADE,
        day TEXT, PRIMARY KEY (habit_id, day))""")