"""
文本清洗和筛选模块
"""
import re
from typing import List, Dict
from datetime import datetime


class TextCleaner:
    """文本清洗器"""

    @staticmethod
    def clean_html(text: str) -> str:
        """去除 HTML 标签"""
        # 去除 HTML 标签
        clean = re.sub(r"<[^>]+>", "", text)
        # 去除多余空白
        clean = re.sub(r"\s+", " ", clean)
        return clean.strip()

    @staticmethod
    def clean_article(text: str) -> str:
        """
        清洗文章正文

        去除：
        - 广告内容
        - 无关推荐
        - 特殊字符
        """
        # 去除常见广告词
        ad_patterns = [
            r"广告.*",
            r"推荐.*",
            r"猜你喜欢.*",
            r"相关阅读.*",
            r"展开全文.*",
            r"收起全文.*",
            r"点击查看.*",
            r"点击下载.*",
        ]

        for pattern in ad_patterns:
            text = re.sub(pattern, "", text, flags=re.IGNORECASE)

        # 去除特殊字符
        text = re.sub(r"[^\w\s\u4e00-\u9fff,.!?，。！？：；""''()（）]", "", text)

        # 去除多余空白行
        lines = text.split("\n")
        clean_lines = [line.strip() for line in lines if line.strip()]

        return "\n\n".join(clean_lines)

    @staticmethod
    def clean_comment(text: str, max_length: int = 200) -> str:
        """
        清洗评论

        Args:
            text: 原始评论
            max_length: 最大长度

        Returns:
            清洗后的评论
        """
        # 去除 HTML
        text = TextCleaner.clean_html(text)

        # 截断过长评论
        if len(text) > max_length:
            text = text[:max_length] + "..."

        # 去除无意义评论
        meaningless = [
            "顶",
            "踩",
            "好",
            "不错",
            "看看",
            "知道了",
            "...",
            "。",
            "，",
        ]

        if text in meaningless or len(text.strip()) < 2:
            return ""

        return text.strip()

    @staticmethod
    def truncate_text(text: str, max_length: int = 800) -> str:
        """
        截断文本到指定长度

        Args:
            text: 原始文本
            max_length: 最大长度

        Returns:
            截断后的文本
        """
        if len(text) <= max_length:
            return text

        # 找到最后一个句子结束位置
        cut_text = text[:max_length]
        last_period = max(
            cut_text.rfind("。"),
            cut_text.rfind("！"),
            cut_text.rfind("？"),
            cut_text.rfind("."),
        )

        if last_period > max_length * 0.7:  # 如果在后 30% 内有句号
            return cut_text[: last_period + 1]

        return cut_text + "..."


class NewsFilter:
    """新闻筛选器"""

    def __init__(
        self,
        allowed_categories: List[str] = None,
        max_per_category: int = 15,
        max_total: int = 50,
        min_content_length: int = 50,
        max_content_length: int = 800,
    ):
        """
        初始化筛选器

        Args:
            allowed_categories: 允许的类别列表
            max_per_category: 每类别最大数量
            max_total: 总新闻数上限
            min_content_length: 最小内容长度
            max_content_length: 最大内容长度
        """
        self.allowed_categories = allowed_categories or [
            "时政",
            "国际",
            "社会",
            "财经",
            "科技",
        ]
        self.max_per_category = max_per_category
        self.max_total = max_total
        self.min_content_length = min_content_length
        self.max_content_length = max_content_length

    def filter_news(self, news_list: List[Dict]) -> List[Dict]:
        """
        筛选新闻

        Args:
            news_list: 原始新闻列表

        Returns:
            筛选后的新闻列表
        """
        filtered = []
        category_count = {}

        for news in news_list:
            category = news.get("category", "")

            # 1. 类别过滤
            if category not in self.allowed_categories:
                continue

            # 2. 每类别数量限制
            if category_count.get(category, 0) >= self.max_per_category:
                continue

            # 3. 总数限制
            if len(filtered) >= self.max_total:
                break

            # 4. 内容长度过滤
            content = news.get("content", "")
            if len(content) < self.min_content_length:
                continue

            # 5. 截断过长内容
            if len(content) > self.max_content_length:
                news["content"] = TextCleaner.truncate_text(
                    content, self.max_content_length
                )

            filtered.append(news)
            category_count[category] = category_count.get(category, 0) + 1

        return filtered

    def deduplicate_news(
        self, news_list: List[Dict], threshold: float = 0.7
    ) -> List[Dict]:
        """
        去重新闻（相似标题合并）

        Args:
            news_list: 新闻列表
            threshold: 相似度阈值

        Returns:
            去重后的新闻列表
        """
        deduplicated = []
        seen_titles = []

        for news in news_list:
            title = news.get("title", "")
            if not title:
                continue

            # 检查是否与已有标题相似
            is_duplicate = False
            for seen_title in seen_titles:
                similarity = self._calculate_similarity(title, seen_title)
                if similarity > threshold:
                    is_duplicate = True
                    break

            if not is_duplicate:
                deduplicated.append(news)
                seen_titles.append(title)

        return deduplicated

    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """
        计算两个文本的相似度（简单 Jaccard 相似度）

        Args:
            text1: 文本 1
            text2: 文本 2

        Returns:
            相似度 (0-1)
        """
        # 分词（简单按字符）
        set1 = set(text1)
        set2 = set(text2)

        if not set1 or not set2:
            return 0.0

        intersection = len(set1 & set2)
        union = len(set1 | set2)

        return intersection / union if union > 0 else 0.0

    def sort_by_time(
        self, news_list: List[Dict], reverse: bool = True
    ) -> List[Dict]:
        """
        按发布时间排序

        Args:
            news_list: 新闻列表
            reverse: True=降序（最新在前）

        Returns:
            排序后的新闻列表
        """
        return sorted(
            news_list,
            key=lambda x: x.get("publish_time") or datetime.min,
            reverse=reverse,
        )

    def sort_by_priority(
        self, news_list: List[Dict], priority_order: List[str] = None
    ) -> List[Dict]:
        """
        按优先级排序

        Args:
            news_list: 新闻列表
            priority_order: 类别优先级列表

        Returns:
            排序后的新闻列表
        """
        priority_order = priority_order or ["时政", "国际", "社会", "财经", "科技"]

        def get_priority(news):
            category = news.get("category", "")
            try:
                return priority_order.index(category)
            except ValueError:
                return len(priority_order)

        return sorted(news_list, key=get_priority)


# 测试函数
def test_filter():
    """测试筛选功能"""
    cleaner = TextCleaner()
    filter = NewsFilter()

    # 测试清洗
    test_text = "<p>这是一段测试文本。</p><p>包含 HTML 标签。</p>"
    print(f"清洗前：{test_text}")
    print(f"清洗后：{cleaner.clean_html(test_text)}")

    # 测试去重
    test_news = [
        {"title": "人工智能取得新突破", "category": "科技", "content": "内容 1"},
        {"title": "人工智能技术取得突破", "category": "科技", "content": "内容 2"},
        {"title": "国际油价上涨", "category": "财经", "content": "内容 3"},
    ]

    deduped = filter.deduplicate_news(test_news)
    print(f"\n去重前：{len(test_news)} 条")
    print(f"去重后：{len(deduped)} 条")

    return deduped


if __name__ == "__main__":
    test_filter()
