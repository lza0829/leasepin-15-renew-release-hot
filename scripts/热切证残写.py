#!/usr/bin/env python3
"""热切证残写（剧本，走 TestClient 内进程）。

演：半写留残 → 残窗上闭窗失败闭（禁止假同成）→ 残窗拉起回空不补票
→ 分窗重走补发真证 → 热切流水分页可回翻、导出可翻。

用法：python3 scripts/热切证残写.py
"""

from __future__ import annotations

import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
os.environ.setdefault("数据目录", tempfile.mkdtemp(prefix="lp-torn-"))
os.environ.setdefault(
    "预置目录", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "fixtures"))
)

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


def 步(文: str) -> None:
    print(f"\n== {文} ==")


def main() -> None:
    with TestClient(app) as c:
        c.post("/api/址面卸净")
        c.post("/api/开匣划段", json={"段号": "段甲"})
        c.post("/api/塞入发现笺", json={"主机指纹": "机甲"})
        号 = c.post("/api/签发租牒").json()["牒号"]
        print("seed 活牒：", 号)

        步("半写：窗开、轨与证都不落")
        半 = c.post("/api/半写票", json={"牒号": 号, "窗类": "续窗"}).json()
        print(半)
        assert 半["证号"] is None

        步("残窗上强行闭窗：失败闭，禁止假同成")
        print(c.post("/api/续窗闭", json={"牒号": 号}).json())
        print("续命轨：", c.get("/api/列表/续命轨").json())
        print("热切证：", c.post("/api/读热切证", json={"牒号": 号}).json()["行"])
        核 = c.get("/api/续释门核位").json()
        print("段徽：", 核["段徽"], "红由：", 核["红由"])

        步("残窗拉起：回空、不补票")
        print(c.post("/api/残窗拉起", json={"牒号": 号}).json())

        步("分窗重走：续窗干净闭合，补发真证")
        开 = c.post("/api/续窗开", json={"牒号": 号}).json()
        闭 = c.post("/api/续窗闭", json={"牒号": 号, "窗号": 开["窗号"]}).json()
        print(闭)
        证 = c.post("/api/读热切证", json={"证号": 闭["证号"]}).json()["行"][0]
        print("证面：", 证)
        assert 证["牒号"] == 号 and 证["轨号"] == 闭["轨号"]

        步("热切流水：再造若干证，分页可回翻、导出可翻")
        for _ in range(17):
            c.post("/api/塞入发现笺", json={"主机指纹": "机甲"})
            邻 = c.post("/api/签发租牒").json()["牒号"]
            c.post("/api/续窗开", json={"牒号": 邻})
            c.post("/api/续窗闭", json={"牒号": 邻})
        头 = c.post("/api/热切流水", json={"页": 1, "页幅": 15}).json()
        尾 = c.post("/api/热切流水", json={"页": 2, "页幅": 15}).json()
        print("头页", 头["页"], "/", 头["页数"], "条数", len(头["行"]), "总", 头["总"])
        print("尾页", 尾["页"], "条数", len(尾["行"]))
        导出 = c.post("/api/导出热切流水", json={}).json()
        print("导出总数：", 导出["总数"])
        终核 = c.get("/api/续释门核位").json()
        print("终段徽：", 终核["段徽"], "红由：", 终核["红由"])


if __name__ == "__main__":
    main()
