"""
企业微信通知模块
"""
import requests
import json
from typing import Optional


class WeChatNotifier:
    """企业微信机器人通知"""

    def __init__(self, webhook_url: str):
        """
        初始化通知器

        Args:
            webhook_url: 企业微信机器人 Webhook URL
        """
        self.webhook_url = webhook_url

    def send_message(self, title: str, content: str) -> bool:
        """
        发送 Markdown 消息

        Args:
            title: 消息标题
            content: 消息内容（Markdown 格式）

        Returns:
            成功返回 True
        """
        if not self.webhook_url:
            print("Webhook URL 未配置")
            return False

        data = {
            "msgtype": "markdown",
            "markdown": {
                "content": f"## {title}\n\n{content}"
            },
        }

        try:
            response = requests.post(
                self.webhook_url,
                data=json.dumps(data),
                headers={"Content-Type": "application/json"},
                timeout=10,
            )

            result = response.json()
            if result.get("errcode") == 0:
                print("通知发送成功")
                return True
            else:
                print(f"通知发送失败：{result}")
                return False

        except Exception as e:
            print(f"发送通知异常：{e}")
            return False

    def send_success_notification(
        self,
        date: str,
        period: str,
        news_count: int,
        audio_duration: str,
        file_size: str,
        server_url: str,
    ) -> bool:
        """
        发送成功通知

        Args:
            date: 日期
            period: 时段（morning/evening）
            news_count: 新闻数量
            audio_duration: 音频时长
            file_size: 文件大小
            server_url: 服务器地址
        """
        period_name = "早间版" if period == "morning" else "晚间版"

        title = "📰 新闻播报生成完成"
        content = f"""
> 日期：{date} {period_name}
> 新闻数量：{news_count} 条
> 音频时长：{audio_duration}
> 文件大小：{file_size}

🔗 [立即收听]({server_url})
"""

        return self.send_message(title, content)

    def send_error_notification(
        self,
        date: str,
        period: str,
        error_message: str,
        suggestion: str = "",
    ) -> bool:
        """
        发送失败告警通知

        Args:
            date: 日期
            period: 时段
            error_message: 错误信息
            suggestion: 建议操作
        """
        period_name = "早间版" if period == "morning" else "晚间版"

        title = "⚠️ 新闻播报生成失败"
        content = f"""
> 日期：{date} {period_name}
> 错误：{error_message}

{suggestion if suggestion else "请检查服务器状态或查看日志。"}
"""

        return self.send_message(title, content)


# 测试函数
def test_notifier():
    """测试通知功能"""
    # 注意：需要替换为真实的 Webhook URL
    webhook_url = ""  # 从环境变量或配置文件读取

    if not webhook_url:
        print("请配置 Webhook URL 后再测试")
        return

    notifier = WeChatNotifier(webhook_url)

    # 测试成功通知
    print("测试成功通知...")
    notifier.send_success_notification(
        date="2026-03-29",
        period="morning",
        news_count=35,
        audio_duration="18 分钟",
        file_size="15.2 MB",
        server_url="http://localhost:8081",
    )

    # 测试失败通知
    print("\n测试失败通知...")
    notifier.send_error_notification(
        date="2026-03-29",
        period="evening",
        error_message="央视新闻爬取失败 - 连接超时",
        suggestion="请检查网络连接或稍后重试。",
    )


if __name__ == "__main__":
    test_notifier()
