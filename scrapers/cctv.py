"""
央视新闻爬虫模块
"""
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import re
import time

# 请求头配置
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Referer": "https://www.cctv.com/",
}

# 央视新闻栏目 URL 配置
CCTV_CATEGORIES = {
    "时政": "https://news.cctv.com/politics/",
    "国际": "https://news.cctv.com/world/",
    "社会": "https://news.cctv.com/society/",
    "财经": "https://finance.cctv.com/",
    "科技": "https://tech.cctv.com/",
}


class CCTVScraper:
    """央视新闻爬虫"""

    def __init__(self, timeout: int = 10):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(HEADERS)

    def fetch_news_list(
        self, category: str, max_count: int = 20
    ) -> List[Dict]:
        """
        获取指定栏目的新闻列表

        Args:
            category: 栏目名称（时政、国际、社会、财经、科技）
            max_count: 最大获取数量

        Returns:
            新闻列表，每项包含：title, url, publish_time, summary
        """
        if category not in CCTV_CATEGORIES:
            print(f"未知栏目：{category}")
            return []

        url = CCTV_CATEGORIES[category]
        news_list = []

        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            response.encoding = "utf-8"

            soup = BeautifulSoup(response.text, "lxml")

            # 尝试多种常见的新闻列表结构
            # 方案 1: 查找带有新闻链接的列表项
            items = soup.find_all("a", href=re.compile(r"/video/|/article/"))

            for item in items[: max_count * 2]:  # 多找一些，后面会过滤
                title = item.get_text(strip=True)
                href = item.get("href", "")

                # 跳过空标题和无效链接
                if not title or not href:
                    continue

                # 补齐完整 URL
                if href.startswith("//"):
                    href = "https:" + href
                elif href.startswith("/"):
                    href = "https://news.cctv.com" + href

                # 提取发布时间（如果有）
                publish_time = self._extract_publish_time(item)

                news_list.append(
                    {
                        "title": title,
                        "url": href,
                        "publish_time": publish_time,
                        "category": category,
                        "summary": "",
                    }
                )

                if len(news_list) >= max_count:
                    break

        except Exception as e:
            print(f"爬取 {category} 栏目失败：{e}")

        return news_list

    def _extract_publish_time(self, element) -> Optional[datetime]:
        """从页面元素中提取发布时间"""
        # 尝试多种常见的时间格式
        time_patterns = [
            r"(\d{4}) 年 (\d{2}) 月 (\d{2}) 日 (\d{2}):(\d{2})",
            r"(\d{4})-(\d{2})-(\d{2}) (\d{2}):(\d{2})",
            r"(\d{4})/(\d{2})/(\d{2}) (\d{2}):(\d{2})",
        ]

        text = element.get_text()
        for pattern in time_patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    return datetime(
                        int(match.group(1)),
                        int(match.group(2)),
                        int(match.group(3)),
                        int(match.group(4)),
                        int(match.group(5)),
                    )
                except:
                    continue

        # 如果没有找到时间，返回 None（后续会处理）
        return None

    def fetch_news_detail(self, url: str) -> Dict:
        """
        获取新闻详情

        Args:
            url: 新闻 URL

        Returns:
            包含 title, content, publish_time 的字典
        """
        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            response.encoding = "utf-8"

            soup = BeautifulSoup(response.text, "lxml")

            # 提取标题
            title = ""
            title_tags = soup.find_all(
                "h1", class_=re.compile(r"title|tit", re.I)
            )
            if title_tags:
                title = title_tags[0].get_text(strip=True)
            else:
                # 尝试其他常见标题位置
                title_tag = soup.find("title")
                if title_tag:
                    title = title_tag.get_text(strip=True)
                    # 去除"央视网"等后缀
                    title = re.sub(r"[_-] 央视网.*", "", title)

            # 提取正文内容
            content = self._extract_content(soup)

            # 提取发布时间
            publish_time = self._extract_detail_publish_time(soup)

            return {
                "title": title,
                "content": content,
                "publish_time": publish_time,
                "url": url,
            }

        except Exception as e:
            print(f"爬取新闻详情失败 {url}: {e}")
            return {"title": "", "content": "", "publish_time": None, "url": url}

    def _extract_content(self, soup: BeautifulSoup) -> str:
        """从详情页提取正文内容"""
        content_parts = []

        # 尝试常见的内容容器
        content_containers = soup.find_all(
            "div", class_=re.compile(r"content|article|cnt|center", re.I)
        )

        for container in content_containers:
            # 提取段落
            paragraphs = container.find_all("p")
            for p in paragraphs:
                text = p.get_text(strip=True)
                # 过滤掉无关内容
                if text and len(text) > 10:
                    # 去除广告、推荐等
                    if not re.search(r"推荐 | 猜你喜欢 | 相关", text):
                        content_parts.append(text)

        # 如果没有找到内容，尝试直接提取
        if not content_parts:
            # 提取所有段落
            for p in soup.find_all("p"):
                text = p.get_text(strip=True)
                if text and len(text) > 20:
                    content_parts.append(text)

        return "\n\n".join(content_parts)

    def _extract_detail_publish_time(self, soup: BeautifulSoup) -> Optional[datetime]:
        """从详情页提取发布时间"""
        # 尝试常见的时间元素
        time_patterns = [
            {"class": re.compile(r"time|date|pub", re.I)},
            {"name": "span", "class": re.compile(r"source", re.I)},
        ]

        for pattern in time_patterns:
            time_elem = soup.find(**pattern)
            if time_elem:
                text = time_elem.get_text()
                # 解析时间
                for fmt in [
                    "%Y 年%m 月%d 日 %H:%M",
                    "%Y-%m-%d %H:%M",
                    "%Y/%m/%d %H:%M",
                    "%Y 年%m 月%d 日",
                    "%Y-%m-%d",
                ]:
                    try:
                        return datetime.strptime(text.strip(), fmt)
                    except:
                        continue

        return None

    def fetch_recent_news(
        self, hours: int = 12, max_per_category: int = 15
    ) -> List[Dict]:
        """
        获取最近 N 小时内的新闻

        Args:
            hours: 时间范围（小时）
            max_per_category: 每类别最大数量

        Returns:
            过滤后的新闻列表
        """
        cutoff_time = datetime.now() - timedelta(hours=hours)
        all_news = []

        for category in CCTV_CATEGORIES.keys():
            print(f"正在爬取 {category} 栏目...")
            news_list = self.fetch_news_list(category, max_per_category)

            for news in news_list:
                # 如果有时问信息，过滤掉太早的新闻
                if news.get("publish_time"):
                    if news["publish_time"] < cutoff_time:
                        continue

                # 获取详情
                if news.get("url"):
                    # 添加延迟，避免反爬
                    time.sleep(0.5)
                    detail = self.fetch_news_detail(news["url"])
                    news["content"] = detail.get("content", "")
                    if detail.get("publish_time"):
                        news["publish_time"] = detail["publish_time"]

                all_news.append(news)

            # 每爬取一个栏目稍作休息
            time.sleep(1)

        # 按发布时间排序
        all_news.sort(key=lambda x: x.get("publish_time") or datetime.min, reverse=True)

        return all_news


# 测试函数
def test_scraper():
    """测试爬虫功能"""
    scraper = CCTVScraper()

    print("测试：获取时政新闻列表")
    news_list = scraper.fetch_news_list("时政", max_count=5)
    print(f"获取到 {len(news_list)} 条新闻")

    for news in news_list[:3]:
        print(f"  - {news['title'][:50]}...")

    return news_list


if __name__ == "__main__":
    test_scraper()
