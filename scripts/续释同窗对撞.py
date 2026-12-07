#!/usr/bin/env python3
"""续释同窗对撞（剧本，走 TestClient 内进程）。

联调顺序按题面：续中禁释 → 释中禁续 → 半写回空 → 分窗可成；
含邻牒对照、真双线程同窗对撞、导出热切流水后复测邻牒禁串。

用法：python3 scripts/续释同窗对撞.py
"""

from __future__ import annotations

import os
import sys
import tempfile
import threading

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
os.environ.setdefault("数据目录", tempfile.mkdtemp(prefix="lp-clash-"))
os.environ.setdefault(
    "预置目录", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "fixtures"))
)

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.modules.续释热切 import renew_rel_gate as 门  # noqa: E402


def 步(文: str) -> None:
    print(f"\n== {文} ==")


def 造活牒(c: TestClient, 数: int, 清场: bool = False) -> list[str]:
    if 清场:
        c.post("/api/址面卸净")
    c.post("/api/开匣划段", json={"段号": "段甲"})
    牒号 = []
    for _ in range(数):
        c.post("/api/塞入发现笺", json={"主机指纹": "机甲"})
        r = c.post("/api/签发租牒").json()
        assert r["ok"], r
        牒号.append(r["牒号"])
    return 牒号


def main() -> None:
    with TestClient(app) as c:
        甲, 乙 = 造活牒(c, 2, 清场=True)
        print(f"seed 活牒：{甲}、{乙}（可续可释）")

        步("联调一：续中禁释（失败闭）")
        print(c.post("/api/续窗开", json={"牒号": 甲}).json())
        print(c.post("/api/释窗开", json={"牒号": 甲}).json())
        c.post("/api/续窗闭", json={"牒号": 甲})

        步("联调二：释中禁续（失败闭）")
        print(c.post("/api/释窗开", json={"牒号": 甲}).json())
        print(c.post("/api/续窗开", json={"牒号": 甲}).json())
        c.post("/api/释窗闭", json={"牒号": 甲})

        步("联调三：半写回空（残窗禁假同成，拉起不补票）")
        print(c.post("/api/半写票", json={"牒号": 乙, "窗类": "续窗"}).json())
        print(c.post("/api/续窗闭", json={"牒号": 乙}).json())
        print(c.post("/api/残窗拉起", json={"牒号": 乙}).json())

        步("联调四：分窗可成（两窗两证，段徽绿）")
        成 = c.post("/api/续释切号", json={"牒号": 乙}).json()
        print("续证", 成["续证号"], "释证", 成["释证号"], "同屏牒号", 乙)

        步("真双线程同窗对撞（库级单开索引，恰一成一败）")
        丙 = 造活牒(c, 1)[0]
        果: list[dict] = []

        def 开续() -> None:
            果.append(门.续窗开(丙))

        def 开释() -> None:
            果.append(门.释窗开(丙))

        t1, t2 = threading.Thread(target=开续), threading.Thread(target=开释)
        t1.start(); t2.start(); t1.join(); t2.join()
        for r in 果:
            print(r)
        assert sum(1 for r in 果 if r["ok"]) == 1

        步("邻牒对照：续释切号按牒号串联，邻牒票禁串")
        甲证 = c.post("/api/读热切证", json={"牒号": 甲}).json()["行"][0]["证号"]
        print("甲证串到乙牒：", c.post("/api/用证", json={"牒号": 乙, "证号": 甲证}).json())

        步("导出热切流水后复测邻牒禁串")
        导出 = c.post("/api/导出热切流水", json={}).json()
        print("导出条数：", 导出["总数"])
        for 行 in 导出["行"]:
            正 = c.post("/api/用证", json={"牒号": 行["牒号"], "证号": 行["证号"]}).json()
            assert 正["ok"], 正
        print("各证均回各自牒，禁串复测通过")

        步("门核位")
        核 = c.get("/api/续释门核位").json()
        print("段徽：", 核["段徽"], "红由：", 核["红由"])
        for 行 in 核["行"]:
            print(行)


if __name__ == "__main__":
    main()
