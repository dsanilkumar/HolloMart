import os
import sqlite3
import json
import time

from pathlib import Path
from contextlib import closing

BASE_DIR = Path(__file__).resolve().parent

if os.environ.get('VERCEL') == '1':

    DB = Path('/tmp/hollomart/grocery.db')

else:

    DB = BASE_DIR / 'data' / 'grocery.db'


def cached(key, fetch, ttl=600):

    DB.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with closing(sqlite3.connect(DB)) as db:

        with db:

            db.execute(
                'CREATE TABLE IF NOT EXISTS search_cache '
                '(key TEXT PRIMARY KEY, '
                'payload TEXT NOT NULL, '
                'created REAL NOT NULL)'
            )

            row = db.execute(
                'SELECT payload, created '
                'FROM search_cache WHERE key=?',
                (key,)
            ).fetchone()

            if row and time.time() - row[1] < ttl:

                return dict(
                    json.loads(row[0]),
                    cached=True
                )

    result = fetch()

    if result.get('products'):

        with closing(sqlite3.connect(DB)) as db:

            with db:

                db.execute(
                    'INSERT OR REPLACE INTO search_cache '
                    'VALUES (?, ?, ?)',
                    (
                        key,
                        json.dumps(result),
                        time.time()
                    )
                )

    return dict(result, cached=False)