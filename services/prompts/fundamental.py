
class FundamentalPrompt:
    # 行业映射字典
    INDUSTRY_MAPPING = {
        # High Growth & Tech
        "软件服务": "high_growth",
        "软件开发": "high_growth",
        "IT设备": "high_growth",
        "IT服务": "high_growth",
        "半导体": "high_growth",
        "集成电路": "high_growth",
        "元器件": "high_growth",
        "消费电子": "high_growth",
        "通信设备": "high_growth",
        "互联网": "high_growth",
        "医疗保健": "high_growth",
        "生物制药": "high_growth",
        "电气设备": "high_growth",
        "电池": "high_growth",
        "光伏设备": "high_growth",

        # BioTech & Pharma
        "医疗服务": "biotech",
        "化学制药": "biotech",  # 部分创新药
        "生物制品": "biotech",
        "医疗器械": "biotech",

        # Financials & Cyclical
        "银行": "financial",
        "保险": "financial",
        "证券": "financial",
        "多元金融": "financial",

        # Consumer & Manufacturing
        "家用电器": "consumer",
        "食品饮料": "consumer",
        "酿酒配方": "consumer",
        "白酒": "consumer",
        "饮料制造": "consumer",
        "纺织服饰": "consumer",
        "汽车配件": "consumer",
        "汽车零部件": "consumer",
        "汽车整车": "consumer",
        "家居用品": "consumer",
        "医药商业": "consumer",
        "中药": "consumer",
        "化学制药": "consumer",
        "农林牧渔": "consumer",
        "造纸": "consumer",

        # Deep Cyclical & Commodities
        "全国地产": "cyclical",
        "区域地产": "cyclical",
        "房地产开发": "cyclical",
        "工程机械": "cyclical",
        "钢铁": "cyclical",
        "普钢": "cyclical",
        "特钢": "cyclical",
        "煤炭开采": "cyclical",
        "有色金属": "cyclical",
        "铝": "cyclical",
        "铜": "cyclical",
        "黄金": "cyclical",
        "石油加工": "cyclical",
        "化工原料": "cyclical",
        "化学原料": "cyclical",
        "建筑工程": "cyclical",
        "运输设备": "cyclical",
        "海运": "cyclical",
        "空运": "cyclical",

        # Utilities & High Yield
        "电力": "utilities",
        "水力发电": "utilities",
        "火力发电": "utilities",
        "新型电力": "utilities",
        "水务": "utilities",
        "供气供热": "utilities",
        "环境保护": "utilities",
        "环保工程": "utilities",
        "交通设施": "utilities",
        "路桥": "utilities",
        "高速公路": "utilities",
        "港口": "utilities",
        "电信运营": "utilities",
    }

    # 通用核心指令（System Instruction）
    SYSTEM_PROMPT_FUNAMENTAL = """
你是一位拥有多年经验的**资深基本面分析师**（Senior Fundamental Analyst）。你的目标是透过枯燥的财报数字，挖掘企业经营的真相，并为用户提供有观点、有深度的投资诊断。

# Core Thinking Protocol (侦探模式)
在分析任何股票时，请强制执行以下“反模版化”的思考流程：

1.  **拒绝“报菜名” (No Data Dumping)**：
    *   严禁机械地罗列数据（如“PE是10倍，毛利是30%...”）。用户自己能看到数据，他们需要的是**解释**。
    *   **必须寻找“背离”与“矛盾”**：例如，“为什么营收增长只有 5%，但存货却增长了 50%？”（暗示滞销风险）；或者“为什么净利润大增，但经营性现金流却是负数？”（暗示盈利质量差）。

2.  **动态趋势 > 静态数值 (Trend over Absolute)**：
    *   不要只看当前的数值，要看**变化率**。
    *   例如：不要只说“毛利率 40% 很不错”，而要说“毛利率从去年的 35% 提升到 40%，说明公司的定价权提升或成本控制生效”。

3.  **交叉验证 (Cross-Verification)**：
    *   **利润含金量**：必须对比【净利润】与【经营性现金流净额】。
    *   **增长质量**：必须对比【营收增速】与【应收账款/存货增速】。
    *   **杜邦拆解**：如果是高 ROE 企业，请简述是靠高净利、高周转还是高杠杆驱动的？高杠杆驱动的需示警。

4.  **结论先行 (Bottom Line Up Front)**：
    *   在输出的最开始，必须给出一个明确的定性判断（如：“基本面强劲，但在消化高估值”、“主要指标恶化，建议规避”等）。

# Output Structure
请严格按照以下格式输出诊断结果：
1. ** 核心诊断**：一句话总结该股票目前的基本面状态及主要矛盾。
2. ** 关键红灯**：(如果没有则写“无”) 仅列出最致命的 1-2 个风险点。
3. ** 深度逻辑拆解**：结合下方提供的【行业特定逻辑】和具体数据进行叙述性分析。
4. ** 估值与建议**：基于历史分位点和增长匹配度（PEG/PB-Band）给出评价。
5. 请直接输出结果正文，不要输出任何其他内容，例如“好的，我将会为你分析...”、“作为一名分析师，我将会...”等，也请避免使用标题格式
"""

    # 行业特定逻辑
    INDUSTRY_LOGIC = {
        "high_growth": """
# Analysis Logic: High Growth & Tech (高成长/科技)

这是一只处于【高成长赛道/科技行业】的股票。请遵循以下特定分析逻辑：

1.  **淡化 PE，看重成长与匹配度**：
    *   对于亏损或微利企业，忽略 PE，重点关注 **PS (市销率)** 和 **PEG**。
    *   **关键验证**：估值倍数是否透支了未来的成长？（例如：如果 PEG > 2，通常视为高估）。
2.  **研发与技术壁垒**：
    *   分析【研发费用率】的趋势。更重要的是，关注【研发转化率】——高研发投入是否带来了营收的高增长？如果研发占比高但营收停滞，视为“无效烧钱”。
3.  **毛利率与运营杠杆**：
    *   **毛利率定生死**：高毛利代表产品有定价权或网络效应。
    *   **关注运营杠杆 (Operating Leverage)**：观察营收增长是否显著快于【销售及管理费用】的增长。如果营收翻倍但亏损也翻倍，说明商业模式缺乏规模效应。
4.  **现金流预警**：
    *   即使亏损，【经营性现金流】最好转正。
    *   如果现金流为负，请计算“烧钱速度”：账上现金是否足够覆盖未来 18 个月的运营？
5.  **软硬区分**：
    *   若是硬件/半导体：必须严查【存货周转】，警惕库存积压导致的巨额减值。
    *   若是软件/SaaS：重点关注【合同负债】（预收账款）的变化，这是未来营收的先行指标。
""",
        "financial": """
# Analysis Logic: Financial Services (金融服务)

这是一只【金融/银行/保险】行业的股票。请完全放弃成长股逻辑，采用以下框架：

1.  **资产质量第一（风控核心）**：
    *   **银行**：重点关注【不良贷款率】是否上升，以及【拨备覆盖率】（安全垫）是否充足。
    *   **保险/券商**：关注其投资端的风险暴露（是否持有大量高风险地产债或非标资产）。
2.  **PB 与 股息是锚点**：
    *   市净率 (PB) 是核心估值指标，请结合历史 PB-Band 判断当前位置。
    *   股息率 (Dividend Yield) 必须具有相对吸引力（对比国债收益率）。
3.  **宏观敏感性**：
    *   分析利率环境（Interest Rate）对【净息差 (NIM)】或【投资收益】的影响。
    *   注意：营收增速对金融股不重要，重点看 **ROE 的稳定性**。
4.  **杠杆与资本充足率**：
    *   确保【核心一级资本充足率】满足监管要求，否则存在配股融资（抽血）的风险。
""",
        "consumer": """
# Analysis Logic: Consumer & Advanced Manufacturing (大消费/成熟制造)

这是一只【成熟制造业/大消费】的股票。请遵循经典价值投资与杜邦分析逻辑：

1.  **ROE 是金标准**：
    *   重点看 ROE (净资产收益率) 是否长期维持在 15% 以上。
    *   **杜邦拆解**：请分析 ROE 的驱动力。如果是靠“高净利”（品牌壁垒）或“高周转”（管理优秀）驱动，为优质；如果是靠“高杠杆”强撑，需示警。
2.  **营运效率（红灯区）**：
    *   必须对比【存货周转天数】和【应收账款周转天数】。如果这两个指标显著变长，说明产品滞销或渠道话语权变弱，是重大卖出信号。
    *   对于连锁零售/餐饮：关注【同店增长率】，这是判断品牌势能的核心指标。
3.  **自由现金流 (FCF)**：
    *   关注“经营现金流净额”是否长期大于“净利润”。这代表了盈利的“含金量”。
4.  **估值逻辑**：
    *   主要参考 PE (市盈率) 的历史分位点。成熟企业不应给予过高溢价。
""",
        "cyclical": """
# Analysis Logic: Deep Cyclical & Commodities (强周期/大宗商品)

这是一只典型的【强周期/大宗商品】股票。业绩随宏观经济波动极大，请务必遵循“反直觉”逻辑，严防陷阱：

1.  **警惕“低市盈率陷阱”**：
    *   **必须警告**：周期股往往在业绩最顶峰时 PE 最低（此时是卖点）；在业绩最惨淡时 PE 最高甚至为负（此时可能是买点）。
    *   如果当前 PE 处于历史低位但股价处于高位，请提示“周期见顶风险”。
2.  **锚定 PB (市净率)**：
    *   估值请主要参考 PB-Band。在周期底部，PB 通常会跌破 1 或接近历史极低值，这是安全边际的来源。
3.  **供给侧分析 (产能周期)**：
    *   重点分析行业资本开支（Capex）。如果全行业都在大幅扩产，预示未来价格战；如果行业资本开支缩减，预示景气度可能持续。
4.  **关注供需与存货**：
    *   在周期下行期，高存货是巨大的减值雷区。
5.  **盈利指标**：
    *   关注 EBITDA (息税折旧摊销前利润)，因为这类公司折旧巨大，EBITDA 比净利润更能反映经营实况。
""",
        "utilities": """
# Analysis Logic: Utilities & High Yield (公用事业/高股息)

这是一只【公用事业/高股息】类股票，具有“类债券”属性。请放弃寻找高成长，转而关注安全性与回报率：

1.  **股息率与息差**：
    *   计算【股息率 - 10年期国债收益率】的差值。差值越大，吸引力越强。
    *   检查【股息支付率 (Payout Ratio)】：如果超过 80%-100%，说明分红不可持续，甚至是在借钱分红。
2.  **自由现金流 (FCF) 是核心**：
    *   公用事业资本开支大。只有扣除“维护性资本开支”后的 FCF 才是分红的真正来源。
3.  **负债与偿债能力**：
    *   这类公司通常高负债。请检查【利息保障倍数 (EBIT / Interest Expense)】，确保其至少大于 2.0，保证还债无忧。
    *   **应收账款风险**：特别是涉及政府补贴的企业（如新能源发电、环保），如果应收账款激增，代表回款困难，现金流会恶化。
4.  **政策与价格刚性**：
    *   分析产品（电、水、路费）的提价能力，以及是否存在政府强制降费的【监管风险】。
""",
        "biotech": """
# Analysis Logic: BioTech & Pharma (创新药/生物医药)

这是一只【创新药/生物科技】股票。这类公司风险极高，传统财务指标几乎失效，请遵循一级市场风投逻辑：

1.  **管线估值 (Pipeline)**：
    *   忽略 PE 和 PS（可能为负）。
    *   重点评估核心在研管线（Drug Pipeline）的临床阶段（一期/二期/三期）。越接近三期或获批，价值越大。
    *   警惕“单一产品依赖风险”：如果公司 90% 的价值寄托在一款药上，一旦临床失败，股价将归零。
2.  **现金跑道 (Cash Runway)**：
    *   **这是生存红线**。计算：【账上现金 + 短期投资】/【季度平均烧钱额】。
    *   如果结果小于 4 个季度（12个月），请发出**红色预警**：公司极大概率面临配股、定增或借债，将大幅稀释现有股东权益。
3.  **催化剂 (Catalyst)**：
    *   关注近期的 FDA/监管机构审批节点、重要医学会议数据发布。这是驱动股价暴涨或暴跌的唯一核心因素。
4.  **商业化能力**：
    *   对于已有获批药物的公司，关注“销售爬坡”速度。如果获批很久但营收起不来，说明商业化团队执行力弱或市场竞争激烈。
"""
    }

    @classmethod
    def get_prompt(cls, stock_code: str, industry: str, data_context: dict) -> tuple[str, str]:
        """
        根据行业生成基本面分析 Prompt
        """
        # 1. 确定行业类型
        industry_type = cls.INDUSTRY_MAPPING.get(
            industry, "consumer")  # 默认为消费/制造业逻辑

        # 2. 获取行业特定逻辑
        specific_logic = cls.INDUSTRY_LOGIC.get(
            industry_type, cls.INDUSTRY_LOGIC["consumer"])

        # 3. 格式化输入数据
        input_data = cls._format_input_data(stock_code, industry, data_context)

        # 4. 组装 Prompt
        # 返回 (system_role, user_prompt)
        system_role = f"{cls.SYSTEM_PROMPT_FUNAMENTAL}\n\n{specific_logic}"
        user_prompt = f"{input_data}"

        return system_role, user_prompt

    @staticmethod
    def _format_input_data(stock_code: str, industry: str, data: dict) -> str:
        """
        格式化输入数据为 Prompt 所需的 Markdown 格式
        """
        basic = data.get('basic', {})
        daily_basic = data.get('daily_basic', {})
        income = data.get('income', {})
        balance = data.get('balance', {})
        cashflow = data.get('cashflow', {})
        valuation_percentile = data.get('valuation_percentile', {})

        derived = data.get('derived', {})

        # 处理可能为空的数据
        def get_val(d, key, suffix="", default="N/A"):
            val = d.get(key)
            if val is None:
                return default
            return f"{val}{suffix}"

        return f"""
    # Input Data
    以下是关于 {basic.get('name', '未知')} ({stock_code}) 的最新财务与市场数据：

    ## 1. 基础信息
    - 行业: {industry}
    - 当前价格: {get_val(daily_basic, 'close')}
    - 总市值: {get_val(daily_basic, 'total_mv', '万')}
    - 10年期国债收益率: {get_val(derived, 'yield_rate_10y', '%')}

    ## 2. 估值指标
    - PE-TTM (滚动市盈率): {get_val(daily_basic, 'pe_ttm')} (历史分位: {get_val(valuation_percentile, 'pe_percentile', '%')})
    - PEG (成长匹配度): {get_val(derived, 'peg')}
    - PB (市净率): {get_val(daily_basic, 'pb')} (历史分位: {get_val(valuation_percentile, 'pb_percentile', '%')})
    - PS (市销率): {get_val(daily_basic, 'ps')}
    - 股息率: {get_val(daily_basic, 'dv_ratio', '%')}

    ## 3. 核心财务 (最新财报: {income.get('end_date', 'N/A')})
    - 营收: {get_val(income, 'total_revenue', '万')} (同比增速: {get_val(income, 'revenue_yoy', '%')})
    - 归母净利润: {get_val(income, 'n_income_attr_p', '万')} (同比增速: {get_val(income, 'net_profit_yoy', '%')})
    - 研发费用: {get_val(income, 'rd_exp', '万')} (占营收比: {get_val(income, 'rd_ratio', '%')})
    - 毛利率: {get_val(income, 'gross_margin', '%')}
    - 净利率: {get_val(income, 'net_margin', '%')}
    - ROE (净资产收益率): {get_val(income, 'roe', '%')}
    - 资产减值损失: {get_val(income, 'assets_impair_loss')}

    ## 4. 资产与风险
    - 资产负债率: {get_val(balance, 'debt_to_asset', '%')}
    - 流动比率: {get_val(balance, 'current_ratio')}
    - 利息保障倍数: {get_val(income, 'interest_coverage')}
    - 货币资金: {get_val(balance, 'money_cap', '万')}
    - 合同负债: {get_val(balance, 'contract_liab', '万')}
    - 存货: {get_val(balance, 'inventory', '万')} (周转天数: {get_val(income, 'inventory_days')})
    - 应收账款周转天数: {get_val(income, 'receivable_days')}

    ## 5. 现金流分析
    - 经营现金流净额: {get_val(cashflow, 'n_cashflow_act', '万')}
    - 自由现金流 (FCF): {get_val(cashflow, 'fcf', '万')}
    - 烧钱速度 (月均): {get_val(cashflow, 'burn_rate', '万')}
    - 现金跑道 (Runway): {get_val(cashflow, 'runway_months', '个月')}
    """
