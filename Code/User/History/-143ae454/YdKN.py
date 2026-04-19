import logging
from retrieve_messages import retrieve_messages
from convert_foreign_to_lcy import convert_foreign
import sqlite3
import pickle
from datetime import datetime, timedelta
import pandas as pd

DB_PATH = "gmail_cache.db"
_CACHE_TTL = timedelta(days=7)


def _init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS transactions (
            date DATETIME NOT NULL,
            value FLOAT NOT NULL,
            usd_value FLOAT NOT NULL,
            ttd_value FLOAT NOT NULL,
            currency STRING,
            vendor STRING,
            type STRING,
            cached_date DATETIME
            )
        """
        )


def get_gmail_data(force_refresh=False):
    _init_db()

    if not force_refresh:
        with sqlite3.connect(DB_PATH) as conn:
            row = conn.execute("SELECT max(cached_date) FROM transactions").fetchone()
            if row[0]:
                print(row[0])
                cached_at = datetime.strptime(row[0], "%Y-%m-%d %H:%M:%S.%f")
                if datetime.now() - cached_at < _CACHE_TTL:
                    print("returning cached")
                    return pd.read_sql_query("select * from transactions", conn)
    # Fetch from API
    df = convert_foreign(retrieve_messages())
    print(df)
    # Update cache
    with sqlite3.connect(DB_PATH) as conn:
        df.to_sql("transactions", con=conn, if_exists="append", index=False)

    return df


if __name__ == "__main__":
    get_gmail_data()
