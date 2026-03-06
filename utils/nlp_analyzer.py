"""
NLP 分析模块：jieba 分词 + 词云生成
"""
import os, io, base64, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

try:
    import jieba
    jieba.setLogLevel(60)  # 静默日志
    JIEBA_OK = True
except ImportError:
    JIEBA_OK = False

try:
    from wordcloud import WordCloud
    WC_OK = True
except ImportError:
    WC_OK = False

STOP_WORDS = {"的","了","和","是","在","与","及","等","有","用","为","对","以","其","也","之","个","一","不","这","那"}

CYBER_COLORS = ["#00e5ff", "#7b2fff", "#ff2d78", "#00ff88", "#ffcc00", "#ff9933"]


def _find_chinese_font():
    candidates = [
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    ]
    for f in candidates:
        if os.path.exists(f):
            return f
    return None


def _cyber_color(*args, **kwargs):
    import random
    return random.choice(CYBER_COLORS)


def _build_freq(df, top_n: int = 60) -> dict:
    freq: dict = {}
    for _, row in df.iterrows():
        name = str(row.get("product_name", ""))
        weight = int(row.get("hot_value", 1))
        if JIEBA_OK:
            words = jieba.lcut(name)
        else:
            # 按字符拆分兜底
            words = [c for c in name if "\u4e00" <= c <= "\u9fff"]
        for w in words:
            w = w.strip()
            if len(w) >= 2 and w not in STOP_WORDS:
                freq[w] = freq.get(w, 0) + weight
    return dict(sorted(freq.items(), key=lambda x: -x[1])[:top_n])


def generate_wordcloud_b64(df) -> str:
    if not WC_OK or df.empty:
        return ""
    freq = _build_freq(df)
    if not freq:
        return ""
    font = _find_chinese_font()
    wc = WordCloud(
        font_path=font,
        width=860,
        height=400,
        background_color=None,
        mode="RGBA",
        color_func=_cyber_color,
        max_words=80,
        prefer_horizontal=0.85,
        min_font_size=14,
        max_font_size=110,
        relative_scaling=0.55,
    )
    wc.generate_from_frequencies(freq)
    buf = io.BytesIO()
    wc.to_image().save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def get_keyword_freq(df, n: int = 20) -> list:
    freq = _build_freq(df, top_n=n)
    return [{"word": k, "count": v} for k, v in freq.items()]


def generate_wordcloud_data(df) -> dict:
    return {
        "image_b64": generate_wordcloud_b64(df),
        "keywords": get_keyword_freq(df, 20),
    }
