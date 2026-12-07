"""续中禁释红：续窗在开，释窗必须失败闭，段徽不画绿。"""

from conftest import 造活牒


def test_续中点释红(client):
    号 = 造活牒(client)[0]
    开 = client.post("/api/续窗开", json={"牒号": 号}).json()
    assert 开["ok"] is True

    # 续中再点释：失败闭，错码续中禁释
    撞 = client.post("/api/释窗开", json={"牒号": 号}).json()
    assert 撞["ok"] is False
    assert 撞["错码"] == "续中禁释"

    # 续窗仍在开、无任何热切证：无证却续释同绿即错，段徽不得绿
    窗 = client.get("/api/列表/续释窗").json()
    assert [w for w in 窗 if w["牒号"] == 号 and w["态"] == "开"][0]["窗类"] == "续窗"
    证 = client.post("/api/读热切证", json={"牒号": 号}).json()
    assert 证["行"] == []

    核 = client.get("/api/续释门核位").json()
    行 = next(x for x in 核["行"] if x["牒号"] == 号)
    assert 行["续态"] == "续中"
    assert 行["释态"] == "闲"


def test_续中连点续也闭(client):
    号 = 造活牒(client)[0]
    client.post("/api/续窗开", json={"牒号": 号})
    再 = client.post("/api/续窗开", json={"牒号": 号}).json()
    assert 再["ok"] is False
    assert 再["错码"] == "窗已开"


def test_续窗闭后释窗才可开(client):
    号 = 造活牒(client)[0]
    client.post("/api/续窗开", json={"牒号": 号})
    续闭 = client.post("/api/续窗闭", json={"牒号": 号}).json()
    assert 续闭["ok"] is True
    assert 续闭["证号"]  # 干净闭窗必须发热切证
    释 = client.post("/api/释窗开", json={"牒号": 号}).json()
    assert 释["ok"] is True
    assert 释["窗类"] == "释窗"
