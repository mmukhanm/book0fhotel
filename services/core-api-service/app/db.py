import os

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool


def conninfo() -> str:
    return (
        f"host={os.environ['DB_HOST']} port={os.getenv('DB_PORT', '6432')} "
        f"dbname={os.environ['DB_NAME']} user={os.environ['DB_USER']} "
        f"password={os.environ['DB_PASSWORD']} "
        f"sslmode={os.getenv('DB_SSLMODE', 'verify-full')} "
        f"sslrootcert={os.getenv('DB_SSLROOTCERT', '/etc/ssl/yandex-ca.pem')} "
        "connect_timeout=5"
    )


def make_pool() -> ConnectionPool:
    # `check` drops connections that died during a database failover.
    return ConnectionPool(
        conninfo(),
        min_size=1,
        max_size=5,
        open=False,
        check=ConnectionPool.check_connection,
        kwargs={"row_factory": dict_row},
    )


def migrate(pool: ConnectionPool, schema: str) -> None:
    # The advisory lock stops several replicas from migrating at the same time.
    with pool.connection() as conn, conn.transaction():
        conn.execute("SELECT pg_advisory_xact_lock(727274)")
        conn.execute(schema)
