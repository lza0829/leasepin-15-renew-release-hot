"""续释热切门 renew_rel_gate。

权威钉法（自选一种）：跟续命轨侧持续窗证。

- 全牒只有一张 ``续释窗`` 表，续窗/释窗同行列；部分唯一索引
  ``续释窗_单开`` 在库级保证每牒至多一扇开窗，真双线程对撞也只能一边赢。
- 释动作不另立权威、不持平行窗证，必须走同一扇门，杜绝双写让续态与释态
  各赢一半。
- 干净闭窗在同一事务内落 ``续命轨`` 与 ``热切证``，证含牒号、轨号、证号、
  窗号；半写只留残窗，绝不发证。
- 残窗闭窗判 ``残窗无票``，禁止假同成；残窗拉起只回空、不补票，之后须分窗
  重走才能绿。
- 邻牒票禁串：证随牒号、轨号钉死，跨牒用证一律 ``票牒不符``。

忙点释放、租约世代钉等邻题料袋不在此掺入；门只走自己的续释账路。
"""

from __future__ import annotations

import sqlite3
from datetime import datetime

from app.db import connect, rows

续窗 = "续窗"
释窗 = "释窗"
开 = "开"
闭 = "闭"
残 = "残"
弃 = "弃"

# 错码族：续释热切
续中禁释 = "续中禁释"
释中禁续 = "释中禁续"
窗已开 = "窗已开"
无此活牒 = "无此活牒"
无开窗 = "无开窗"
类不符 = "类不符"
窗号不符 = "窗号不符"
残窗无票 = "残窗无票"
无此证 = "无此证"
票牒不符 = "票牒不符"
无此夹具 = "无此夹具"


def _con():
    #  autocommit 模式，事务边界全部手写，保证 BEGIN IMMEDIATE 可用
    con = connect()
    con.isolation_level = None
    return con


def _退(con, 果: dict) -> dict:
    con.execute("ROLLBACK")
    con.close()
    return 果


def _成(con, 果: dict) -> dict:
    con.execute("COMMIT")
    con.close()
    return 果


def _next(con, prefix: str) -> str:
    n = int(con.execute("SELECT 值 FROM 元 WHERE 键='序号'").fetchone()["值"]) + 1
    con.execute("UPDATE 元 SET 值=? WHERE 键='序号'", (str(n),))
    return f"{prefix}-{n:04d}"


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _活牒(con, 牒号: str):
    return con.execute(
        "SELECT * FROM 租牒本 WHERE 牒号=? AND 态='活'", (牒号,)
    ).fetchone()


def _开窗(牒号: str, 窗类: str, 跨类码: str) -> dict:
    con = _con()
    con.execute("BEGIN IMMEDIATE")
    try:
        if not _活牒(con, 牒号):
            return _退(con, {"ok": False, "错码": 无此活牒})
        旧 = con.execute(
            "SELECT * FROM 续释窗 WHERE 牒号=? AND 态=?", (牒号, 开)
        ).fetchone()
        if 旧:
            码 = 跨类码 if 旧["窗类"] != 窗类 else 窗已开
            return _退(con, {"ok": False, "错码": 码, "在开窗号": 旧["窗号"]})
        窗号 = _next(con, "切窗")
        try:
            con.execute(
                "INSERT INTO 续释窗(窗号,牒号,轨号,窗类,态,开于) VALUES(?,?,?,?,?,?)",
                (窗号, 牒号, None, 窗类, 开, _now()),
            )
        except sqlite3.IntegrityError:
            # 部分唯一索引兜底：并发下别人先开了窗，失败闭
            return _退(con, {"ok": False, "错码": 窗已开})
        return _成(con, {"ok": True, "牒号": 牒号, "窗号": 窗号, "窗类": 窗类})
    except Exception as e:  # pragma: no cover - 防御性回滚
        return _退(con, {"ok": False, "错码": f"门异常:{type(e).__name__}:{e}"})


def 续窗开(牒号: str) -> dict:
    """续窗开；释窗在开则释中禁续。"""
    return _开窗(牒号, 续窗, 释中禁续)


def 释窗开(牒号: str) -> dict:
    """释窗开；续窗在开则续中禁释。"""
    return _开窗(牒号, 释窗, 续中禁释)


