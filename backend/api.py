import hashlib
import io
import json
import os
import secrets
import shutil
import sqlite3
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlparse

import httpx
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from .files import MAX, unpack
from .guides import BASE, VENUES, search_venue
from .intent import RULE_IDS, parse_intent
from .model import CLOUD_MODELS, cloud_key
from .workflow import new_task, run

HOME = Path(os.getenv("SG_HOME", BASE / ".local")).resolve()
HOME.mkdir(parents=True, exist_ok=True)
DB = HOME / "tasks.db"
PUBLIC = os.getenv("SG_PUBLIC", "0") == "1"
app = FastAPI(title="SubmitGuard", docs_url=None, redoc_url=None)
pool = ThreadPoolExecutor(max_workers=1)
with sqlite3.connect(DB) as db:
    db.execute(
        "CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,owner TEXT NOT NULL,data TEXT NOT NULL)"
    )
    for i, data in db.execute(
        "SELECT id,data FROM jobs WHERE json_extract(data,'$.state')='RUNNING'"
    ).fetchall():
        item = json.loads(data)
        item.update(state="ERROR", phase="ERROR", error="服务曾中断，请用原稿重新运行")
        db.execute("UPDATE jobs SET data=? WHERE id=?", (json.dumps(item), i))


@app.middleware("http")
async def identity(req: Request, call_next):
    if (
        req.method not in ("GET", "HEAD")
        and req.headers.get("origin")
        and urlparse(req.headers["origin"]).netloc != req.headers.get("host")
    ):
        return JSONResponse({"detail": "拒绝跨站请求"}, 403)
    if req.method == "POST" and (
        "transfer-encoding" in req.headers or not req.headers.get("content-length", "").isdigit()
    ):
        return JSONResponse({"detail": "请使用带 Content-Length 的固定长度请求"}, 411)
    if (
        req.headers.get("content-length", "").isdigit()
        and int(req.headers["content-length"]) > MAX + 65536
    ):
        return JSONResponse({"detail": "上传限制 20 MiB"}, 413)
    token = req.cookies.get("sg_session") or secrets.token_urlsafe(32)
    req.state.owner = hashlib.sha256(token.encode()).hexdigest()
    res = await call_next(req)
    if not req.cookies.get("sg_session"):
        res.set_cookie(
            "sg_session",
            token,
            httponly=True,
            samesite="strict",
            secure=req.url.scheme == "https",
            max_age=604800,
        )
    res.headers["X-Content-Type-Options"] = "nosniff"
    if req.url.path.startswith("/api/"):
        res.headers["Cache-Control"] = "no-store"
    return res


def get(owner, i):
    with sqlite3.connect(DB) as db:
        row = db.execute("SELECT data FROM jobs WHERE id=? AND owner=?", (i, owner)).fetchone()
    if not row:
        raise HTTPException(404, "任务不存在或会话已失效")
    return json.loads(row[0])


def save(t):
    with sqlite3.connect(DB) as db:
        db.execute("UPDATE jobs SET data=? WHERE id=?", (json.dumps(t, ensure_ascii=False), t["id"]))


def worker(t, key):
    try:
        run(t, HOME / t["id"], save, key)
    except Exception as e:
        t.update(
            state="ERROR",
            phase="ERROR",
            error=str(e)[:180]
            if isinstance(e, (ValueError, RuntimeError))
            else "处理未完成 · " + type(e).__name__,
        )
        save(t)


def submit(t, owner, key):
    with sqlite3.connect(DB) as db:
        db.execute("BEGIN IMMEDIATE")
        if (
            db.execute(
                "SELECT count(*) FROM jobs WHERE json_extract(data,'$.state')='RUNNING'"
            ).fetchone()[0]
            >= 8
        ):
            shutil.rmtree(HOME / t["id"], ignore_errors=True)
            raise HTTPException(429, "本机队列已满，请稍后重试")
        db.execute("INSERT INTO jobs VALUES(?,?,?)", (t["id"], owner, json.dumps(t)))
    pool.submit(worker, t, key)
    return {"id": t["id"]}


@app.get("/health")
def health():
    return {"status": "ok", "public": PUBLIC}


@app.get("/api/config")
def config():
    return dict(
        public=PUBLIC,
        venues=search_venue(),
        models=["offline"] if PUBLIC else [*CLOUD_MODELS, "offline"],
        configured=[] if PUBLIC else [name for name in CLOUD_MODELS if cloud_key(name)],
        sample="Rolling Forecasts for a Small Inventory Ledger",
        github="https://github.com/fuxiaoji/SubmitGuard",
    )


@app.get("/api/sample")
def sample():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.write(BASE / "templates/main.tex", "main.tex")
    return Response(
        buf.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="rolling-forecast.zip"'},
    )


