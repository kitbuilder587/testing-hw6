import os
import secrets
import shutil
import socket
import subprocess  # nosec B404
import time
from pathlib import Path

import pytest

from ru.hse.client.Client import Client


def _wait_ready(process, log: Path, port: int) -> None:
    deadline = time.monotonic() + 15
    marker = f"Server is running on http://localhost:{port}"
    while time.monotonic() < deadline:
        output = log.read_text(errors="replace")
        if process.poll() is not None:
            raise RuntimeError(
                f"Java server exited with code {process.returncode}\n{output}"
            )
        if marker in output:
            return
        time.sleep(0.05)
    raise RuntimeError(f"Server did not start on port {port}\n{output}")


@pytest.fixture(scope="module")
def server_for_tests(tmp_path_factory):
    external = os.getenv("SERVER_URL")
    if external:
        yield external
        return

    java = shutil.which("java")
    if java is None:
        pytest.fail("Java 17 or newer is required")
    jar = Path(__file__).resolve().parents[4] / "server" / "HomeTask04Java.jar"
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]

    workdir = tmp_path_factory.mktemp("server")
    log = workdir / "server.log"
    # Путь к JAR задан в проекте, порт выделяет ОС. Оболочка не нужна.
    with (
        log.open("wb") as output,
        subprocess.Popen(  # nosec B603
            [java, "-jar", str(jar), str(port)],
            cwd=workdir,
            stdout=output,
            stderr=subprocess.STDOUT,
            stdin=subprocess.PIPE,
        ) as process,
    ):
        try:
            _wait_ready(process, log, port)
            yield f"http://127.0.0.1:{port}"
        finally:
            try:
                process.communicate(b"stop\n", timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


class TestServerClientSystem:
    def test_client_register_success(self, server_for_tests):
        client = Client(server_for_tests, None)
        login = f"register_{secrets.token_hex(8)}"
        account = client.register(login, secrets.token_hex(12))
        assert account is not None
        assert type(account.active_session) is int
        assert account.active_session >= 0
        assert client.logout(account)

    def test_client_login_success(self, server_for_tests):
        client = Client(server_for_tests, None)
        login = f"relogin_{secrets.token_hex(8)}"
        password = secrets.token_hex(12)
        account = client.register(login, password)
        assert account is not None
        assert client.logout(account)

        account = client.login(login, password)
        assert account is not None
        assert type(account.active_session) is int
        assert account.active_session >= 0
        assert client.logout(account)

    def test_client_balance_after_withdrawal(self, server_for_tests):
        client = Client(server_for_tests, None)
        account = client.register(
            f"balance_{secrets.token_hex(8)}", secrets.token_hex(12)
        )
        assert account is not None
        assert client.get_balance(account) == 0.0
        assert client.deposit(account, 15.5) == 15.5
        assert client.withdraw(account, 3.25) == 12.25
        assert client.get_balance(account) == 12.25
        assert client.logout(account)
