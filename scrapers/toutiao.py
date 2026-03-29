"""
今日头条评论爬虫模块
注意：今日头条有较强的反爬措施，此模块可能需要调整
"""
import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Optional
import re
import time
import json

# 请求头配置
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Referer": "https://www.toutiao.com/",
}


class ToutiaoScraper:
    """今日头条评论爬虫"""

    def __init__(self, timeout: int = 10):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(HEADERS)

    def search_news(self, keyword: str, max_count: int = 5) -> List[Dict]:
        """
        搜索今日头条新闻

        Args:
            keyword: 搜索关键词（新闻标题）
            max_count: 最大返回数量

        Returns:
            搜索结果列表
        """
        # 今日头条搜索 URL
        search_url = f"https://www.toutiao.com/search/?keyword={keyword}"
        results = []

        try:
            response = self.session.get(search_url, timeout=self.timeout)
            response.raise_for_status()
            response.encoding = "utf-8"

            soup = BeautifulSoup(response.text, "lxml")

            # 尝试查找搜索结果
            # 注意：今日头条使用动态加载，可能需要 Selenium 或 Playwright
            items = soup.find_all("div", class_=re.compile(r"result|item|card", re.I))

            for item in items[: max_count * 2]:
                title_elem = item.find(
                    "a", href=re.compile(r"/article/|/item/")
                )
                if title_elem:
                    title = title_elem.get_text(strip=True)
                    href = title_elem.get("href", "")

                    # 补齐完整 URL
                    if href.startswith("//"):
                        href = "https:" + href
                    elif href.startswith("/"):
                        href = "https://www.toutiao.com" + href

                    if title and href and "toutiao.com" in href:
                        results.append(
                            {
                                "title": title,
                                "url": href,
                                "source": "今日头条",
                            }
                        )

                        if len(results) >= max_count:
                            break

        except Exception as e:
            print(f"搜索今日头条失败：{e}")

        return results

    def fetch_comments(
        self, url: str, max_count: int = 20
    ) -> List[Dict]:
        """
        获取文章评论

        Args:
            url: 文章 URL
            max_count: 最大评论数量

        Returns:
            评论列表，每项包含：content, user, likes
        """
        comments = []

        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            response.encoding = "utf-8"

            # 方法 1: 尝试从 HTML 中提取评论
            soup = BeautifulSoup(response.text, "lxml")

            # 查找评论区域
            comment_containers = soup.find_all(
                "div", class_=re.compile(r"comment|reply", re.I)
            )

            for container in comment_containers:
                comment_elems = container.find_all(
                    "div", class_=re.compile(r"content|text", re.I)
                )

                for elem in comment_elems[:max_count]:
                    content = elem.get_text(strip=True)
                    if content and len(content) > 5:
                        comments.append(
                            {
                                "content": content,
                                "user": "",
                                "likes": 0,
                            }
                        )

                        if len(comments) >= max_count:
                            break

                if comments:
                    break

            # 方法 2: 尝试从 API 获取评论（需要分析实际 API）
            if not comments:
                comments = self._fetch_comments_from_api(url, max_count)

        except Exception as e:
            print(f"获取评论失败 {url}: {e}")

        return comments

    def _fetch_comments_from_api(
        self, url: str, max_count: int = 20
    ) -> List[Dict]:
        """
        尝试从 API 获取评论
        注意：这可能需要特定的参数和 token
        """
        # 提取文章 ID
        article_id = self._extract_article_id(url)
        if not article_id:
            return []

        # 今日头条评论 API（可能需要更新）
        api_url = f"https://www.toutiao.com/api/article/v2/{article_id}/comments/"

        params = {
            "count": max_count,
            "cursor": 0,
            "tab": "",
        }

        try:
            response = self.session.get(api_url, params=params, timeout=self.timeout)
            if response.status_code == 200:
                data = response.json()
                # 解析评论数据
                comment_list = data.get("data", {}).get("comments", [])
                for comment in comment_list[:max_count]:
                    comments.append(
                        {
                            "content": comment.get("text", ""),
                            "user": comment.get("user", {}).get("name", ""),
                            "likes": comment.get("digg_count", 0),
                        }
                    )
        except Exception as e:
            print(f"API 获取评论失败：{e}")

        return []

    def _extract_article_id(self, url: str) -> Optional[str]:
        """从 URL 中提取文章 ID"""
        # 常见头条文章 URL 格式：
        # https://www.toutiao.com/article/1234567890/
        # https://www.toutiao.com/a1234567890/
        patterns = [
            r"/article/(\d+)",
            r"/a(\d+)",
            r"/item/(\d+)",
        ]

        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)

        return None

    def fetch_hot_comments(
        self, news_title: str, max_count: int = 20
    ) -> List[Dict]:
        """
        根据新闻标题获取热门评论

        Args:
            news_title: 新闻标题
            max_count: 最大评论数量

        Returns:
            评论列表
        """
        # 简化标题，提取关键词
        keywords = self._extract_keywords(news_title)

        all_comments = []

        for keyword in keywords[:3]:  # 最多搜索 3 个关键词
            search_results = self.search_news(keyword, max_count=3)

            for result in search_results:
                comments = self.fetch_comments(result["url"], max_count)

                for comment in comments:
                    if comment not in all_comments:
                        all_comments.append(comment)

                if len(all_comments) >= max_count:
                    break

            if all_comments:
                break

        # 按点赞数排序
        all_comments.sort(key=lambda x: x.get("likes", 0), reverse=True)

        return all_comments[:max_count]

    def _extract_keywords(self, title: str) -> List[str]:
        """从标题中提取关键词"""
        # 简单实现：按标点符号分割
        keywords = []

        # 去除常见后缀
        title = re.sub(r"[,.:;,!?，。：；！？]+.*", "", title)

        # 分割
        parts = re.split(r"[\s|]+", title)
        keywords = [p for p in parts if len(p) > 1]

        # 如果标题本身就是关键词
        if len(title) > 5:
            keywords.insert(0, title)

        return keywords[:5]


# 备选方案：网易新闻评论（如果今日头条不可用）
class NetEaseScraper:
    """网易新闻评论爬虫（备选方案）"""

    def __init__(self, timeout: int = 10):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(HEADERS)

    def fetch_comments(self, url: str, max_count: int = 20) -> List[Dict]:
        """获取网易新闻评论"""
        comments = []

        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            response.encoding = "utf-8"

            soup = BeautifulSoup(response.text, "lxml")

            # 网易新闻评论区域
            comment_divs = soup.find_all(
                "div", class_=re.compile(r"comment|tie", re.I)
            )

            for div in comment_divs:
                content = div.get_text(strip=True)
                if content and len(content) > 5:
                    comments.append(
                        {
                            "content": content,
                            "user": "",
                            "likes": 0,
                        }
                    )

                    if len(comments) >= max_count:
                        break

        except Exception as e:
            print(f"获取网易评论失败：{e}")

        return comments


# 测试函数
def test_scraper():
    """测试爬虫功能"""
    scraper = ToutiaoScraper()

    print("测试：搜索新闻")
    results = scraper.search_news("人工智能", max_count=3)
    print(f"搜索到 {len(results)} 条结果")

    for result in results:
        print(f"  - {result['title'][:50]}...")

    return results


if __name__ == "__main__":
    test_scraper()
