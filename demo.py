"""Ejecutar esta variante para trabajar exclusivamente con datos ficticios."""
from pathlib import Path
from app import create_app,now
from demo_data import seed_demo
import sqlite3
BASE=Path(__file__).resolve().parent
def create_demo_app():
    folder=BASE/'instance'/'demo'; folder.mkdir(parents=True,exist_ok=True)
    path=folder/'demo.sqlite'
    app=create_app({'DATABASE':str(path),'DEMO_MODE':True,'SESSION_COOKIE_NAME':'lupe_demo_session'})
    with sqlite3.connect(path) as db:
        db.execute('PRAGMA foreign_keys=ON')
        db.execute('BEGIN IMMEDIATE')
        db.execute('CREATE TABLE IF NOT EXISTS demo_meta (id INTEGER PRIMARY KEY CHECK(id=1))')
        if not db.execute('SELECT id FROM demo_meta').fetchone():
            seed_demo(db,now()[:10])
            db.execute('INSERT INTO demo_meta VALUES(1)')
    return app
if __name__=='__main__': create_demo_app().run(host='127.0.0.1',port=5000)
