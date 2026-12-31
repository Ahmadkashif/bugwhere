"""The database: one row for each photo."""
import sqlite3

TABLE = "create table if not exists photo (id integer primary key, path text unique, taken text, width int, height int)"


def connect(path):
    db = sqlite3.connect(path)
    db.execute(TABLE)
    return db


def add_photo(db, path, taken, width, height):
    db.execute("insert or ignore into photo (path, taken, width, height) values (?, ?, ?, ?)", (path, taken, width, height))
    db.commit()
