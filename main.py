"""
FastAPI 主程序
"""
import asyncio
from fastapi import FastAPI, HTTPException, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.requests import Request
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import os
import sys

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import (
    HOST,
    PORT,
    AUDIO_DIR,
    DATABASE_PATH,
    LOG_DIR,
    TTS_VOICE,
    TTS_RATE,
    TTS_PITCH,
    TTS_VOLUME,
    RETENTION_DAYS,
)
from services.database import Database
from scheduler import NewsScheduler

# 创建 FastAPI 应用
app = FastAPI(
    title="新闻语音播报系统",
    description="每天定时爬取新闻并转换为音频",
    version="1.3.0",
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载静态文件目录（音频文件）
app.mount("/audio_files", StaticFiles(directory=AUDIO_DIR), name="audio_files")

# 配置模板
templates = Jinja2Templates(directory="templates")

# 初始化数据库
db = Database(DATABASE_PATH)

# 初始化调度器
scheduler = NewsScheduler()


# ==================== 页面路由 ====================


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """主页 - 显示最近 2 天的新闻列表"""
    try:
        # 获取最近的记录
        records = await db.get_recent_records(days=RETENTION_DAYS)

        # 按日期和时段分组
        grouped = {}
        for record in records:
            date = record["date"]
            period = record["period"]
            if date not in grouped:
                grouped[date] = {}
            grouped[date][period] = record

        return templates.TemplateResponse(
            "index.html",
            {
                "request": request,
                "grouped": grouped,
                "dates": sorted(grouped.keys(), reverse=True),
            },
        )
    except Exception as e:
        return HTMLResponse(f"<h1>错误</h1><p>{e}</p>", status_code=500)


# ==================== API 路由 ====================


@app.get("/api/dates")
async def get_dates():
    """获取可用的日期列表"""
    try:
        dates = await db.get_available_dates()
        return JSONResponse({"dates": dates})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/audio/{date}/{period}")
async def get_audio(date: str, period: str):
    """获取音频文件（流式传输）"""
    try:
        # 验证日期格式
        from datetime import datetime

        datetime.strptime(date, "%Y-%m-%d")

        if period not in ["morning", "evening"]:
            raise HTTPException(status_code=400, detail="无效的时段")

        # 查询记录
        record = await db.get_audio_record(date, period)
        if not record:
            raise HTTPException(status_code=404, detail="未找到音频文件")

        file_path = record["file_path"]

        if not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail="音频文件不存在")

        return FileResponse(
            file_path,
            media_type="audio/mpeg",
            filename=os.path.basename(file_path),
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/news/{date}/{period}")
async def get_news(date: str, period: str):
    """获取新闻文字内容"""
    try:
        # 验证日期格式
        from datetime import datetime

        datetime.strptime(date, "%Y-%m-%d")

        if period not in ["morning", "evening"]:
            raise HTTPException(status_code=400, detail="无效的时段")

        # 查询记录
        record = await db.get_audio_record(date, period)
        if not record:
            raise HTTPException(status_code=404, detail="未找到记录")

        return JSONResponse(
            {
                "date": date,
                "period": period,
                "period_name": "早间版" if period == "morning" else "晚间版",
                "content": record.get("news_content", ""),
                "news_list": await db.get_news_list(date, period),
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/health")
async def health_check():
    """健康检查"""
    return JSONResponse(
        {
            "status": "ok",
            "timestamp": asyncio.get_event_loop().time(),
        }
    )


# ==================== 后台任务 ====================


@app.on_event("startup")
async def startup_event():
    """应用启动时执行"""
    print("应用启动中...")

    # 确保目录存在
    os.makedirs(AUDIO_DIR, exist_ok=True)
    os.makedirs(LOG_DIR, exist_ok=True)

    # 启动调度器
    scheduler.start()

    print(f"服务已启动：http://{HOST}:{PORT}")


@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭时执行"""
    print("应用关闭中...")
    scheduler.stop()


# ==================== 主程序入口 ====================


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host=HOST,
        port=PORT,
    )
