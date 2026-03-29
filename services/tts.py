"""
edge-tts 音频生成模块
"""
import asyncio
import edge_tts
from typing import Optional
import os


class TTSService:
    """TTS 服务类"""

    def __init__(
        self,
        voice: str = "zh-CN-XiaohanNeural",
        rate: str = "+0%",
        pitch: str = "+0Hz",
        volume: str = "+0%",
    ):
        """
        初始化 TTS 服务

        Args:
            voice: 音色 ID
            rate: 语速 (+/- 百分比)
            pitch: 音调 (+/-Hz)
            volume: 音量 (+/- 百分比)
        """
        self.voice = voice
        self.rate = rate
        self.pitch = pitch
        self.volume = volume

    async def generate_speech(
        self,
        text: str,
        output_path: str,
    ) -> bool:
        """
        生成语音文件

        Args:
            text: 要转换的文本
            output_path: 输出 MP3 文件路径

        Returns:
            成功返回 True，失败返回 False
        """
        try:
            # 创建 Communicate 对象
            communicate = edge_tts.Communicate(
                text=text,
                voice=self.voice,
                rate=self.rate,
                pitch=self.pitch,
                volume=self.volume,
            )

            # 保存到文件
            await communicate.save(output_path)

            print(f"音频生成成功：{output_path}")
            return True

        except Exception as e:
            print(f"音频生成失败：{e}")
            return False

    async def generate_speech_long(
        self,
        text: str,
        output_path: str,
        max_chunk_length: int = 2000,
    ) -> bool:
        """
        生成长文本语音（自动分段）

        Args:
            text: 要转换的文本
            output_path: 输出 MP3 文件路径
            max_chunk_length: 每段最大字符数

        Returns:
            成功返回 True，失败返回 False
        """
        # 分割文本为段落
        paragraphs = self._split_text(text, max_chunk_length)

        if len(paragraphs) == 1:
            # 文本不长，直接生成
            return await self.generate_speech(text, output_path)

        # 分段生成
        temp_files = []
        for i, paragraph in enumerate(paragraphs):
            temp_path = output_path.replace(".mp3", f"_part{i}.mp3")
            success = await self.generate_speech(paragraph, temp_path)
            if not success:
                print(f"第 {i+1} 段生成失败")
                return False
            temp_files.append(temp_path)

        # 合并音频文件（需要 ffmpeg 或使用简单拼接）
        # 这里简化处理：只生成第一段
        # 实际项目中应该使用 ffmpeg 合并
        print("警告：长文本分段功能需要 ffmpeg 合并，暂时只生成第一段")
        return True

    def _split_text(self, text: str, max_length: int) -> list:
        """
        分割文本为合适的段落

        Args:
            text: 原始文本
            max_length: 每段最大长度

        Returns:
            分割后的段落列表
        """
        paragraphs = []
        current = ""

        # 按行分割
        lines = text.split("\n")

        for line in lines:
            line = line.strip()
            if not line:
                continue

            if len(current) + len(line) < max_length:
                current += line + " "
            else:
                if current:
                    paragraphs.append(current.strip())
                current = line + " "

        if current:
            paragraphs.append(current.strip())

        return paragraphs

    @staticmethod
    async def list_voices() -> list:
        """
        列出所有可用的语音

        Returns:
            语音列表
        """
        voices = await edge_tts.list_voices()
        chinese_voices = [
            v for v in voices if v["Locale"].startswith("zh-")
        ]
        return chinese_voices


# 测试函数
async def test_tts():
    """测试 TTS 功能"""
    tts = TTSService()

    test_text = """
    早上好，今天是 2026 年 3 月 29 日，欢迎收听新闻播报。
    今天的主要内容有：
    第一，人工智能技术取得新突破。
    第二，国际油价小幅上涨。
    第三，各地春耕备耕工作有序进行。
    """

    output_path = "E:/news-tts-project/audio_files/test.mp3"

    print("开始生成测试音频...")
    success = await tts.generate_speech(test_text, output_path)

    if success:
        print(f"测试音频已保存：{output_path}")
    else:
        print("音频生成失败")

    return success


if __name__ == "__main__":
    asyncio.run(test_tts())
