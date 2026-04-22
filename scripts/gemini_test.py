import sys
import os
from google import genai
from google.genai import types

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import settings

# with open("logs/llm_debug/000901.SZ_20251209_112229_fundamental_input.txt", "r") as f:
#     contents = f.read()

stock_name = "航天科技"
stock_code = "000901.SZ"

contents = f"""
    请利用 Google 搜索，查找关于中国股票“{stock_name}”（代码：{stock_code}）在过去 30 天内的最新重要新闻、公告和行业动态。
    
    请扮演一位【舆情风控专家】，忽略每日股价波动的无意义新闻（如“今日主力流出多少”），重点挖掘以下实质性内容：
    1. **突发利空/利好**：立案调查、高管变动、重组并购、业绩预告（超预期或暴雷）。
    2. **行业政策**：是否有国家发布的针对该行业的最新政策？
    3. **市场情绪**：主流媒体和股民论坛（如东方财富吧、雪球）的主要观点是看多还是看空？
    
    搜集信息后，请严格按照以下格式输出消息面诊断报告：
    
    # 消息面诊断：{stock_name} ({stock_code})
    
    ## 1. 舆情定性
    * **情绪评分**：(0-100分，0为极度恐慌，50中性，100极度狂热)
    * **核心关键词**：(用3个词概括，如：业绩大增、监管处罚、无人问津)
    
    ## 2. 关键事件追踪
    * [日期] **事件标题**：简要描述事件内容及其对股价的潜在影响。(请附上来源)
    * ...
    
    ## 3. 潜伏风险/机会提示
    * (基于搜索结果的逻辑推演，例如：虽然业绩好，但行业集采降价预期强烈...)
    """

grounding_tool = types.Tool(
    google_search=types.GoogleSearch()
)

config = types.GenerateContentConfig(
    tools=[grounding_tool]
)

client = genai.Client(api_key=settings.GEMINI_API_KEY)
response = client.models.generate_content_stream(
                    model=settings.GEMINI_MODEL, 
                    contents=contents,
                    config=config)
for chunk in response:
    print(chunk.text)