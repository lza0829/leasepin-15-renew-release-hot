from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app import service
from app.modules.续释热切 import renew_rel_gate as 门

api = APIRouter(prefix="/api")


class 划段体(BaseModel):
    段号: str = Field(default="段甲")


class 发现体(BaseModel):
    主机指纹: str = Field(default="机甲")


class 牒体(BaseModel):
    牒号: str


class 窗号体(BaseModel):
    牒号: str
    窗号: str | None = None


class 半写体(BaseModel):
    牒号: str
    窗类: str = Field(default="续窗")


class 证读体(BaseModel):
    证号: str | None = None
    牒号: str | None = None


class 用证体(BaseModel):
    牒号: str
    证号: str


class 流水体(BaseModel):
    牒号: str | None = None
    页: int = Field(default=1, ge=1)
    页幅: int = Field(default=15, ge=1, le=100)


class 导出体(BaseModel):
    牒号: str | None = None


class 夹具体(BaseModel):
    名: str


@api.get("/址况览")
def 址况览():
    return service.址况览()


@api.get("/列表/{name}")
def 列表(name: str):
    return service.列表(name)


@api.get("/址核位")
def 址核位():
    return service.址核位()


@api.post("/址面卸净")
def 址面卸净():
    return service.址面卸净()


@api.post("/开匣划段")
def 开匣划段(body: 划段体):
    return service.开匣划段(body.段号)


@api.post("/塞入发现笺")
def 塞入发现笺(body: 发现体):
    return service.塞入发现笺(body.主机指纹)


@api.post("/签发租牒")
def 签发租牒():
    return service.签发租牒()


@api.post("/延牒加代")
def 延牒加代():
    return service.延牒加代()


@api.post("/收牒还址")
def 收牒还址():
    return service.收牒还址()


@api.post("/记入争址阱")
def 记入争址阱():
    return service.记入争址阱()


@api.post("/合阱收址")
def 合阱收址():
    return service.合阱收址()


@api.post("/发址砍半票")
def 发址砍半票():
    return service.发址砍半票()


# ---- 续释热切门（renew_rel_gate）----
@api.post("/续窗开")
def 续窗开(body: 牒体):
    return 门.续窗开(body.牒号)


@api.post("/续窗闭")
def 续窗闭(body: 窗号体):
    return 门.续窗闭(body.牒号, body.窗号)


@api.post("/释窗开")
def 释窗开(body: 牒体):
    return 门.释窗开(body.牒号)


@api.post("/释窗闭")
def 释窗闭(body: 窗号体):
    return 门.释窗闭(body.牒号, body.窗号)


@api.post("/半写票")
def 半写票(body: 半写体):
    return 门.半写票(body.牒号, body.窗类)


@api.post("/残窗拉起")
def 残窗拉起(body: 牒体):
    return 门.残窗拉起(body.牒号)


@api.post("/续释切号")
def 续释切号(body: 牒体):
    return 门.续释切号(body.牒号)


@api.post("/读热切证")
def 读热切证(body: 证读体):
    return 门.读热切证(body.证号, body.牒号)


@api.post("/用证")
def 用证(body: 用证体):
    return 门.用证(body.牒号, body.证号)


@api.post("/热切流水")
def 热切流水(body: 流水体):
    return 门.热切流水(body.牒号, body.页, body.页幅)


@api.post("/导出热切流水")
def 导出热切流水(body: 导出体):
    return 门.导出热切流水(body.牒号)


@api.get("/续释门核位")
def 续释门核位():
    return 门.续释门核位()


@api.post("/门夹具就位")
def 门夹具就位(body: 夹具体):
    return 门.门夹具就位(body.名)
