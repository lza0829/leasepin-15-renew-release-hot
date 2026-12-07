"""释中禁续红：释窗在开，续窗必须失败闭；释成后牒非活，续亦红。"""

from conftest import 造活牒


def test_释中点续红(client):
    号 = 造活牒(client)[0]
    开 = client.post("/api/释窗开", json={"牒号": 号}).json()
    assert 开["ok"] is True

    # 释中再点续：失败闭，错码释中禁续
    撞 = client.post("/api/续窗开", json={"牒号": 号}).json()
    assert 撞["ok"] is False
    assert 撞["错码"] == "释中禁续"

    核 = client.get("/api/续释门核位").json()
    行 = next(x for x in 核["行"] if x["牒号"] == 号)
    assert 行["续态"] == "闲"
    assert 行["释态"] == "释中"
    assert 行["热切证有无"] == "无"


def test_释窗闭成则续窗红于无活牒(client):
    号 = 造活牒(client)[0]
    client.post("/api/释窗开", json={"牒号": 号})
    闭 = client.post("/api/释窗闭", json={"牒号": 号}).json()
    assert 闭["ok"] is True
    # 已释牒再续：失败闭
    续 = client.post("/api/续窗开", json={"牒号": 号}).json()
    assert 续["ok"] is False
    assert 续["错码"] == "无此活牒"
    # 主机谱旁听：随释动作下线
    谱 = client.get("/api/列表/主机谱").json()
    assert 谱[0]["在线"] == "否"


def test_释窗闭错窗号(client):
    号 = 造活牒(client)[0]
    client.post("/api/释窗开", json={"牒号": 号})
    错 = client.post("/api/释窗闭", json={"牒号": 号, "窗号": "切窗-9999"}).json()
    assert 错["ok"] is False
    assert 错["错码"] == "窗号不符"
