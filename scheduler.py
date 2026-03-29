"""
定时任务调度器
"""
import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime
import os
import sys

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import (
    MORNING_CRON,
    EVENING_CRON,
    AUDIO_DIR,
    DATABASE_PATH,
    TTS_VOICE,
    TTS_RATE,
    TTS_PITCH,
    TTS_VOLUME,
    RETENTION_DAYS,
)
from scrapers.cctv_playwright import CCTVScraper
from services.tts import TTSService
from services.database import Database
from services.cleaner import NewsFilter, TextCleaner


class NewsScheduler:
    """新闻调度器"""

    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.db = Database(DATABASE_PATH)
        self.tts = TTSService(
            voice=TTS_VOICE,
            rate=TTS_RATE,
            pitch=TTS_PITCH,
            volume=TTS_VOLUME,
        )
        self.filter = NewsFilter()

    def start(self):
        """启动调度器"""
        # 添加早间任务（每天 6:00）
        self.scheduler.add_job(
            self.morning_task,
            CronTrigger.from_crontab(MORNING_CRON),
            id="morning_task",
            name="早间新闻爬取",
        )

        # 添加晚间任务（每天 18:00）
        self.scheduler.add_job(
            self.evening_task,
            CronTrigger.from_crontab(EVENING_CRON),
            id="evening_task",
            name="晚间新闻爬取",
        )

        # 添加清理任务（每天 6:30）
        self.scheduler.add_job(
            self.cleanup_task,
            CronTrigger.from_crontab("30 6 * * *"),
            id="cleanup_task",
            name="清理旧数据",
        )

        self.scheduler.start()
        print("调度器已启动")
        print(f"  - 早间任务：{MORNING_CRON}")
        print(f"  - 晚间任务：{EVENING_CRON}")
        print(f"  - 清理任务：30 6 * * *")

    def stop(self):
        """停止调度器"""
        self.scheduler.shutdown()
        print("调度器已停止")

    async def morning_task(self):
        """早间任务"""
        print(f"\n[{datetime.now()}] 开始执行早间任务...")
        await self.run_task("morning")

    async def evening_task(self):
        """晚间任务"""
        print(f"\n[{datetime.now()}] 开始执行晚间任务...")
        await self.run_task("evening")

    async def run_task(self, period: str):
        """
        执行新闻爬取和生成任务

        Args:
            period: 时段（morning/evening）
        """
        date = datetime.now().strftime("%Y-%m-%d")
        period_name = "早间版" if period == "morning" else "晚间版"

        try:
            # 1. 爬取新闻
            print("正在爬取新闻...")
            scraper = CCTVScraper(headless=True)
            news_list = await scraper.fetch_recent_news(hours=12, max_per_category=15)
            await scraper.close()

            if not news_list:
                raise Exception("未爬取到新闻")

            print(f"爬取到 {len(news_list)} 条新闻")

            # 2. 筛选和清洗
            print("正在筛选新闻...")
            filtered_news = self.filter.filter_news(news_list)
            filtered_news = self.filter.deduplicate_news(filtered_news)

            print(f"筛选后剩余 {len(filtered_news)} 条新闻")

            # 3. 整理文本内容
            print("正在整理文本...")
            full_text = self._compile_news_text(filtered_news)

            # 4. 生成音频
            print("正在生成音频...")
            audio_filename = f"{date}_{period}.mp3"
            audio_path = os.path.join(AUDIO_DIR, audio_filename)

            success = await self.tts.generate_speech(full_text, audio_path)

            if not success:
                raise Exception("音频生成失败")

            # 5. 保存到数据库
            print("正在保存记录...")
            await self.db.insert_audio(
                date=date,
                period=period,
                file_path=audio_path,
                news_content=full_text,
                news_list=filtered_news,
            )

            print(f"[{datetime.now()}] {period_name}任务完成")

        except Exception as e:
            print(f"[{datetime.now()}] {period_name}任务失败：{e}")

    async def cleanup_task(self):
        """清理旧数据任务"""
        print(f"\n[{datetime.now()}] 开始执行清理任务...")

        try:
            # 删除数据库记录
            deleted = await self.db.delete_old_records(retention_days=RETENTION_DAYS)
            print(f"删除数据库记录：{deleted} 条")

            # 删除音频文件
            self._cleanup_audio_files()

            print(f"[{datetime.now()}] 清理任务完成")

        except Exception as e:
            print(f"清理任务失败：{e}")

    def _compile_news_text(self, news_list: list) -> str:
        """
        编译新闻文本（用于 TTS）

        Args:
            news_list: 新闻列表

        Returns:
            完整的播报名本
        """
        lines = []

        # 开场白
        date = datetime.now().strftime("%Y 年%m 月%d 日")
        lines.append(f"早上好，今天是{date}，欢迎收听新闻播报。")
        lines.append("")

        # 新闻内容
        for i, news in enumerate(news_list, 1):
            title = news.get("title", "")
            content = news.get("content", "")
            category = news.get("category", "")

            lines.append(f"第{i}条新闻：{title}")
            lines.append(content)
            lines.append("")

        # 结束语
        lines.append("感谢收听，我们下次再见。")

        return "\n".join(lines)

    def _get_file_size(self, file_path: str) -> str:
        """获取文件大小（格式化）"""
        try:
            size_bytes = os.path.getsize(file_path)
            size_mb = size_bytes / (1024 * 1024)
            return f"{size_mb:.1f} MB"
        except:
            return "未知"

    def _cleanup_audio_files(self):
        """清理超过保留天数的音频文件"""
        cutoff_date = datetime.now().timestamp() - (RETENTION_DAYS * 24 * 60 * 60)

        for filename in os.listdir(AUDIO_DIR):
            if not filename.endswith(".mp3"):
                continue

            file_path = os.path.join(AUDIO_DIR, filename)
            file_mtime = os.path.getmtime(file_path)

            if file_mtime < cutoff_date:
                try:
                    os.remove(file_path)
                    print(f"删除过期文件：{filename}")
                except Exception as e:
                    print(f"删除文件失败 {filename}: {e}")


# 测试函数
async def test_scheduler():
    """测试调度器"""
    scheduler = NewsScheduler()

    # 手动执行一次任务
    print("手动执行早间任务...")
    await scheduler.run_task("morning")

    return True


if __name__ == "__main__":
    asyncio.run(test_scheduler())
