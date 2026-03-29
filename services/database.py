"""
SQLite 数据库模块
"""
import aiosqlite
import json
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import os
import asyncio


class Database:
    """数据库操作类"""

    def __init__(self, db_path: str):
        """
        初始化数据库

        Args:
            db_path: 数据库文件路径
        """
        self.db_path = db_path
        self._init_table()

    def _init_table(self):
        """初始化数据表"""
        # 检查是否有正在运行的事件循环
        try:
            loop = asyncio.get_running_loop()
            # 如果有运行的循环，创建一个任务来创建表
            loop.create_task(self._create_tables())
        except RuntimeError:
            # 没有运行的循环，直接创建
            asyncio.run(self._create_tables())

    async def _create_tables(self):
        """创建数据表"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS news_audio (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    period TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    news_content TEXT,
                    news_list TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(date, period)
                )
            """
            )
            await db.commit()

    async def insert_audio(
        self,
        date: str,
        period: str,
        file_path: str,
        news_content: str,
        news_list: List[Dict],
    ) -> bool:
        """
        插入音频记录

        Args:
            date: 日期 (YYYY-MM-DD)
            period: 时段 (morning/evening)
            file_path: MP3 文件路径
            news_content: 完整新闻文字内容
            news_list: 新闻列表（字典列表）

        Returns:
            成功返回 True
        """
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    """
                    INSERT OR REPLACE INTO news_audio
                    (date, period, file_path, news_content, news_list, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                """,
                    (
                        date,
                        period,
                        file_path,
                        news_content,
                        json.dumps(news_list, ensure_ascii=False),
                        datetime.now(),
                    ),
                )
                await db.commit()
            return True
        except Exception as e:
            print(f"插入数据库失败：{e}")
            return False

    async def get_audio_record(
        self, date: str, period: str
    ) -> Optional[Dict]:
        """
        获取音频记录

        Args:
            date: 日期
            period: 时段

        Returns:
            记录字典，不存在返回 None
        """
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM news_audio WHERE date = ? AND period = ?",
                (date, period),
            )
            row = await cursor.fetchone()

            if row:
                return dict(row)
            return None

    async def get_recent_records(self, days: int = 2) -> List[Dict]:
        """
        获取最近 N 天的记录

        Args:
            days: 天数

        Returns:
            记录列表
        """
        cutoff_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")

        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                """
                SELECT * FROM news_audio
                WHERE date >= ?
                ORDER BY date DESC, period DESC
            """,
                (cutoff_date,),
            )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_available_dates(self) -> List[str]:
        """
        获取可用的日期列表

        Returns:
            日期列表
        """
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "SELECT DISTINCT date FROM news_audio ORDER BY date DESC"
            )
            rows = await cursor.fetchall()
            return [row[0] for row in rows]

    async def delete_old_records(self, retention_days: int = 2) -> int:
        """
        删除超过保留天数的记录

        Args:
            retention_days: 保留天数

        Returns:
            删除的记录数
        """
        cutoff_date = (datetime.now() - timedelta(days=retention_days)).strftime(
            "%Y-%m-%d"
        )

        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "DELETE FROM news_audio WHERE date < ?", (cutoff_date,)
            )
            await db.commit()
            return cursor.rowcount

    async def get_news_list(self, date: str, period: str) -> List[Dict]:
        """
        获取指定日期的新闻列表

        Args:
            date: 日期
            period: 时段

        Returns:
            新闻列表
        """
        record = await self.get_audio_record(date, period)
        if record and record.get("news_list"):
            return json.loads(record["news_list"])
        return []

    async def get_news_content(self, date: str, period: str) -> str:
        """
        获取完整新闻文字内容

        Args:
            date: 日期
            period: 时段

        Returns:
            文字内容
        """
        record = await self.get_audio_record(date, period)
        if record:
            return record.get("news_content", "")
        return ""

    async def close(self):
        """关闭数据库连接"""
        pass  # aiosqlite 使用上下文管理器，不需要手动关闭


# 测试函数
async def test_database():
    """测试数据库功能"""
    db = Database("E:/news-tts-project/database.db")

    # 测试插入
    print("测试插入记录...")
    success = await db.insert_audio(
        date="2026-03-29",
        period="morning",
        file_path="E:/news-tts-project/audio_files/2026-03-29_morning.mp3",
        news_content="这是测试新闻内容",
        news_list=[
            {"title": "测试新闻 1", "content": "内容 1"},
            {"title": "测试新闻 2", "content": "内容 2"},
        ],
    )
    print(f"插入结果：{success}")

    # 测试查询
    print("\n测试查询记录...")
    record = await db.get_audio_record("2026-03-29", "morning")
    print(f"查询结果：{record}")

    # 测试获取日期列表
    print("\n测试获取日期列表...")
    dates = await db.get_available_dates()
    print(f"可用日期：{dates}")

    return True


if __name__ == "__main__":
    import asyncio

    asyncio.run(test_database())
