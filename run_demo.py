"""Run the presentation database privately using the macOS XAMPP binaries."""

import os
import signal
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path
from database import database_name
import pymysql

BASE = Path("/Applications/XAMPP/xamppfiles")
HOME = Path.home() / "Library/Application Support/RS-Loyalty-pr2"
SOCKET = HOME / "db.sock"
DATA = HOME / "data"


def configure():
    HOME.mkdir(mode=0o700, parents=True, exist_ok=True)
    if (
        HOME.is_symlink()
        or HOME.stat().st_uid != os.getuid()
        or HOME.stat().st_mode & 0o077
    ):
        raise SystemExit(f"Private folder required: {HOME}")
    os.environ.update(
        LOYALTY_DB_NAME=database_name(),
        LOYALTY_DB_HOST="localhost",
        LOYALTY_DB_PORT="1",
        LOYALTY_DB_SOCKET=str(SOCKET),
        LOYALTY_DB_USER="root",
        LOYALTY_DB_PASSWORD="",
    )
    if not (BASE / "sbin/mariadbd").exists():
        raise SystemExit("Install XAMPP for macOS first.")
    if SOCKET.exists():
        try:
            db = pymysql.connect(unix_socket=str(SOCKET), user="root")
        except pymysql.MySQLError:
            pass
        else:
            db.close()
            raise SystemExit(
                "The presentation database is already running. Use the existing session."
            )
    if not DATA.exists():
        with (HOME / "install.log").open("w") as log:
            subprocess.run(
                [
                    str(BASE / "bin/mysql_install_db"),
                    "--no-defaults",
                    f"--basedir={BASE}",
                    f"--datadir={DATA}",
                    "--auth-root-authentication-method=normal",
                    "--skip-test-db",
                ],
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
            )


@contextmanager
def server():
    configure()
    with (HOME / "server.log").open("a") as log:
        process = subprocess.Popen(
            [
                str(BASE / "sbin/mariadbd"),
                "--no-defaults",
                f"--basedir={BASE}",
                f"--datadir={DATA}",
                "--skip-networking",
                f"--socket={SOCKET}",
                f"--pid-file={HOME / 'server.pid'}",
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        try:
            for _ in range(150):
                if process.poll() is not None:
                    break
                try:
                    with pymysql.connect(unix_socket=str(SOCKET), user="root") as db:
                        with db.cursor() as cur:
                            cur.execute("SELECT @@datadir, @@socket, @@port")
                            directory, sock, port = cur.fetchone()
                            if (
                                Path(directory).resolve() != DATA.resolve()
                                or sock != str(SOCKET)
                                or port != 0
                            ):
                                raise RuntimeError("Unexpected database server")
                    break
                except pymysql.MySQLError:
                    time.sleep(0.2)
            else:
                raise SystemExit(f"Startup timed out. See {HOME / 'server.log'}")
            if process.poll() is not None:
                raise SystemExit(f"Startup failed. See {HOME / 'server.log'}")
            yield
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=30)


def setup():
    from install_v25 import ensure_installed

    ensure_installed()


def main():
    os.umask(0o077)
    signal.signal(signal.SIGTERM, lambda *_: raise_exit())
    with server():
        setup()
        from app import app

        print(f"Local database: {database_name()}", flush=True)
        app.run(host="127.0.0.1", port=5055, debug=False, use_reloader=False)


def raise_exit():
    raise SystemExit()


if __name__ == "__main__":
    main()
