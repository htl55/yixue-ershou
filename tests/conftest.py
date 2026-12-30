"""pytest 公共夹具：独立测试库 yixue_ershou_test，每个用例前重载 sql/init.sql。"""
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import create_app  # noqa: E402  (需先加入 sys.path)

MYSQL_EXE = r"D:\mysql-8.0.28-winx64\bin\mysql.exe"
TEST_DB = "yixue_ershou_test"


@pytest.fixture(scope="session")
def app():
    if not os.getenv("MYSQL_PASSWORD"):
        raise RuntimeError("请先设置环境变量 MYSQL_PASSWORD 再运行测试")
    app = create_app(
        overrides={
            "TESTING": True,
            "MYSQL_DB": TEST_DB,
            "SECRET_KEY": "yixue-test-secret-key",
        }
    )
    return app


@pytest.fixture(autouse=True)
def _fresh_db():
    """每个用例前把 sql/init.sql 重载进测试库（演示数据完全一致）。"""
    sql = (ROOT / "sql" / "init.sql").read_text(encoding="utf-8").replace("yixue_ershou", TEST_DB)
    env = os.environ.copy()
    env["MYSQL_PWD"] = env["MYSQL_PASSWORD"]
    proc = subprocess.run(
        [MYSQL_EXE, "-h127.0.0.1", "-uroot", "--default-character-set=utf8mb4"],
        input=sql, capture_output=True, text=True, encoding="utf-8", env=env,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"重载测试库失败：{proc.stderr[-400:]}")


@pytest.fixture
def client(app):
    return app.test_client()


def get_csrf(client) -> str:
    with client.session_transaction() as s:
        token = s.get("_csrf_token")
        if not token:
            token = "test-csrf-token"
            s["_csrf_token"] = token
        return token


def login(client, username, password):
    client.post("/auth/logout", data={"csrf_token": get_csrf(client)})
    client.get("/auth/login")
    return client.post(
        "/auth/login",
        data={"username": username, "password": password, "csrf_token": get_csrf(client)},
        follow_redirects=False,
    )


def post(client, path, data=None, follow_redirects=False):
    data = dict(data or {})
    data.setdefault("csrf_token", get_csrf(client))
    return client.post(path, data=data, follow_redirects=follow_redirects)


# 演示数据里的固定 ID（与 sql/init.sql 一致）
U_ADMIN, U_CHEN, U_BEI, U_LAN, U_MAN = 1, 2, 3, 4, 5
P_BOOK1, P_PYBOOK, P_LINEAR, P_IPAD, P_MOUSE, P_BAND = 1, 2, 3, 4, 5, 6
P_LAMP, P_BOX, P_RACKET, P_BALL, P_BAG, P_SHOE = 7, 8, 9, 10, 11, 12
O_DONE1, O_DELIVERED, O_PENDING1, O_CANCELLED, O_PENDING2, O_DONE2, O_DONE3 = 1, 2, 3, 4, 5, 6, 7
W_ACTIVE1, W_DONE2, W_ACTIVE3 = 1, 2, 3
