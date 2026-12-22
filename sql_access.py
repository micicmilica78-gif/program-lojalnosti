"""Engine configuration and administrative SQL access for the MariaDB application and installation scripts."""

import os
from functools import lru_cache

from pymysql.constants import CLIENT
from sqlalchemy import URL, create_engine
from sqlalchemy.pool import NullPool


def engine_for(name, *, multi=False):
    url = URL.create(
        "mysql+pymysql",
        username=os.getenv("LOYALTY_DB_USER", "root"),
        password=os.getenv("LOYALTY_DB_PASSWORD", ""),
        host=os.getenv("LOYALTY_DB_HOST", "127.0.0.1"),
        port=int(os.getenv("LOYALTY_DB_PORT", "3306")),
        database=name,
    )
    return _engine(url, os.getenv("LOYALTY_DB_SOCKET"), multi)


@lru_cache(maxsize=8)
def _engine(url, socket, multi):
    # Closing a transaction must also release session locks and any USE changes.
    engine = create_engine(
        url,
        poolclass=NullPool,
        isolation_level="READ COMMITTED",
        hide_parameters=True,
        connect_args=dict(
            unix_socket=socket,
            charset="utf8mb4",
            connect_timeout=5,
            client_flag=CLIENT.MULTI_STATEMENTS if multi else 0,
        ),
    )

    return engine


def script_batches(sql, limit=256 * 1024):
    """Split a script between statements. XAMPP accepts packets of at most 1 MB."""
    batch, size = [], 0
    for statement in sql.split(";\n"):
        if not statement.strip():
            continue
        length = len(statement.encode("utf-8")) + 2
        if batch and size + length > limit:
            yield ";\n".join(batch)
            batch, size = [], 0
        batch.append(statement)
        size += length
    if batch:
        yield ";\n".join(batch)


class Query:
    """Keep dictionary rows and positional parameters for MariaDB-specific SQL."""

    def __init__(self, connection):
        self.connection = connection
        self.result = None

    def execute(self, sql, params=None):
        self.result = self.connection.exec_driver_sql(
            sql,
            tuple(params) if params else (),
            execution_options={"no_parameters": params is None},
        )

    def fetchone(self):
        row = self.result.mappings().fetchone()
        return dict(row) if row is not None else None

    def fetchall(self):
        return [dict(row) for row in self.result.mappings()]

    def execute_script(self, sql):
        # SQLAlchemy has no nextset API. Drain every statement on this transaction.
        with self.connection.connection.driver_connection.cursor() as cursor:
            for batch in script_batches(sql):
                cursor.execute(batch)
                while cursor.nextset():
                    pass