def _闭窗(牒号: str, 窗类: str, 窗号: str | None, 落账) -> dict:
    con = _con()
    con.execute("BEGIN IMMEDIATE")
    try:
        lease = _活牒(con, 牒号)
        if not lease:
            return _退(con, {"ok": False, "错码": 无此活牒})
        残行 = con.execute(
            "SELECT * FROM 续释窗 WHERE 牒号=? AND 态=?", (牒号, 残)
        ).fetchone()
        if 残行:
            # 半截残拉起前禁止假同成
            return _退(con, {"ok": False, "错码": 残窗无票, "残窗号": 残行["窗号"]})
        窗 = con.execute(
            "SELECT * FROM 续释窗 WHERE 牒号=? AND 态=?", (牒号, 开)
        ).fetchone()
        if not 窗:
            return _退(con, {"ok": False, "错码": 无开窗})
        if 窗["窗类"] != 窗类:
            return _退(con, {"ok": False, "错码": 类不符, "在开窗号": 窗["窗号"]})
        if 窗号 and 窗号 != 窗["窗号"]:
            return _退(con, {"ok": False, "错码": 窗号不符, "在开窗号": 窗["窗号"]})

        轨号 = _next(con, "轨")
        证号 = _next(con, "切证")
        落账(con, lease, 窗类, 轨号)
        con.execute(
            "UPDATE 续释窗 SET 态=?, 轨号=?, 闭于=? WHERE 窗号=?",
            (闭, 轨号, _now(), 窗["窗号"]),
        )
        con.execute(
            "INSERT INTO 热切证(证号,牒号,轨号,窗号,窗类,发于) VALUES(?,?,?,?,?,?)",
            (证号, 牒号, 轨号, 窗["窗号"], 窗类, _now()),
        )
        果 = {
            "ok": True,
            "牒号": 牒号,
            "窗号": 窗["窗号"],
            "轨号": 轨号,
            "证号": 证号,
            "窗类": 窗类,
        }
        if 窗类 == 续窗:
            果["租约世代"] = int(lease["租约世代"]) + 1
        return _成(con, 果)
    except Exception as e:  # pragma: no cover - 防御性回滚
        return _退(con, {"ok": False, "错码": f"门异常:{type(e).__name__}:{e}"})


def _续账(con, lease, 窗类: str, 轨号: str) -> None:
    代 = int(lease["租约世代"]) + 1
    con.execute("UPDATE 租牒本 SET 租约世代=? WHERE 牒号=?", (代, lease["牒号"]))
    con.execute(
        "INSERT INTO 续命轨(轨号,牒号,动作,结果文) VALUES(?,?,?,?)",
        (轨号, lease["牒号"], "续", "续成"),
    )


def _释账(con, lease, 窗类: str, 轨号: str) -> None:
    con.execute("UPDATE 租牒本 SET 态='释' WHERE 牒号=?", (lease["牒号"],))
    con.execute(
        "UPDATE 主机谱 SET 在线='否' WHERE 主机指纹=?", (lease["主机指纹"],)
    )
    con.execute(
        "INSERT INTO 续命轨(轨号,牒号,动作,结果文) VALUES(?,?,?,?)",
        (轨号, lease["牒号"], "释", "释成"),
    )


def 续窗闭(牒号: str, 窗号: str | None = None) -> dict:
    """续窗干净闭合：加代、写续命轨、发热切证，同一事务。"""
    return _闭窗(牒号, 续窗, 窗号, _续账)


def 释窗闭(牒号: str, 窗号: str | None = None) -> dict:
    """释窗干净闭合：还址、主机下线、写续命轨、发热切证，同一事务。"""
    return _闭窗(牒号, 释窗, 窗号, _释账)


def 半写票(牒号: str, 窗类: str = 续窗) -> dict:
    """模拟热切写到一半：窗开了却落不了轨与证，留残窗。"""
    if 窗类 not in (续窗, 释窗):
        return {"ok": False, "错码": 类不符}
    con = _con()
    con.execute("BEGIN IMMEDIATE")
    try:
        if not _活牒(con, 牒号):
            return _退(con, {"ok": False, "错码": 无此活牒})
        if con.execute(
            "SELECT 1 FROM 续释窗 WHERE 牒号=? AND 态=?", (牒号, 开)
        ).fetchone():
            return _退(con, {"ok": False, "错码": 窗已开})
        if con.execute(
            "SELECT 1 FROM 续释窗 WHERE 牒号=? AND 态=?", (牒号, 残)
        ).fetchone():
            return _退(con, {"ok": False, "错码": 残窗无票})
        窗号 = _next(con, "切窗")
        con.execute(
            "INSERT INTO 续释窗(窗号,牒号,轨号,窗类,态,开于) VALUES(?,?,?,?,?,?)",
            (窗号, 牒号, None, 窗类, 残, _now()),
        )
        # 刻意不写续命轨、不发热切证
        return _成(con, {"ok": True, "牒号": 牒号, "窗号": 窗号, "窗类": 窗类, "证号": None})
    except Exception as e:  # pragma: no cover
        return _退(con, {"ok": False, "错码": f"门异常:{type(e).__name__}:{e}"})


