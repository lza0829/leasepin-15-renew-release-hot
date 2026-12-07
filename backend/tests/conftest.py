import os
import tempfile

import pytest
from fastapi.testclient import TestClient

# 必须在导入 app 之前钉死隔离库，杜绝污染冒烟数据
_数据 = tempfile.mkdtemp(prefix="lp-gate-")
os.environ.setdefault("数据目录", _数据)
os.environ.setdefault(
    "预置目录",
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "fixtures")),
)

from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    with TestClient(app) as c:
        c.post("/api/址面卸净")
        yield c


def 造活牒(client, 数=1, 指纹="机甲", 段号="段甲"):
    """seed 活牒：可续可释，返回牒号列。"""
    client.post("/api/开匣划段", json={"段号": 段号})
    牒号 = []
    for _ in range(数):
        client.post("/api/塞入发现笺", json={"主机指纹": 指纹})
        r = client.post("/api/签发租牒").json()
        assert r["ok"] is True
        牒号.append(r["牒号"])
    return 牒号
