"""分窗可成绿：分窗串联、双证齐落、续释切号与牒号同屏、正路段徽绿。"""

from conftest import 造活牒


def test_分窗续释皆成绿(client):
    号 = 造活牒(client)[0]
    # 先续一扇干净窗
    c1 = client.post("/api/续窗开", json={"牒号": 号}).json()
    assert c1["ok"] is True
    r1 = client.post("/api/续窗闭", json={"牒号": 号, "窗号": c1["窗号"]}).json()
    assert r1["ok"] is True
    assert r1["租约世代"] == 2
    assert r1["证号"] and r1["轨号"] and r1["牒号"] == 号

    # 再开释窗（分窗，不是同窗）
    c2 = client.post("/api/释窗开", json={"牒号": 号}).json()
    assert c2["ok"] is True
    assert c2["窗号"] != c1["窗号"]
    r2 = client.post("/api/释窗闭", json={"牒号": 号, "窗号": c2["窗号"]}).json()
    assert r2["ok"] is True

    # 两证两轨两窗，段徽绿
    证 = client.post("/api/读热切证", json={"牒号": 号}).json()["行"]
    assert {t["窗类"] for t in 证} == {"续窗", "释窗"}
    轨 = client.get("/api/列表/续命轨").json()
    assert {g["动作"] for g in 轨} == {"续", "释"}
    核 = client.get("/api/续释门核位").json()
    assert 核["段徽"] == "绿"
    assert 核["红由"] == []


def test_续释切号串联同屏(client):
    号 = 造活牒(client)[0]
    r = client.post("/api/续释切号", json={"牒号": 号}).json()
    assert r["ok"] is True
    assert r["续证号"] != r["释证号"]
    # 续释切号与牒号同屏：链上每环都带本牒号
    for 环 in r["链"]:
        assert 环["牒号"] == 号
        assert 环["证号"] and 环["轨号"] and 环["窗号"]
    核行 = next(x for x in client.get("/api/续释门核位").json()["行"] if x["牒号"] == 号)
    assert 核行["牒态"] == "释"
    assert 核行["热切证数"] == 2


def test_邻牒正路互不串(client):
    牒 = 造活牒(client, 2)
    for 号 in 牒:
        client.post("/api/续窗开", json={"牒号": 号})
        assert client.post("/api/续窗闭", json={"牒号": 号}).json()["ok"] is True
    证表 = client.get("/api/列表/热切证").json()
    按牒 = {号: [t for t in 证表 if t["牒号"] == 号] for 号 in 牒}
    assert all(len(v) == 1 for v in 按牒.values())
    # 读证时带错牒号即判票牒不符
    串 = client.post(
        "/api/读热切证", json={"证号": 按牒[牒[0]][0]["证号"], "牒号": 牒[1]}
    ).json()
    assert 串["错码"] == "票牒不符"


def test_ok夹具分窗可成(client):
    r = client.post("/api/门夹具就位", json={"名": "renew_rel_ok"}).json()
    assert r["ok"] is True
    号 = r["牒号"][0]
    成 = client.post("/api/续释切号", json={"牒号": 号}).json()
    assert 成["ok"] is True
    # 邻牒未动，仍可续可释
    邻 = client.post("/api/续窗开", json={"牒号": r["牒号"][1]}).json()
    assert 邻["ok"] is True


def test_无证不画同绿(client):
    # 走底座旧路（延牒加代）只写续命轨、不发热切证：段徽见红
    号 = 造活牒(client)[0]
    assert client.post("/api/延牒加代").json()["ok"] is True
    核 = client.get("/api/续释门核位").json()
    assert 核["段徽"] == "红"
    assert any("无证却绿" in x for x in 核["红由"])
