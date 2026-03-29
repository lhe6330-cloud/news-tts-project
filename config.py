"""
项目配置文件
"""
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# ==================== 基础配置 ====================

# 项目根目录
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 服务配置
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", 8081))

# ==================== 语音配置 ====================

# TTS 语音配置
# 可用语音：zh-CN-XiaoxiaoNeural (女，温暖亲切) / zh-CN-YunxiNeural (男，新闻播报)
TTS_VOICE = os.getenv("TTS_VOICE", "zh-CN-XiaoxiaoNeural")
TTS_RATE = os.getenv("TTS_RATE", "+10%")  # 语速加快 10%
TTS_PITCH = os.getenv("TTS_PITCH", "+0Hz")
TTS_VOLUME = os.getenv("TTS_VOLUME", "+0%")

# ==================== 存储配置 ====================

# 音频文件存储目录
AUDIO_DIR = os.path.join(BASE_DIR, "audio_files")

# 日志目录
LOG_DIR = os.path.join(BASE_DIR, "logs")

# 数据库路径
DATABASE_PATH = os.path.join(BASE_DIR, "database.db")

# 保留天数
RETENTION_DAYS = int(os.getenv("RETENTION_DAYS", 2))

# ==================== 定时任务配置 ====================

# 爬取时间（24 小时制）
MORNING_CRON = os.getenv("MORNING_CRON", "0 6 * * *")  # 每天早上 6 点
EVENING_CRON = os.getenv("EVENING_CRON", "0 18 * * *")  # 每天晚上 18 点

# ==================== 新闻爬取配置 ====================

# 央视新闻栏目 URL
CCTV_CATEGORIES = {
    "时政": "https://news.cctv.com/politics/",
    "国际": "https://news.cctv.com/world/",
    "社会": "https://news.cctv.com/society/",
    "财经": "https://finance.cctv.com/",
    "科技": "https://tech.cctv.com/",
}

# 新闻类别过滤（保留的类别）
ALLOWED_CATEGORIES = ["时政", "国际", "社会", "财经", "科技", "AI"]

# 每类别最大新闻数
MAX_NEWS_PER_CATEGORY = 15

# 最终新闻总数上限
MAX_TOTAL_NEWS = 50

# 每条评论的最大字数
MAX_COMMENT_LENGTH = 200

# ==================== 通知配置 ====================

# 通知功能暂未启用
# FEISHU_WEBHOOK_URL = os.getenv("FEISHU_WEBHOOK_URL", "")
# ENABLE_NOTIFICATION = bool(FEISHU_WEBHOOK_URL)
ENABLE_NOTIFICATION = False

# ==================== 日志配置 ====================

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
