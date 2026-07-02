"""词频统计：jieba 分词 + 停用词过滤 + Counter。

用于弹幕和评论的词云展示。
"""
from __future__ import annotations

import logging
import re
from collections import Counter
from typing import List

import jieba


log = logging.getLogger(__name__)


# 内置停用词（中英常见）
STOPWORDS = {
    " ", "的", "了", "是", "在", "和", "就", "都", "而", "及", "与",
    "或", "一个", "没有", "我们", "你们", "他们", "它们", "这个", "那个",
    "这", "那", "我", "你", "他", "她", "它", "啊", "哦", "呢", "吧", "嗯",
    "嘛", "哈", "哈哈", "哈哈哈", "呵呵", "嘿嘿", "唉", "哎", "喂", "呀",
    "啦", "咯", "噢", "哟", "呜", "嘻", "嘿", "哟", "嗬", "呵",
    "一", "二", "三", "四", "五", "六", "七", "八", "九", "十",
    "百", "千", "万", "亿",
    "上", "下", "左", "右", "前", "后", "里", "外", "中", "内",
    "今天", "明天", "昨天", "现在", "刚才", "以前", "以后", "然后",
    "可以", "可能", "应该", "觉得", "感觉", "知道", "看到", "听到",
    "但是", "不过", "只是", "因为", "所以", "如果", "虽然", "即使",
    "这样", "那样", "怎么", "什么", "为什么", "怎么", "怎样",
    "真的", "确实", "非常", "比较", "特别", "太", "很", "挺", "蛮",
    "把", "被", "让", "给", "向", "从", "到", "为", "为了",
    "吗", "嘛", "呢", "啊", "吧", "呀", "哇", "哦", "嗯",
    "http", "https", "www", "com", "cn", "net",
    "回复", "@", "【", "】", "(", ")", "（", "）",
    "❶", "❷", "❸", "❹", "❺", "❻", "❼", "❽", "❾", "❿",
}

# 字符白名单：中文 + 英文字母 + 数字
_VALID_CHAR = re.compile(r"^[一-鿿A-Za-z0-9]+$")


def extract_words(texts: List[str], top: int = 200) -> List[dict]:
    """jieba 分词 + 停用词过滤，返回 [{word, weight}] 降序。"""
    counter: Counter = Counter()
    for text in texts:
        if not text:
            continue
        # 先粗清洗
        cleaned = re.sub(r"http\S+", "", text)
        cleaned = re.sub(r"[^一-鿿A-Za-z0-9\s]", " ", cleaned)
        for w in jieba.cut(cleaned):
            w = w.strip()
            if len(w) < 2 or len(w) > 12:
                continue
            if not _VALID_CHAR.match(w):
                continue
            if w in STOPWORDS:
                continue
            counter[w] += 1

    return [{"word": w, "weight": c} for w, c in counter.most_common(top)]