def 残窗拉起(牒号: str) -> dict:
    """残窗回空：只标弃、绝不补票；之后须分窗重走。"""
    con = _con()
    con.execute("BEGIN IMMEDIATE")
    try:
        残行 = rows(
            con, "SELECT * FROM 续释窗 WHERE 牒号=? AND 态=?", (牒号, 残)
        )
        if not 残行:
            return _退(con, {"ok": False, "错码": 无开窗})
        for w in 残行:
            con.execute(
                "UPDATE 续释窗 SET 态=?, 闭于=? WHERE 窗号=?",
                (弃, _now(), w["窗号"]),
            )
        证数 = con.execute(
            "SELECT COUNT(*) c FROM 热切证 WHERE 牒号=?", (牒号,)
        ).fetchone()["c"]
        return _成(
            con,
            {
                "ok": True,
                "牒号": 牒号,
                "清数": len(残行),
                "证号": None,
                "既存证数": 证数,
            },
        )
    except Exception as e:  # pragma: no cover
        return _退(con, {"ok": False, "错码": f"门异常:{type(e).__name__}:{e}"})


def 续释切号(牒号: str) -> dict:
    """分窗串联：续窗续成 → 释窗释成，两窗两证；同窗对撞不在此路。"""
    链: list[dict] = []
    第一步 = 续窗开(牒号)
    if not 第一步["ok"]:
        return {"ok": False, "错码": 第一步["错码"], "链": 链}
    续闭 = 续窗闭(牒号, 第一步["窗号"])
    if not 续闭["ok"]:
        return {"ok": False, "错码": 续闭["错码"], "链": 链}
    链.append(续闭)
    第二步 = 释窗开(牒号)
    if not 第二步["ok"]:
        return {"ok": False, "错码": 第二步["错码"], "链": 链}
    释闭 = 释窗闭(牒号, 第二步["窗号"])
    if not 释闭["ok"]:
        return {"ok": False, "错码": 释闭["错码"], "链": 链}
    链.append(释闭)
    return {
        "ok": True,
        "牒号": 牒号,
        "链": 链,
        "续证号": 续闭["证号"],
        "释证号": 释闭["证号"],
    }


def 读热切证(证号: str | None = None, 牒号: str | None = None) -> dict:
    con = connect()
    if 证号:
        r = con.execute("SELECT * FROM 热切证 WHERE 证号=?", (证号,)).fetchone()
        con.close()
        if not r:
            return {"ok": False, "错码": 无此证}
        if 牒号 and r["牒号"] != 牒号:
            # 邻牒票禁串
            return {"ok": False, "错码": 票牒不符, "证号": 证号, "牒号": 牒号}
        return {"ok": True, "行": [dict(r)]}
    if 牒号:
        out = rows(
            con,
            "SELECT * FROM 热切证 WHERE 牒号=? ORDER BY 证号",
            (牒号,),
        )
        con.close()
        return {"ok": True, "牒号": 牒号, "行": out}
    con.close()
    return {"ok": False, "错码": 无此证}


def 用证(牒号: str, 证号: str) -> dict:
    """持票核验：证必须属于本牒，否则票牒不符。"""
    con = connect()
    r = con.execute("SELECT * FROM 热切证 WHERE 证号=?", (证号,)).fetchone()
    con.close()
    if not r:
        return {"ok": False, "错码": 无此证}
    if r["牒号"] != 牒号:
        return {"ok": False, "错码": 票牒不符, "证号": 证号, "持牒": 牒号, "本牒": r["牒号"]}
    return {"ok": True, "行": dict(r)}


