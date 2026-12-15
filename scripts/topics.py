"""Shared editorial categories for collection, the homepage, and archived editions."""
import re

AI_TECH = "AI 与科技"
CLIMATE = "气候与环境"
TOPICS = (("world", "国际动态"), ("economy", "全球经济"), ("ai-tech", AI_TECH), ("climate", CLIMATE))
CATEGORIES = tuple(topic for _, topic in TOPICS)

AI = re.compile(r"(?<![A-Za-z0-9])AI(?![A-Za-z0-9])|人工智[能慧]|大模型|生成式|生成型|OpenAI|ChatGPT|Claude|Gemini|DeepSeek|深度伪造|深度偽造|智能体|智慧體", re.I)
ENVIRONMENT = re.compile("气候|氣候|气温|氣溫|降雨|暴雨|洪[水灾災]|干旱|乾旱|台风|颱風|太阳能|太陽能|污染|海洋|碳排|减排|減排|生态|生態|温室气体|溫室氣體|可再生能源|野火|山火|暖化|新能源")
TECH = re.compile("科技|芯片|晶片|半导体|半導體|英伟达|輝達|太空|卫星|衛星|机器人|機器人|量子|软件|軟體|互联网|網路安全|数据中心|資料中心|开源|開源|晶圓|晶圆")
ECONOMY = re.compile("经济|經濟|关税|關稅|贸易|貿易|出口|进口|進口|油价|油價|通胀|通脹|利率|央行|金融|汇率|匯率|债务|債務|供应链|供應鏈")


def classify_topic(title, default):
    if AI.search(title):
        return AI_TECH
    if ENVIRONMENT.search(title):
        return CLIMATE
    if TECH.search(title):
        return AI_TECH
    if default != AI_TECH and ECONOMY.search(title):
        return "全球经济"
    return default


def category_for_display(item):
    """Map the previous combined desk at read time, without rewriting old editions."""
    category = item.get("category")
    return classify_topic(item.get("title", ""), AI_TECH) if category == "气候与科技" else category
