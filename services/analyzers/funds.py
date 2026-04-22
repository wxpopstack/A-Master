from ..data_provider import DataProvider
from logger_config import get_logger

logger = get_logger(__name__)

from ..prompts import FundsPrompt

class FundsAnalyzer:
    def __init__(self, data_provider: DataProvider):
        self.data_provider = data_provider

    async def get_prompt(self, code: str, latest_trade_date: str) -> tuple[str, str]:
        """获取资金面分析的 Prompt"""
        moneyflow_df = await self.data_provider.get_moneyflow(code, latest_trade_date)
        toplist_df = await self.data_provider.get_top_list(code, latest_trade_date)
        
        # 处理数据
        # 资金流向 (1/5/20/60日)
        flow_data = {}
        if not moneyflow_df.empty:
            def calc_flow(days):
                sub_df = moneyflow_df.head(days)
                if sub_df.empty:
                    return None
                
                # 主力 = 超大单 + 大单
                main_in = (sub_df['buy_elg_amount'].fillna(0) + sub_df['buy_lg_amount'].fillna(0)).sum()
                main_out = (sub_df['sell_elg_amount'].fillna(0) + sub_df['sell_lg_amount'].fillna(0)).sum()
                main_net = main_in - main_out

                # 散户 = 中单 + 小单
                retail_in = (sub_df['buy_md_amount'].fillna(0) + sub_df['buy_sm_amount'].fillna(0)).sum()
                retail_out = (sub_df['sell_md_amount'].fillna(0) + sub_df['sell_sm_amount'].fillna(0)).sum()
                retail_net = retail_in - retail_out

                # 总成交额 (买入方向)
                total_buy = main_in + retail_in
                
                main_percent = 0
                if total_buy > 0:
                    main_percent = round((main_net / total_buy) * 100, 2)
                
                return {
                    "main_net": round(main_net, 2),
                    "retail_net": round(retail_net, 2),
                    "main_pct": main_percent
                }

            flow_data = {
                "1d": calc_flow(1),
                "5d": calc_flow(5),
                "20d": calc_flow(20),
                "60d": calc_flow(60)
            }
            
        # 股东户数
        holder_num_df = await self.data_provider.get_holder_number(code)
        
        holders_data = {}
        if not holder_num_df.empty:
            row = holder_num_df.iloc[0]
            holders_data = {
                "holder_num": row.get('holder_num'),
                "holder_change_pct": row.get('holder_num_change_pct')
            }

        # 龙虎榜
        dragon_tiger = toplist_df.to_json(orient="records", force_ascii=False) if not toplist_df.empty else "暂无上榜数据"

        data_context = {
            "flow_data": flow_data,
            "holders_data": holders_data,
            "dragon_tiger": dragon_tiger
        }

        return FundsPrompt.get_prompt(data_context)