def 热切流水(牒号: str | None = None, 页: int = 1, 页幅: int = 15) -> dict:
    con = connect()
    where = ""
    args: tuple = ()
    if 牒号:
        where, args = " WHERE 牒号=?", (牒号,)
    总 = con.execute(f"SELECT COUNT(*) c FROM 热切证{where}", args).fetchone()["c"]
    页 = max(1, int(页))
    页幅 = max(1, int(页幅))
    页数 = max(1, (总 + 页幅 - 1) // 页幅)
    页 = min(页, 页数)
    起 = (页 - 1) * 页幅
    out = rows(
        con,
        f"SELECT * FROM 热切证{where} ORDER BY 证号 LIMIT ? OFFSET ?",
        (*args, 页幅, 起),
    )
    con.close()
    return {"ok": True, "行": out, "总": 总, "页": 页, "页幅": 页幅, "页数": 页数}


def 导出热切流水(牒号: str | None = None) -> dict:
    con = connect()
    if 牒号:
        out = rows(con, "SELECT * FROM 热切证 WHERE 牒号=? ORDER BY 证号", (牒号,))
    else:
        out = rows(con, "SELECT * FROM 热切证 ORDER BY 证号")
    con.close()
    return {"ok": True, "牒号": 牒号, "行": out, "总数": len(out)}


def 续释门核位() -> dict:
    """址核位续释热切栏：列牒号、热切证有无、续态、释态，并钉段徽。"""
    con = connect()
    牒行 = rows(con, "SELECT * FROM 租牒本 ORDER BY 牒号")
    红由: list[str] = []
    位 = []
    for lease in 牒行:
        号 = lease["牒号"]
        开窗 = con.execute(
            "SELECT * FROM 续释窗 WHERE 牒号=? AND 态=?", (号, 开)
        ).fetchone()
        残数 = con.execute(
            "SELECT COUNT(*) c FROM 续释窗 WHERE 牒号=? AND 态=?", (号, 残)
        ).fetchone()["c"]
        证 = rows(con, "SELECT * FROM 热切证 WHERE 牒号=? ORDER BY 证号", (号,))
        续证 = [t for t in 证 if t["窗类"] == 续窗]
        释证 = [t for t in 证 if t["窗类"] == 释窗]
        if 开窗 and 开窗["窗类"] == 续窗:
            续态, 释态 = "续中", "闲"
        elif 开窗 and 开窗["窗类"] == 释窗:
            续态, 释态 = ("续成" if 续证 else "闲"), "释中"
        else:
            续态 = "续成" if 续证 else "闲"
            释态 = "释成" if 释证 else "闲"
        位.append(
            {
                "牒号": 号,
                "地址": lease["地址"],
                "牒态": lease["态"],
                "热切证有无": "有" if 证 else "无",
                "热切证数": len(证),
                "续态": 续态,
                "释态": 释态,
                "开窗": 开窗["窗类"] if 开窗 else "无",
                "在开窗号": 开窗["窗号"] if 开窗 else None,
                "残窗": 残数,
            }
        )
        if 残数:
            红由.append(f"{号} 残窗未拉起")
        if lease["态"] == "释" and 开窗:
            红由.append(f"{号} 已释却留开窗")
        if 续态 == "续成" and 释态 == "释成" and 开窗:
            红由.append(f"{号} 续释同窗画绿")

    # 无证却续释同绿：续命轨记续成/释成却找不到对应热切证
    裸轨 = con.execute(
        """
        SELECT g.轨号, g.牒号 FROM 续命轨 g
        LEFT JOIN 热切证 t ON t.轨号 = g.轨号
        WHERE g.结果文 IN ('续成','释成') AND t.证号 IS NULL
        """
    ).fetchall()
    for g in 裸轨:
        红由.append(f"{g['牒号']} 轨 {g['轨号']} 无证却绿")

    # 票串牒：证上牒号与窗上牒号不一致
    串 = con.execute(
        """
        SELECT t.证号 FROM 热切证 t
        JOIN 续释窗 w ON w.窗号 = t.窗号
        WHERE t.牒号 <> w.牒号
        """
    ).fetchall()
    for t in 串:
        红由.append(f"证 {t['证号']} 串牒")

    con.close()
    return {
        "ok": True,
        "段徽": "红" if 红由 else "绿",
        "红由": 红由,
        "行": 位,
    }


def 门夹具就位(名: str) -> dict:
    """装载 renew_rel_ok / renew_rel_torn 夹具，造可续可释活牒。"""
    from app import service

    con = connect()
    raw = con.execute("SELECT 值 FROM 元 WHERE 键=?", (f"门夹具:{名}",)).fetchone()
    con.close()
    if not raw:
        return {"ok": False, "错码": 无此夹具, "名": 名}
    import json

    spec = json.loads(raw["值"])
    r = service.开匣划段(spec["段号"])
    if not r["ok"] and r.get("错码") != "段已开":
        return r
    牒号 = []
    for i in range(int(spec["牒数"])):
        service.塞入发现笺(spec["主机指纹"])
        发 = service.签发租牒()
        if not 发["ok"]:
            return 发
        牒号.append(发["牒号"])
    果 = {"ok": True, "名": 名, "牒号": 牒号}
    if spec.get("残窗"):
        半 = 半写票(牒号[0], spec["残窗"])
        if not 半["ok"]:
            return 半
        果["残窗号"] = 半["窗号"]
        果["残牒"] = 牒号[0]
    return 果
