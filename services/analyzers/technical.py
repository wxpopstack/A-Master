import pandas as pd
import asyncio
from ..data_provider import DataProvider
from logger_config import get_logger

logger = get_logger(__name__)

from ..prompts import TechnicalPrompt

class TechnicalAnalyzer:
    def __init__(self, data_provider: DataProvider):
        self.data_provider = data_provider

    async def get_prompt(self, code: str, latest_trade_date: str) -> tuple[str, str]:
        """获取技术面分析的 Prompt"""
        # 获取数据 (Limit increased to 60 for High/Low calculation)
        daily_df = await self.data_provider.get_daily_price(code, latest_trade_date, limit=60)
        limit_df = await self.data_provider.get_limit_list(code, latest_trade_date)
        
        # 获取每日指标 (换手率/量比)
        basic_series = await self.data_provider.get_daily_basic(code, latest_trade_date)

        if daily_df is None or daily_df.empty:
            return "", "暂无交易数据，无法进行技术分析。"

        column_mapping = {
            "trade_date": "交易日期",
            "ts_code": "TS代码",
            "industry": "所属行业",
            "name": "股票名称",
            "close": "收盘价",
            "pct_chg": "涨跌幅",
            "amount": "成交额",
            "limit_amount": "板上成交金额(成交价格为该股票跌停价的所有成交额的总和)",
            "float_mv": "流通市值",
            "total_mv": "总市值",
            "turnover_ratio": "换手率",
            "fd_amount": "封单金额(以涨停价买入挂单的资金总量)",
            "first_time": "首次封板时间",
            "last_time": "最后封板时间",
            "open_times": "炸板次数",
            "up_stat": "涨停统计(N/T=T天有N次涨停)",
            "limit_times": "连板数",
            "limit": "涨跌停状态(D跌停U涨停Z炸板)"
        }
        
        limit_info = "近期无涨跌停记录"
        if not limit_df.empty:
             # 过滤只保留存在的列并重命名
            available_cols = [c for c in column_mapping.keys() if c in limit_df.columns]
            limit_df_renamed = limit_df[available_cols].rename(columns=column_mapping)
            limit_info = limit_df_renamed.to_json(orient="records", force_ascii=False)

        # Calculate Indicators Logic
        indicators = {}
        if len(daily_df) >= 1:
            curr = daily_df.iloc[-1]
            # Basic info
            indicators['close'] = curr['close']
            indicators['ma5'] = curr['ma5']
            indicators['ma10'] = curr['ma10']
            indicators['ma20'] = curr['ma20']
            indicators['ma60'] = curr['ma60']
            indicators['macd_dif'] = curr['macd_dif']
            indicators['macd_dea'] = curr['macd_dea']
            indicators['macd'] = curr['macd']
            indicators['kdj_k'] = curr['kdj_k']
            indicators['kdj_d'] = curr['kdj_d']
            indicators['kdj_j'] = curr['kdj_j']
            indicators['rsi_6'] = curr['rsi_6']
            indicators['vol'] = curr['vol'] # Volume
            indicators['amount'] = curr['amount'] # Amount
            
            # Daily Basic info (Turnover / Volume Ratio)
            basic_row = basic_series.iloc[0] if not basic_series.empty else {}
            indicators['turnover_rate'] = basic_row.get('turnover_rate', 'N/A')
            indicators['volume_ratio'] = basic_row.get('volume_ratio', 'N/A')

            # Recent High/Low Calculation
            indicators['high_20'] = daily_df['high'].tail(20).max()
            indicators['low_20'] = daily_df['low'].tail(20).min()
            indicators['high_60'] = daily_df['high'].tail(60).max()
            indicators['low_60'] = daily_df['low'].tail(60).min()
            
            # Default values
            macd_signal = "无信号"
            macd_trend = "震荡"
            vol_status = "持平"
            
            if len(daily_df) >= 2:
                prev = daily_df.iloc[-2]
                
                # --- Volume Analysis ---
                curr_vol = float(curr['vol'])
                prev_vol = float(prev['vol'])
                if prev_vol > 0:
                    vol_ratio = curr_vol / prev_vol
                    if vol_ratio > 1.8:
                        vol_status = f"放量 (是昨日的 {vol_ratio:.1f} 倍)"
                    elif vol_ratio < 0.6:
                        vol_status = f"缩量 (是昨日的 {vol_ratio:.1f} 倍)"
                    elif vol_ratio > 1.0:
                         vol_status = "温和放量"
                    else:
                        vol_status = "小幅缩量"
                
                # --- 判断金叉/死叉 ---
                # 辅助函数：处理可能有 None 的情况
                def get_val(row, key, default=0.0):
                    val = row.get(key)
                    return float(val) if val is not None else default

                curr_diff = get_val(curr, 'macd_dif')
                curr_dea = get_val(curr, 'macd_dea')
                curr_macd = get_val(curr, 'macd')
                
                prev_diff = get_val(prev, 'macd_dif')
                prev_dea = get_val(prev, 'macd_dea')
                prev_macd = get_val(prev, 'macd')

                # 金叉条件：昨天 DIF < DEA，且 今天 DIF > DEA
                if prev_diff < prev_dea and curr_diff > curr_dea:
                    macd_signal = "金叉确立 (买入信号)"
                # 死叉条件：昨天 DIF > DEA，且 今天 DIF < DEA
                elif prev_diff > prev_dea and curr_diff < curr_dea:
                    macd_signal = "死叉确立 (卖出信号)"
                elif prev_diff < prev_dea and curr_diff < curr_dea and curr_macd > prev_macd:
                    macd_signal = "金叉前夕 (趋势向好)"

                # --- 判断红绿柱趋势 ---
                if curr_macd > 0 and curr_macd > prev_macd:
                    macd_trend = "红柱放大 (多头增强)"
                elif curr_macd > 0 and curr_macd < prev_macd:
                    macd_trend = "红柱缩短 (多头衰竭)"
                elif curr_macd < 0 and curr_macd < prev_macd:
                    macd_trend = "绿柱放大 (空头增强)"
                elif curr_macd < 0 and curr_macd > prev_macd:
                    macd_trend = "绿柱缩短 (空头衰竭)"
            
            indicators['macd_signal'] = macd_signal
            indicators['macd_trend'] = macd_trend
            indicators['vol_status'] = vol_status
            
            # KDJ Status
            k = get_val(curr, 'kdj_k')
            d = get_val(curr, 'kdj_d')
            j = get_val(curr, 'kdj_j')
            
            kdj_status = "无明显信号"
            if j > 100:
                kdj_status = "超买 (钝化风险)"
            elif j < 0:
                kdj_status = "超卖 (反弹机会)"
            elif k > d:
                kdj_status = "多头趋势"
            else:
                kdj_status = "空头趋势"
            indicators['kdj_status'] = kdj_status
            
            # RSI Status
            rsi = get_val(curr, 'rsi_6')
            rsi_interpretation = "中性"
            if rsi > 80:
                rsi_interpretation = "超买区"
            elif rsi < 20:
                rsi_interpretation = "超卖区"
            elif rsi > 50:
                rsi_interpretation = "强势区"
            else:
                rsi_interpretation = "弱势区"
            indicators['rsi_interpretation'] = rsi_interpretation

        data_context = {
            "indicators": indicators,
            "limit_info": limit_info
        }
        return TechnicalPrompt.get_prompt(data_context)
