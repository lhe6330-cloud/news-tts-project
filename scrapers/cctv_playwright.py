"""
央视新闻爬虫模块（基于 Playwright）
支持动态页面爬取，绕过 JavaScript 渲染和反爬措施
"""
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import asyncio
import re

# 央视新闻栏目 URL 配置
CCTV_CATEGORIES = {
    "时政": "https://news.cctv.com/politics/",
    "国际": "https://news.cctv.com/world/",
    "社会": "https://news.cctv.com/society/",
    "财经": "https://finance.cctv.com/",
    "科技": "https://news.cctv.com/tech/",
}

# 请求延迟（避免反爬）
REQUEST_DELAY = 2  # 秒


class CCTVScraper:
    """央视新闻爬虫（Playwright 版）"""

    def __init__(self, headless: bool = True):
        """
        初始化爬虫

        Args:
            headless: 是否无头模式（True=后台运行，False=显示浏览器）
        """
        self.headless = headless
        self.browser = None
        self.context = None
        self.page = None

    async def start(self):
        """启动浏览器"""
        playwright = await async_playwright().start()
        self.browser = await playwright.chromium.launch(
            headless=self.headless,
            args=[
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-dev-shm-usage",
                "--disable-accelerated-2d-canvas",
                "--disable-gpu",
            ]
        )
        self.context = await self.browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1920, "height": 1080},
        )
        self.page = await self.context.new_page()

    async def close(self):
        """关闭浏览器"""
        if self.browser:
            await self.browser.close()

    async def fetch_news_list(
        self, category: str, max_count: int = 20
    ) -> List[Dict]:
        """
        获取指定栏目的新闻列表

        Args:
            category: 栏目名称（时政、国际、社会、财经、科技）
            max_count: 最大获取数量

        Returns:
            新闻列表，每项包含：title, url, publish_time, category
        """
        if category not in CCTV_CATEGORIES:
            print(f"未知栏目：{category}")
            return []

        url = CCTV_CATEGORIES[category]
        news_list = []

        try:
            # 确保浏览器已启动
            if not self.page:
                await self.start()

            # 访问页面
            await self.page.goto(url, wait_until="networkidle", timeout=30000)

            # 等待页面加载完成
            await asyncio.sleep(2)

            # 获取页面 HTML
            html = await self.page.content()
            soup = BeautifulSoup(html, "lxml")

            # 查找所有新闻链接
            links = soup.find_all("a", href=re.compile(r"/\d{4}/\d{2}/\d{2}/ARTI"))

            seen_urls = set()

            for link in links:
                href = link.get("href", "")
                title = link.get_text(strip=True)

                # 跳过无效链接
                if not href or not title:
                    continue

                # 跳过已处理的链接
                if href in seen_urls:
                    continue

                seen_urls.add(href)

                # 补齐完整 URL
                if href.startswith("//"):
                    href = "https:" + href
                elif href.startswith("/"):
                    href = "https://news.cctv.com" + href

                # 提取发布时间（从 URL 中）
                publish_time = self._extract_date_from_url(href)

                news_list.append(
                    {
                        "title": title,
                        "url": href,
                        "publish_time": publish_time,
                        "category": category,
                        "content": "",
                    }
                )

                if len(news_list) >= max_count:
                    break

        except PlaywrightTimeout:
            print(f"访问 {category} 栏目超时")
        except Exception as e:
            print(f"爬取 {category} 栏目失败：{e}")

        return news_list

    def _extract_date_from_url(self, url: str) -> Optional[datetime]:
        """从 URL 中提取日期"""
        # URL 格式：https://news.cctv.com/2026/03/29/ARTIxxx.shtml
        match = re.search(r"/(\d{4})/(\d{2})/(\d{2})/", url)
        if match:
            try:
                return datetime(
                    int(match.group(1)),
                    int(match.group(2)),
                    int(match.group(3)),
                )
            except:
                return None
        return None

    async def fetch_news_detail(self, url: str) -> Dict:
        """
        获取新闻详情

        Args:
            url: 新闻 URL

        Returns:
            包含 title, content, publish_time 的字典
        """
        result = {"title": "", "content": "", "publish_time": None, "url": url}

        try:
            # 确保浏览器已启动
            if not self.page:
                await self.start()

            # 访问页面
            await self.page.goto(url, wait_until="networkidle", timeout=30000)

            # 等待内容加载
            await asyncio.sleep(2)

            # 获取页面 HTML
            html = await self.page.content()
            soup = BeautifulSoup(html, "lxml")

            # 提取标题
            title = self._extract_title(soup)
            result["title"] = title

            # 提取正文内容
            content = self._extract_content(soup)
            result["content"] = content

            # 提取发布时间
            publish_time = self._extract_publish_time(soup, url)
            result["publish_time"] = publish_time

        except PlaywrightTimeout:
            print(f"访问新闻详情超时：{url[:50]}")
        except Exception as e:
            print(f"爬取新闻详情失败 {url[:50]}: {e}")

        return result

    def _extract_title(self, soup: BeautifulSoup) -> str:
        """提取新闻标题"""
        # 尝试多种常见的标题选择器
        selectors = [
            "h1",
            "title",
            ".title",
            ".artitle",
            "[class*='title']",
        ]

        for selector in selectors:
            elem = soup.select_one(selector)
            if elem:
                text = elem.get_text(strip=True)
                # 清理标题（去除"央视网"等后缀）
                text = re.sub(r"[_-] 央视网.*", "", text)
                text = re.sub(r"_新闻频道_央视网", "", text)
                if len(text) > 5:
                    return text

        return ""

    def _extract_content(self, soup: BeautifulSoup) -> str:
        """提取新闻正文内容"""
        content_parts = []

        # 尝试常见的内容容器选择器
        selectors = [
            ".content",
            ".main_content",
            ".article-content",
            ".cnt_main",
            "[class*='content']",
            "[class*='article']",
        ]

        for selector in selectors:
            container = soup.select_one(selector)
            if container:
                # 提取段落
                paragraphs = container.find_all("p")
                for p in paragraphs:
                    text = p.get_text(strip=True)
                    # 过滤掉无关内容
                    if text and len(text) > 20:
                        # 去除广告、推荐等
                        if not re.search(
                            r"推荐 | 猜你喜欢 | 相关 | 广告 | 责编 | 关键词", text
                        ):
                            content_parts.append(text)

                if content_parts:
                    break

        # 如果没有找到内容，尝试直接提取所有段落
        if not content_parts:
            for p in soup.find_all("p"):
                text = p.get_text(strip=True)
                if len(text) > 30 and not re.search(
                    r"推荐 | 广告 | 责编 | 关键词 | ICP 备", text
                ):
                    content_parts.append(text)

        return "\n\n".join(content_parts)

    def _extract_publish_time(
        self, soup: BeautifulSoup, url: str
    ) -> Optional[datetime]:
        """提取发布时间"""
        # 首先尝试从 URL 中提取
        date_from_url = self._extract_date_from_url(url)
        if date_from_url:
            return date_from_url

        # 尝试从页面中提取
        patterns = [
            r"(\d{4}) 年 (\d{2}) 月 (\d{2}) 日 (\d{2}):(\d{2})",
            r"(\d{4})-(\d{2})-(\d{2}) (\d{2}):(\d{2})",
            r"(\d{4})/(\d{2})/(\d{2})",
            r"(\d{4}) 年 (\d{2}) 月 (\d{2}) 日",
        ]

        text = soup.get_text()
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    groups = match.groups()
                    if len(groups) >= 3:
                        return datetime(
                            int(groups[0]),
                            int(groups[1]),
                            int(groups[2]),
                        )
                except:
                    continue

        return None

    async def fetch_recent_news(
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

        try:
            await self.start()

            for category in CCTV_CATEGORIES.keys():
                print(f"正在爬取 {category} 栏目...")
                news_list = await self.fetch_news_list(category, max_per_category)

                for news in news_list:
                    # 如果有时问信息，过滤掉太早的新闻
                    if news.get("publish_time"):
                        if news["publish_time"] < cutoff_time:
                            continue

                    # 获取详情
                    if news.get("url"):
                        # 添加延迟，避免反爬
                        await asyncio.sleep(REQUEST_DELAY)
                        detail = await self.fetch_news_detail(news["url"])
                        news["content"] = detail.get("content", "")
                        if detail.get("publish_time"):
                            news["publish_time"] = detail["publish_time"]

                    all_news.append(news)

                # 每爬取一个栏目稍作休息
                await asyncio.sleep(2)

        finally:
            await self.close()

        # 按发布时间排序
        all_news.sort(
            key=lambda x: x.get("publish_time") or datetime.min, reverse=True
        )

        return all_news


# 测试函数
async def test_scraper():
    """测试爬虫功能"""
    scraper = CCTVScraper(headless=True)

    print("测试：获取国际新闻列表")
    news_list = await scraper.fetch_news_list("国际", max_count=5)
    print(f"获取到 {len(news_list)} 条新闻")

    for news in news_list[:3]:
        print(f"  - {news['title'][:50]}...")
        print(f"    URL: {news['url'][:60]}")
        print(f"    时间：{news.get('publish_time')}")
        print()

    # 测试详情页
    if news_list:
        print("测试：获取新闻详情")
        detail = await scraper.fetch_news_detail(news_list[0]["url"])
        print(f"  标题：{detail['title'][:50]}...")
        print(f"  内容长度：{len(detail['content'])} 字符")
        print(f"  内容预览：{detail['content'][:200]}...")

    return news_list


if __name__ == "__main__":
    asyncio.run(test_scraper())
