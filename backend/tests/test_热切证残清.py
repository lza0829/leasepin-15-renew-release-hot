"""热切证残清：半写留残、残窗禁假同成、拉起回空不补票；证含牒号轨号证号；流水可翻。"""

import threading

from conftest import 造活牒


def test_半写残窗闭而不证(client):
    号 = 造活牒(client)[0]
    半 = client.post("/api/半写票", json={"牒号": 号, "窗类": "续窗"}).json()
    assert 半["ok"] is True
    assert 半["证号"] is None

    # 残窗上任何闭窗都失败闭：禁止假同成
    撞 = client.post("/api/续窗闭", json={"牒号": 号}).json()
    assert 撞["ok"] is False
    assert 撞["错码"] == "残窗无票"
    # 无轨、无证
    assert client.get("/api/列表/续命轨").json() == []
    证 = client.post("/api/读热切证", json={"牒号": 号}).json()
    assert 证["行"] == []

    # 段徽必须见红
    核 = client.get("/api/续释门核位").json()
    assert 核["段徽"] == "红"
    assert any("残窗未拉起" in x for x in 核["红由"])


def test_残窗拉起回空后分窗重走(client):
    号 = 造活牒(client)[0]
    client.post("/api/半写票", json={"牒号": 号, "窗类": "释窗"})
    拉 = client.post("/api/残窗拉起", json={"牒号": 号}).json()
    assert 拉["ok"] is True
    assert 拉["证号"] is None  # 拉起不补票
    assert 拉["清数"] == 1

    # 回空后可重新开窗；旧窗标弃，不占唯一索引
    开 = client.post("/api/续窗开", json={"牒号": 号}).json()
    assert 开["ok"] is True
    闭 = client.post("/api/续窗闭", json={"牒号": 号, "窗号": 开["窗号"]}).json()
    assert 闭["ok"] is True
    行 = client.post("/api/读热切证", json={"证号": 闭["证号"]}).json()["行"][0]
    # 热切证含牒号、轨号、证号（再加窗号、窗类）
    assert 行["证号"] == 闭["证号"]
    assert 行["牒号"] == 号
    assert 行["轨号"] == 闭["轨号"]
    assert 行["窗号"] == 开["窗号"]


def test_无此证与拉起后无残可拉(client):
    号 = 造活牒(client)[0]
    assert client.post("/api/读热切证", json={"证号": "切证-0001"}).json()["错码"] == "无此证"
    assert client.post("/api/残窗拉起", json={"牒号": 号}).json()["错码"] == "无开窗"


def test_真双线程同窗对撞失败闭(client):
    # client 已完成 startup，库表在位；线程内不重入 TestClient，
    # 直接打门函数——每调用各开一条连接，真压 BEGIN IMMEDIATE 与部分唯一索引
    from app.modules.续释热切 import renew_rel_gate as 门

    号 = 造活牒(client)[0]
    果 = []
    锁 = threading.Lock()

    def 记(r):
        with 锁:
            果.append(r)

    def 开续():
        记(门.续窗开(号))

    def 开释():
        记(门.释窗开(号))

    t1, t2 = threading.Thread(target=开续), threading.Thread(target=开释)
    t1.start()
    t2.start()
    t1.join(timeout=20)
    t2.join(timeout=20)
    assert not t1.is_alive() and not t2.is_alive()

    成败 = sorted((r["ok"], r.get("错码")) for r in 果)
    assert [r[0] for r in 成败] == [False, True]  # 恰好一成一败
    assert 成败[0][1] in ("续中禁释", "释中禁续", "窗已开")
    开着 = [w for w in client.get("/api/列表/续释窗").json() if w["态"] == "开"]
    assert len(开着) == 1
    assert client.post("/api/读热切证", json={"牒号": 号}).json()["行"] == []


def test_torn夹具就位(client):
    r = client.post("/api/门夹具就位", json={"名": "renew_rel_torn"}).json()
    assert r["ok"] is True
    assert len(r["牒号"]) == 2
    残 = client.post("/api/半写票", json={"牒号": r["残牒"], "窗类": "续窗"})
    # 夹具已带残窗，再来一张半写必须失败闭
    assert 残.json()["错码"] == "残窗无票"
    assert client.post("/api/门夹具就位", json={"名": "不存在"}).json()["错码"] == "无此夹具"


def test_热切流水导出后邻牒禁串(client):
    牒 = 造活牒(client, 2)
    # 两牒各走一张续证
    证号 = []
    for 号 in 牒:
        client.post("/api/续窗开", json={"牒号": 号})
        闭 = client.post("/api/续窗闭", json={"牒号": 号}).json()
        证号.append(闭["证号"])

    # 邻牒票禁串：甲证拿到乙牒上用即错
    串 = client.post("/api/用证", json={"牒号": 牒[1], "证号": 证号[0]}).json()
    assert 串["ok"] is False
    assert 串["错码"] == "票牒不符"
    正 = client.post("/api/用证", json={"牒号": 牒[0], "证号": 证号[0]}).json()
    assert 正["ok"] is True

    # 导出全量后复测：各证回各自牒
    导出 = client.post("/api/导出热切流水", json={}).json()
    assert 导出["总数"] == 2
    for 行 in 导出["行"]:
        assert client.post(
            "/api/用证", json={"牒号": 行["牒号"], "证号": 行["证号"]}
        ).json()["ok"] is True


def test_流水页幅十五可回翻(client):
    号 = 造活牒(client)[0]
    for _ in range(16):
        client.post("/api/续窗开", json={"牒号": 号})
        client.post("/api/续窗闭", json={"牒号": 号})
    头 = client.post("/api/热切流水", json={"牒号": 号, "页": 1, "页幅": 15}).json()
    尾 = client.post("/api/热切流水", json={"牒号": 号, "页": 2, "页幅": 15}).json()
    assert 头["总"] == 16 and 头["页数"] == 2
    assert len(头["行"]) == 15 and len(尾["行"]) == 1
    # 回翻第一页仍稳
    再 = client.post("/api/热切流水", json={"牒号": 号, "页": 1, "页幅": 15}).json()
    assert 再["行"] == 头["行"]
