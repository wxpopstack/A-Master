import pandas as pd
from ..data_provider import DataProvider
from ..prompts import FundamentalPrompt
from logger_config import get_logger

logger = get_logger(__name__)

class FundamentalAnalyzer:
    def __init__(self, data_provider: DataProvider):
        self.data_provider = data_provider

    async def get_prompt(self, code: str, latest_trade_date: str) -> tuple[str, str]:
        """获取基本面分析的 Prompt"""
        # 1. 获取数据
        stock_basic_df = await self.data_provider.get_stock_basic(code)
        stock_basic = stock_basic_df.iloc[0].to_dict() if not stock_basic_df.empty else {}
        
        daily_basic_df = await self.data_provider.get_daily_basic(code, latest_trade_date)
        daily_basic = daily_basic_df.iloc[0] if not daily_basic_df.empty else pd.Series()
        income_df = await self.data_provider.get_income_sheet(code)
        cashflow_df = await self.data_provider.get_cashflow_sheet(code)
        balance_df = await self.data_provider.get_balance_sheet(code)
        
        # 2. 数据预处理与指标计算
        # 提取最新一期财报数据 (假设已按日期降序排列)
        latest_income = income_df.iloc[0] if not income_df.empty else pd.Series()
        prev_income = income_df.iloc[4] if len(income_df) > 4 else pd.Series() # 同比取第5条 (4个季度前)
        latest_balance = balance_df.iloc[0] if not balance_df.empty else pd.Series()
        latest_cashflow = cashflow_df.iloc[0] if not cashflow_df.empty else pd.Series()

        # 获取财务指标 (fina_indicator)
        fina_indicator_df = await self.data_provider.get_fina_indicator(code)
        latest_fina = fina_indicator_df.iloc[0] if not fina_indicator_df.empty else pd.Series()
        
        # 获取国债收益率
        yield_rate_10y = await self.data_provider.get_yield_curve(latest_trade_date)

        # 计算衍生指标
        def safe_div(a, b):
            try:
                return round(a / b, 4) if b and b != 0 else None
            except Exception as e:
                # logger.error(f"safe_div error, {e}")
                return None
        
        def safe_growth(curr, prev):
            try:
                return round((curr - prev) / abs(prev) * 100, 2) if prev and prev != 0 else None
            except Exception as e:
                # logger.error(f"safe_growth error, {e}")
                return None

        # 营收与利润 (转换为万元)
        revenue = latest_income.get('total_revenue')
        net_income = latest_income.get('n_income_attr_p')
        
        revenue_wan = round(revenue / 10000, 2) if revenue else None
        net_income_wan = round(net_income / 10000, 2) if net_income else None
        
        revenue_yoy = safe_growth(revenue, prev_income.get('total_revenue'))
        net_profit_yoy = safe_growth(net_income, prev_income.get('n_income_attr_p'))
        
        # 研发投入
        rd_exp = latest_income.get('rd_exp')
        rd_exp_wan = round(rd_exp / 10000, 2) if rd_exp else None
        rd_ratio = safe_div(rd_exp, revenue)
        rd_ratio_pct = round(rd_ratio * 100, 2) if rd_ratio is not None else None

        # 盈利能力 (使用 Tushare 指标)
        gross_margin = latest_fina.get('gross_margin')
        net_margin = latest_fina.get('netprofit_margin')
        
        # ROE (使用 Tushare 指标)
        roe = latest_fina.get('roe')
        
        # 偿债能力
        total_assets = latest_balance.get('total_assets')
        total_liab = latest_balance.get('total_liab')
        da_val = safe_div(total_liab, total_assets)
        debt_to_asset = round(da_val * 100, 2) if da_val is not None else None
        
        total_cur_assets = latest_balance.get('total_cur_assets')
        total_cur_liab = latest_balance.get('total_cur_liab')
        current_ratio_val = safe_div(total_cur_assets, total_cur_liab)
        current_ratio = round(current_ratio_val, 2) if current_ratio_val is not None else None
        
        # 利息保障倍数
        # EBIT / Interest ≈ (利润总额 + 利息费用) / 利息费用
        # Tushare income: n_income (净利润), int_exp (利息费用), total_profit (利润总额 - 需确认字段)
        # 简化: (n_income + int_exp) / int_exp
        int_exp = latest_income.get('int_exp')
        ebit = (latest_income.get('n_income') or 0) + (int_exp or 0)
        interest_coverage = safe_div(ebit, int_exp)

        # 营运能力 (直接使用 Tushare 指标)
        inventory_days = latest_fina.get('inv_turn_days')
        receivable_days = latest_fina.get('ar_turn_days')
            
        # 现金流 (转换为万元)
        n_cashflow_act = latest_cashflow.get('n_cashflow_act')
        n_cashflow_act_wan = round(n_cashflow_act / 10000, 2) if n_cashflow_act else None
        
        # 自由现金流 (FCF) ≈ 经营现金流净额 - 购建固定资产支付的现金
        capex = latest_cashflow.get('c_pay_acq_const_fiolta')
        fcf = (n_cashflow_act or 0) - (capex or 0)
        fcf_wan = round(fcf / 10000, 2)
        
        # 烧钱速度 (Burn Rate) & 现金跑道 (Runway)
        # Burn Rate = abs(n_cashflow_act) / 4 (季度平均)
        # Runway = money_cap / (Burn Rate / 3) (月)
        money_cap = latest_balance.get('money_cap')
        burn_rate = None
        runway_months = None
        if n_cashflow_act and n_cashflow_act < 0:
            burn_rate = abs(n_cashflow_act) / 3 # 假设是单季度数据，除以3得到月均烧钱
            # 如果是累积数据需要判断报告期，这里简化假设是单季或调整
            # Tushare 季报通常是累积值 (3, 6, 9, 12月)
            # 这里为了简化，假设 n_cashflow_act 是本期值（需注意 Tushare 返回的是累计值，需要差分，这里暂忽略复杂性，直接用）
            if money_cap and burn_rate > 0:
                runway_months = round(money_cap / burn_rate, 1)

        # PEG
        pe_ttm = daily_basic.get('pe_ttm')
        peg = None
        if pe_ttm and net_profit_yoy and net_profit_yoy > 0:
            peg = safe_div(pe_ttm, net_profit_yoy)

        # 3. 获取历史估值数据并计算分位
        history_df = await self.data_provider.get_daily_basic_history(code)
        
        pe_percentile = None
        pb_percentile = None
        
        current_pb = daily_basic.get('pb')
        
        if not history_df.empty and len(history_df) > 0:
            # 计算 PE 分位
            if pe_ttm is not None:
                valid_pe = history_df['pe_ttm'].dropna()
                if not valid_pe.empty:
                    pe_percentile = round((valid_pe < pe_ttm).mean() * 100, 2)
            
            # 计算 PB 分位
            if current_pb is not None:
                valid_pb = history_df['pb'].dropna()
                if not valid_pb.empty:
                    pb_percentile = round((valid_pb < current_pb).mean() * 100, 2)

        # 组装数据上下文
        data_context = {
            "basic": stock_basic if stock_basic else {},
            "daily_basic": daily_basic.to_dict() if not daily_basic.empty else {},
            "valuation_percentile": {
                "pe_percentile": pe_percentile,
                "pb_percentile": pb_percentile
            },
            "income": {
                "end_date": latest_income.get('end_date'),
                "total_revenue": revenue_wan,
                "revenue_yoy": revenue_yoy,
                "n_income_attr_p": net_income_wan,
                "net_profit_yoy": net_profit_yoy,
                "gross_margin": gross_margin,
                "net_margin": net_margin,
                "roe": roe,
                "inventory_days": inventory_days,
                "receivable_days": receivable_days,
                "rd_exp": rd_exp_wan,
                "rd_ratio": rd_ratio_pct,
                "int_exp": int_exp,
                "interest_coverage": interest_coverage,
                "assets_impair_loss": latest_income.get('assets_impair_loss') or 0
            },
            "balance": {
                "debt_to_asset": debt_to_asset,
                "current_ratio": current_ratio,
                "money_cap": round(money_cap / 10000, 2) if money_cap else None,
                "contract_liab": round(latest_balance.get('contract_liab') / 10000, 2) if latest_balance.get('contract_liab') else None,
                "inventory": round(latest_balance.get('inventory') / 10000, 2) if latest_balance.get('inventory') else None
            },
            "cashflow": {
                "n_cashflow_act": n_cashflow_act_wan,
                "fcf": fcf_wan,
                "burn_rate": round(burn_rate / 10000, 2) if burn_rate else None,
                "runway_months": runway_months
            },
            "derived": {
                "peg": peg,
                "yield_rate_10y": yield_rate_10y
            }
        }

        # 3. 生成 Prompt
        industry = stock_basic.get('industry', '未知') if stock_basic else '未知'
        system_role, user_prompt = FundamentalPrompt.get_prompt(code, industry, data_context)
        return system_role, user_prompt
