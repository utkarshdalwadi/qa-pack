"""An invalid batch must leave no partial insert behind."""
import sqlite3

db = sqlite3.connect(':memory:')
db.execute('create table jobs(id integer primary key)')
try:
    with db:
        db.executemany('insert into jobs values (?)', [(1,), (1,)])
except sqlite3.IntegrityError:
    if db.execute('select count(*) from jobs').fetchone()[0] == 0:
        raise SystemExit(0)
raise SystemExit(10)