@app.post("/api/intent")
def intent(
    instruction: str = Form(..., min_length=1, max_length=1000),
    provider: str = Form("deepseek"),
    api_key: str = Form(""),
):
    if PUBLIC:
        raise HTTPException(403, "自然语言任务仅在本地版提供")
    if not instruction.strip():
        raise HTTPException(422, "请输入任务描述")
    if provider not in CLOUD_MODELS or not cloud_key(provider, api_key):
        raise HTTPException(422, "请在运行设置中选择云端模型并配置 API Key")
    try:
        return parse_intent(instruction.strip(), provider, api_key)
    except (ValueError, KeyError, TypeError, RuntimeError, httpx.HTTPError):
        raise HTTPException(503, "云端解析失败，请检查模型配置和网络后重试") from None


@app.post("/api/tasks")
async def create(
    request: Request,
    venue: str = Form(...),
    mode: str = Form("audit"),
    stage: str = Form("initial"),
    source: str = Form(""),
    provider: str = Form("offline"),
    refresh: bool = Form(False),
    file: UploadFile | None = File(None),
    api_key: str = Form(""),
    paper_type: str = Form("research"),
    priority: str = Form(""),
):
    requested = list(dict.fromkeys(priority.split(","))) if priority else []
    if any(v not in RULE_IDS for v in requested):
        raise HTTPException(422, "无法识别优先检查项")
    if (
        venue not in VENUES
        or mode not in ("audit", "repair", "migrate")
        or stage not in ("initial", "revision", "final")
        or provider not in config()["models"]
        or paper_type not in ("research", "methods", "software")
    ):
        raise HTTPException(422, "未知的期刊、阶段、任务或模型配置")
    if mode == "migrate" and (source not in VENUES or source == venue):
        raise HTTPException(422, "请选择不同的来源与目标")
    if PUBLIC and (file or provider != "offline" or refresh or api_key):
        raise HTTPException(403, "演示版仅允许内置示例和本地引擎")
    if provider in CLOUD_MODELS and not cloud_key(provider, api_key):
        raise HTTPException(422, "请为本次任务输入 API Key")
    i = secrets.token_hex(16)
    name = Path(file.filename or "upload").name if file else "rolling-forecast.zip"
    blob = await file.read(MAX + 1) if file else sample().body
    try:
        main = unpack(name, blob, HOME / i / "original")
        if not main:
            raise ValueError("未找到 TeX 主文件或 PDF")
    except Exception as e:
        shutil.rmtree(HOME / i, ignore_errors=True)
        raise HTTPException(
            400, str(e)[:160] if isinstance(e, ValueError) else "无法读取压缩包或文件格式"
        ) from None
    task = new_task(i, name, venue, mode, stage, source, provider, refresh, paper_type)
    if requested:
        task["priority"] = requested
    return submit(task, request.state.owner, api_key)


@app.get("/api/tasks")
def history(request: Request):
    with sqlite3.connect(DB) as db:
        rows = db.execute(
            "SELECT data FROM jobs WHERE owner=? ORDER BY rowid DESC LIMIT 80", (request.state.owner,)
        ).fetchall()
    return [json.loads(x[0]) for x in rows]


@app.get("/api/tasks/{i}")
def task(request: Request, i: str):
    return get(request.state.owner, i)


@app.post("/api/tasks/{i}/repair")
def repair(request: Request, i: str, api_key: str = Form("")):
    old = get(request.state.owner, i)
    if old["state"] == "RUNNING":
        raise HTTPException(409, "请等待当前任务结束")
    provider = old["provider"] if not PUBLIC and old["provider"] in CLOUD_MODELS else "offline"
    if provider in CLOUD_MODELS and not cloud_key(provider, api_key):
        raise HTTPException(422, "请在运行设置中为原任务的云端模型配置 API Key 后重试")
    j = secrets.token_hex(16)
    shutil.copytree(HOME / i / "original", HOME / j / "original")
    t = new_task(
        j,
        old["name"],
        old["venue"],
        "repair",
        old["stage"],
        old["source"],
        provider,
        old["refresh"],
        old["paper_type"],
    )
    t["parent"] = i
    if old.get("priority"):
        t["priority"] = old["priority"]
    return submit(t, request.state.owner, api_key)


@app.get("/api/tasks/{i}/files/{name}")
def artifact(request: Request, i: str, name: str):
    t = get(request.state.owner, i)
    if name not in {a["name"] for a in t["artifacts"]}:
        raise HTTPException(404, "没有该文件")
    return FileResponse(
        HOME / i / "out" / name,
        filename=name,
        content_disposition_type="inline" if name.endswith(".pdf") else "attachment",
    )


@app.delete("/api/tasks/{i}")
def remove(request: Request, i: str):
    t = get(request.state.owner, i)
    if t["state"] == "RUNNING":
        raise HTTPException(409, "任务执行中，暂不能删除")
    shutil.rmtree(HOME / i)
    with sqlite3.connect(DB) as db:
        db.execute("DELETE FROM jobs WHERE id=?", (i,))
    return {"deleted": True}


app.mount("/", StaticFiles(directory=BASE / "frontend/dist", html=True, check_dir=False), name="ui")
