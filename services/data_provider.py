import pandas as pd
from datetime import datetime
from config import settings
from models import (
    StockBasic, DailyPrice, IncomeSheet, CashFlow, BalanceSheet,
    TopHolders, MoneyFlow, TopList, LimitList, DailyBasic, FinaIndicator, YieldCurve, TradeCal
)
from sqlalchemy.orm import Session

import tushare as ts
from sqlalchemy import select, and_, desc, func, text, delete
from sqlalchemy.dialects.mysql import insert as mysql_insert
from logger_config import get_logger
import asyncio
from database import SessionLocal

logger = get_logger(__name__)


class DataProvider:
    def __init__(self):
        self.use_mock = settings.USE_MOCK_TUSHARE

        logger.info(
            f"初始化 DataProvider - 模式: {'Mock' if self.use_mock else 'Real'}")

        if not self.use_mock and settings.TUSHARE_TOKEN:
            try:
                ts.set_token(settings.TUSHARE_TOKEN)
                self.tushare_pro = ts.pro_api()
                logger.info("Tushare API 初始化成功")
            except Exception as e:
                logger.error(f"Tushare API 初始化失败: {e}")
                self.tushare_pro = None

    async def get_latest_trade_date(self) -> str:
        """
        获取当前日期之前的最新交易日
        如果本地交易日历数据不足，会先尝试更新
        """
        return await asyncio.to_thread(self._get_latest_trade_date_sync)

    def _get_latest_trade_date_sync(self) -> str:
        if self.use_mock:
            return datetime.now().strftime("%Y%m%d")

        with SessionLocal() as db:
            # 1. 检查是否需要更新：查出日期最大的那一条记录
            stmt = select(TradeCal).order_by(desc(TradeCal.cal_date)).limit(1)
            latest_record = db.execute(stmt).scalars().first()

            need_update = False
            start_date = None
            yesterday = (datetime.now() - pd.Timedelta(days=1)).date()
            
            if latest_record:
                max_date = latest_record.cal_date
                max_date_dt = datetime.strptime(max_date, "%Y%m%d").date()
                if max_date_dt < yesterday:
                    need_update = True
                    start_date = (max_date_dt + pd.Timedelta(days=1)).strftime("%Y%m%d")
                    logger.info(f"本地交易日历数据较旧 (最大日期: {max_date} < 昨天: {yesterday})，需要更新")
            else:
                need_update = True
                start_date = "19901219"
                logger.info("本地无交易日历数据，需要初始化")
            
            if need_update:
                # 更新到昨天，不更新今天
                end_date = (datetime.now() - pd.Timedelta(days=1)).strftime("%Y%m%d")
                try:
                    logger.info(f"正在从 Tushare 获取交易日历: {start_date} - {end_date}")
                    df = self.tushare_pro.trade_cal(exchange='', start_date=start_date, end_date=end_date)
                    
                    if not df.empty:
                        count = 0
                        for _, row in df.iterrows():
                            cal = TradeCal(
                                exchange=row['exchange'],
                                cal_date=row['cal_date'],
                                is_open=row['is_open'],
                                pretrade_date=row.get('pretrade_date')
                            )
                            db.add(cal)
                            count += 1
                        
                        db.commit()
                        logger.info(f"交易日历更新完成，新增 {count} 条数据")
                        
                        # 更新完成后，重新查询最新的记录
                        stmt = select(TradeCal).order_by(desc(TradeCal.cal_date)).limit(1)
                        latest_record = db.execute(stmt).scalars().first()
                    else:
                        logger.info("Tushare 返回交易日历为空")
                except Exception as e:
                    logger.error(f"更新交易日历失败: {e}", exc_info=True)

            # 判断该记录是否是交易日
            if latest_record.is_open == 1:
                return latest_record.cal_date
            else:
                return latest_record.pretrade_date

    async def fetch_and_save_all_stock_basic(self):
        """
        获取并保存所有正常上市交易的股票列表
        相当于全量更新 stock_basic 表
        """
        await asyncio.to_thread(self._fetch_and_save_all_stock_basic_sync)

    def _fetch_and_save_all_stock_basic_sync(self):
        logger.info("开始全量获取股票基础信息...")

        if self.use_mock:
            logger.warning("Mock 模式下不执行全量更新")
            return

        try:
            # 获取所有正常上市的股票
            # list_status='L' 表示上市中
            fields = 'ts_code,symbol,name,area,industry,market,list_date'
            df = self.tushare_pro.stock_basic(
                exchange='', list_status='L', fields=fields)

            if df.empty:
                logger.warning("Tushare 返回数据为空")
                return

            logger.info(f"Tushare 返回 {len(df)} 条股票数据，开始写入数据库...")

            with SessionLocal() as db:
                count = 0
                for _, row in df.iterrows():
                    # 检查是否存在
                    stmt = select(StockBasic).where(
                        StockBasic.ts_code == row['ts_code'])
                    existing_stock = db.execute(stmt).scalars().first()

                    if existing_stock:
                        # 更新
                        existing_stock.symbol = row['symbol']
                        existing_stock.name = row['name']
                        existing_stock.area = row['area']
                        existing_stock.industry = row['industry']
                        existing_stock.market = row['market']
                        existing_stock.list_date = row['list_date']
                    else:
                        # 新增
                        stock = StockBasic(
                            ts_code=row['ts_code'],
                            symbol=row['symbol'],
                            name=row['name'],
                            area=row['area'],
                            industry=row['industry'],
                            market=row['market'],
                            list_date=row['list_date'],
                        )
                        db.add(stock)

                    count += 1
                    if count % 100 == 0:
                        db.commit()  # 分批提交

                db.commit()  # 提交剩余的
            logger.info(f"全量更新完成，共处理 {count} 条数据")

        except Exception as e:
            logger.error(f"全量获取股票基础信息失败: {e}", exc_info=True)
            # db.rollback() # Context manager handles rollback on error if needed, but here we catch exception.
            # With SessionLocal context manager, we might need manual rollback if we want to be explicit,
            # but since we commit in chunks, previous chunks are committed.
            # The context manager closes the session.

    async def get_stock_basic(self, code: str):
        """获取股票基础信息"""
        return await asyncio.to_thread(self._get_stock_basic_sync, code)

    def _get_stock_basic_sync(self, code: str):
        logger.info(f"正在获取股票基础信息 - 代码: {code}")

        if self.use_mock:
            logger.info(f"使用 Mock 数据返回股票基础信息 - 代码: {code}")
            logger.info(f"使用 Mock 数据返回股票基础信息 - 代码: {code}")
            return pd.DataFrame([{
                "ts_code": "600519.SH",
                "name": "贵州茅台",
                "industry": "白酒",
                "area": "贵州",
                "market": "主板"
            }])

        with SessionLocal() as db:
            # 1. 查库
            logger.info(f"查询本地数据库 - 代码: {code}")
            stmt = select(StockBasic).where(StockBasic.ts_code == code)
            result = db.execute(stmt)
            stock = result.scalars().first()

            if stock:
                logger.info(f"数据库命中 - 代码: {code}, 名称: {stock.name}")
                logger.info(f"数据库命中 - 代码: {code}, 名称: {stock.name}")
                return pd.DataFrame([{
                    "ts_code": stock.ts_code,
                    "symbol": stock.symbol,
                    "name": stock.name,
                    "industry": stock.industry,
                    "area": stock.area,
                    "market": stock.market
                }])

            # 2. 查Tushare
            logger.info(f"数据库未命中，查询 Tushare API - 代码: {code}")
            try:
                df = self.tushare_pro.stock_basic(ts_code=code)
                if not df.empty:
                    record = df.iloc[0]
                    stock = StockBasic(
                        ts_code=record['ts_code'],
                        symbol=record['symbol'],
                        name=record['name'],
                        area=record['area'],
                        industry=record['industry'],
                        market=record['market'],
                        list_date=record['list_date']
                    )
                    db.add(stock)
                    db.commit()
                    logger.info(
                        f"Tushare 查询成功并已存入数据库 - 代码: {code}, 名称: {record['name']}")
                    return pd.DataFrame([{
                        "ts_code": stock.ts_code,
                        "name": stock.name,
                        "industry": stock.industry,
                        "area": stock.area,
                        "market": stock.market
                    }])
            except Exception as e:
                logger.error(f"获取股票基础信息失败 (Tushare): {e}", exc_info=True)
                return pd.DataFrame()

            return pd.DataFrame()

    async def get_all_stocks_basic(self):
        """获取所有股票的基础信息（代码和名称）"""
        logger.info("正在获取所有股票基础信息")

        if self.use_mock:
            logger.info("使用 Mock 数据返回所有股票列表")
            return [
                {"ts_code": "600519.SH", "name": "贵州茅台"},
                {"ts_code": "000001.SZ", "name": "平安银行"},
                {"ts_code": "000002.SZ", "name": "万科A"},
                {"ts_code": "600036.SH", "name": "招商银行"},
                {"ts_code": "601318.SH", "name": "中国平安"},
                {"ts_code": "300750.SZ", "name": "宁德时代"},
                {"ts_code": "601888.SH", "name": "中国中免"},
                {"ts_code": "000858.SZ", "name": "五粮液"},
                {"ts_code": "601012.SH", "name": "隆基绿能"},
                {"ts_code": "002594.SZ", "name": "比亚迪"}
            ]

        # 查库
        with SessionLocal() as db:
            stmt = select(StockBasic.ts_code, StockBasic.name).order_by(
                StockBasic.ts_code)
            result = db.execute(stmt)
            stocks = result.all()

            return [{"ts_code": s.ts_code, "name": s.name} for s in stocks]

    async def get_daily_price(self, code: str, latest_trade_date: str, limit: int = 1):
        """
        获取日线行情
        :param limit: 获取最近 N 条数据。默认为 1，返回 dict；若 > 1，返回 DataFrame
        """
        return await asyncio.to_thread(self._get_daily_price_sync, code, latest_trade_date, limit)

    def _get_daily_price_sync(self, code: str, latest_trade_date: str, limit: int = 1):
        logger.info(f"正在获取日线行情 - 代码: {code}, 最新交易日: {latest_trade_date}, limit: {limit}")

        if self.use_mock:
            logger.info(f"使用 Mock 数据返回日线行情 - 代码: {code}")
            # 生成一些模拟的日线数据
            dates = pd.date_range(end=datetime.now(),
                                  periods=200).strftime("%Y%m%d").tolist()
            
            # 构造 Mock 数据
            mock_data = {
                "trade_date": dates,
                "open": [1500.0 + i for i in range(200)],
                "close": [1510.0 + i for i in range(200)],
                "high": [1520.0 + i for i in range(200)],
                "low": [1490.0 + i for i in range(200)],
                "vol": [10000 + i * 10 for i in range(200)],
                "ma5": [1505.0 + i for i in range(200)],
                "ma10": [1490.0 + i for i in range(200)],
                "ma20": [1480.0 + i for i in range(200)],
                "ma60": [1450.0 + i for i in range(200)],
                "macd_dif": [10.0 + i for i in range(200)],
                "macd_dea": [9.0 + i for i in range(200)],
                "macd": [2.0 + i for i in range(200)], # macd bar
                "kdj_k": [50 + i%50 for i in range(200)],
                "kdj_d": [50 + i%50 for i in range(200)],
                "kdj_j": [50 + i%50 for i in range(200)],
                "rsi_6": [60 + i%40 for i in range(200)]
            }
            df = pd.DataFrame(mock_data)
            
            # Sort descending by date to simulate DB fetch
            df = df.sort_values(by="trade_date", ascending=False).head(limit)
            
            return df.sort_values(by="trade_date", ascending=True)

        with SessionLocal() as db:
            # 1. 检查本地数据时效性
            stmt = select(func.max(DailyPrice.trade_date)).where(DailyPrice.ts_code == code)
            max_date = db.execute(stmt).scalar()
            
            fetch_start = None
            fetch_end = latest_trade_date
            
            if not max_date:
                # 无数据，默认获取最近90天
                fetch_start = (datetime.strptime(latest_trade_date, "%Y%m%d") - pd.Timedelta(days=90)).strftime("%Y%m%d")
                logger.info(f"本地无日线数据，初始化获取: {fetch_start} - {fetch_end}")
            elif max_date < latest_trade_date:
                # 数据滞后，增量更新
                fetch_start = (datetime.strptime(max_date, "%Y%m%d") + pd.Timedelta(days=1)).strftime("%Y%m%d")
                logger.info(f"本地日线数据滞后 (Max: {max_date} < Latest: {latest_trade_date})，更新范围: {fetch_start} - {fetch_end}")
            
            if fetch_start:
                try:
                    df_tech = self.tushare_pro.stk_factor_pro(ts_code=code, start_date=fetch_start, end_date=fetch_end)
                    
                    if df_tech is not None and not df_tech.empty:
                        # Replace NaN with None for database insertion
                        df_tech = df_tech.astype(object).where(pd.notnull(df_tech), None)
                        
                        records_to_insert = []
                        for _, row in df_tech.iterrows():
                            if pd.isna(row.get("amount")): row["amount"] = 0
                            
                            price = DailyPrice(
                                ts_code=row['ts_code'],
                                trade_date=row['trade_date'],
                                open=row['open_qfq'],
                                high=row['high_qfq'],
                                low=row['low_qfq'],
                                close=row['close_qfq'],
                                pre_close=row.get('pre_close'),
                                change=row.get('change'),
                                pct_chg=row.get('pct_chg'),
                                vol=row['vol'],
                                amount=row.get('amount'),
                                ma5=row.get('ema_qfq_5'),
                                ma10=row.get('ema_qfq_10'),
                                ma20=row.get('ema_qfq_20'),
                                ma60=row.get('ema_qfq_60'),
                                macd_dif=row.get('macd_dif_qfq'),
                                macd_dea=row.get('macd_dea_qfq'),
                                macd=row.get('macd_qfq'),
                                kdj_k=row.get('kdj_k_qfq'),
                                kdj_d=row.get('kdj_d_qfq'),
                                kdj_j=row.get('kdj_qfq'),
                                rsi_6=row.get('rsi_qfq_6')
                            )
                            db.add(price)
                        db.commit()
                        logger.info(f"日线数据更新完成，新增 {len(df_tech)} 条")
                except Exception as e:
                    logger.error(f"更新日线数据失败: {e}", exc_info=True)

            stmt = select(DailyPrice).where(DailyPrice.ts_code == code)
            stmt = stmt.order_by(DailyPrice.trade_date.desc()).limit(limit)

            result = db.execute(stmt)
            prices_list = result.scalars().all()
            
            if not prices_list:
                return pd.DataFrame()

            # 转为 DataFrame 并按日期升序排列 (旧->新)
            data = [{
                "trade_date": p.trade_date,
                "open": p.open,
                "high": p.high,
                "low": p.low,
                "close": p.close,
                "vol": p.vol,
                "amount": p.amount,
                "pct_chg": p.pct_chg,
                "ma5": p.ma5,
                "ma10": p.ma10,
                "ma20": p.ma20,
                "ma60": p.ma60,
                "macd_dif": p.macd_dif,
                "macd_dea": p.macd_dea,
                "macd": p.macd,
                "kdj_k": p.kdj_k,
                "kdj_d": p.kdj_d,
                "kdj_j": p.kdj_j,
                "rsi_6": p.rsi_6
            } for p in prices_list]
            return pd.DataFrame(data).sort_values(by="trade_date", ascending=True)

    async def fetch_and_save_daily_history(self, code: str):
        """
        获取并保存某只股票的全部历史行情数据
        会自动处理增量更新：
        1. 如果数据库无数据，从上市日期开始获取
        2. 如果数据库有数据，从最近一次交易日期的下一天开始获取
        """
        await asyncio.to_thread(self._fetch_and_save_daily_history_sync, code)

    def _fetch_and_save_daily_history_sync(self, code: str):
        logger.info(f"开始同步股票历史行情 - 代码: {code}")

        if self.use_mock:
            logger.warning("Mock 模式下不执行历史行情同步")
            return

        with SessionLocal() as db:
            # 1. 确定开始日期
            start_date = None

            # 查库获取已有数据的最大日期
            stmt = select(func.max(DailyPrice.trade_date)).where(
                DailyPrice.ts_code == code
            )
            max_date = db.execute(stmt).scalar()
            # 最大日期与当前日期的昨天进行比较，如果最大日期与昨天的日期相同，则认为已是最新数据
            # 若最大日期早于昨天的日期，则需要更新
            if max_date:
                try:
                    max_date_dt = datetime.strptime(max_date, "%Y%m%d").date()
                    yesterday = (datetime.now() - pd.Timedelta(days=1)).date()
                    if max_date_dt >= yesterday:
                        logger.info(f"股票 {code} 的日线数据已是最新，最大日期: {max_date}")
                        return
                    else:
                        start_date = (
                            max_date_dt + pd.Timedelta(days=1)).strftime("%Y%m%d")
                        logger.info(
                            f"数据库已有数据，最大日期: {max_date}，将从 {start_date} 开始获取")
                except ValueError:
                    logger.error(f"数据库日期格式错误: {max_date}")

            if not start_date:
                # 如果没数据或计算失败，尝试获取上市日期
                stmt = select(StockBasic.list_date).where(
                    StockBasic.ts_code == code)
                list_date = db.execute(stmt).scalar()

                if list_date:
                    start_date = list_date
                    logger.info(f"数据库无行情数据，将从上市日期 {start_date} 开始获取")
                else:
                    # 如果连上市日期都没有，默认给个较早的日期，或者报错
                    start_date = "19901219"  # 上交所成立日
                    logger.warning(f"未找到上市日期，默认从 {start_date} 开始获取")

            # 2. 确定结束日期
            end_date = datetime.now().strftime("%Y%m%d")

            if start_date > end_date:
                logger.info("数据已是最新，无需更新")
                return

            # 3. 循环获取数据
            # Tushare daily 接口一次最多返回 4000-5000 条。如果超过，需要分段。
            # 简单起见，我们按每 15 年分段

            current_start = start_date
            total_fetched = 0
            # buffer_df = pd.DataFrame() # Buffer no longer needed for ts.pro_bar

            while current_start <= end_date:
                curr_start_dt = datetime.strptime(current_start, "%Y%m%d")
                curr_end_dt = curr_start_dt + pd.Timedelta(days=365 * 15)
                current_end = curr_end_dt.strftime("%Y%m%d")

                if current_end > end_date:
                    current_end = end_date

                logger.info(f"正在获取分段数据: {current_start} - {current_end}")

                try:
                    # Use ts.pro_bar
                    df = ts.pro_bar(
                        ts_code=code, start_date=current_start, end_date=current_end,
                        adj='qfq', ma=[5, 10, 20, 60]
                    )

                    if df is not None and not df.empty:
                        # Replace NaN with None for database insertion
                        df = df.astype(object).where(pd.notnull(df), None)

                        # 存库，直接批量插入即可，暂不考虑重复的可能性
                        records_to_insert = []
                        for _, row in df.iterrows():
                            # 实际测试发现有的日期的 amount 为 nan，插入会报错
                            if pd.isna(row["amount"]):
                                row["amount"] = 0
                            records_to_insert.append(
                                {
                                    "ts_code": row["ts_code"],
                                    "trade_date": row["trade_date"],
                                    "open": row["open"],
                                    "high": row["high"],
                                    "low": row["low"],
                                    "close": row["close"],
                                    "pre_close": row.get("pre_close"),
                                    "change": row.get("change"),
                                    "pct_chg": row.get("pct_chg"),
                                    "vol": row["vol"],
                                    "amount": row.get("amount"),
                                    "ma5": row.get("ma5"),
                                    "ma10": row.get("ma10"),
                                    "ma20": row.get("ma20"),
                                    "ma60": row.get("ma60"),
                                }
                            )

                        if records_to_insert:
                            db.bulk_insert_mappings(
                                DailyPrice, records_to_insert)
                            db.commit()
                            count = len(records_to_insert)
                        else:
                            count = 0

                        total_fetched += count
                        logger.info(f"分段获取完成，新增 {count} 条数据")
                    else:
                        logger.info("该时间段无数据")

                except Exception as e:
                    logger.error(f"获取日线数据失败: {e}", exc_info=True)
                    if "每分钟最多访问" in str(e):
                        logger.warning("触发 Tushare 频率限制，重试...")
                        continue
                    # 遇到其他错误继续下一段

                # 更新下一段的开始日期
                current_start = (datetime.strptime(current_end, "%Y%m%d") + pd.Timedelta(days=1)).strftime("%Y%m%d")
            logger.info(f"股票 {code} 历史行情同步完成，共新增 {total_fetched} 条")

    async def get_income_sheet(self, code: str):
        """获取利润表"""
        return await asyncio.to_thread(self._get_income_sheet_sync, code)

    def _get_income_sheet_sync(self, code: str):
        logger.info(f"正在获取利润表数据 - 代码: {code}")

        if self.use_mock:
            logger.info(f"使用 Mock 数据返回利润表 - 代码: {code}")
            return pd.DataFrame({
                "end_date": ["20231231", "20221231", "20211231"],
                "total_revenue": [100000, 90000, 80000],
                "n_income": [50000, 45000, 40000]
            })

        with SessionLocal() as db:
            # 1. 检查本地数据时效性
            stmt = select(func.max(IncomeSheet.end_date)).where(IncomeSheet.ts_code == code)
            max_date = db.execute(stmt).scalar()
            
            fetch_start = None
            today = datetime.now().strftime("%Y%m%d")
            
            if not max_date:
                # 无数据，默认获取最近 3 年
                fetch_start = (datetime.now() - pd.Timedelta(days=365*3)).strftime("%Y%m%d")
                logger.info(f"本地无利润表数据，初始化获取: {fetch_start} - {today}")
            else:
                # 检查是否过期 (超过 90 天)
                try:
                    max_date_dt = datetime.strptime(max_date, "%Y%m%d")
                    days_diff = (datetime.now() - max_date_dt).days
                    if days_diff > 90:
                        # 尝试更新，从上次报告期开始查 (覆盖公告日期)
                        fetch_start = max_date
                        logger.info(f"本地利润表数据可能过时 (Latest: {max_date}, Diff: {days_diff} days)，尝试更新: {fetch_start} - {today}")
                except ValueError:
                    logger.error(f"日期格式错误: {max_date}")

            if fetch_start:
                try:
                    df = self.tushare_pro.income(
                        ts_code=code, start_date=fetch_start, end_date=today,
                        fields='ts_code,end_date,basic_eps,total_revenue,oper_cost,n_income,n_income_attr_p,rd_exp,int_exp,assets_impair_loss,invest_income,operate_profit'
                    )

                    if not df.empty:
                        # 去重
                        df = df.drop_duplicates(subset=['ts_code', 'end_date'])
                        df = df.astype(object).where(pd.notnull(df), None)

                        for _, row in df.iterrows():
                            stmt = select(IncomeSheet).where(
                                and_(IncomeSheet.ts_code == row['ts_code'],
                                     IncomeSheet.end_date == row['end_date'])
                            )
                            exists = db.execute(stmt).scalars().first()

                            if not exists:
                                income = IncomeSheet(
                                    ts_code=row['ts_code'],
                                    end_date=row['end_date'],
                                    basic_eps=row.get('basic_eps'),
                                    total_revenue=row.get('total_revenue'),
                                    oper_cost=row.get('oper_cost'),
                                    n_income=row.get('n_income'),
                                    n_income_attr_p=row.get('n_income_attr_p'),
                                    rd_exp=row.get('rd_exp'),
                                    int_exp=row.get('int_exp'),
                                    assets_impair_loss=row.get('assets_impair_loss'),
                                    invest_income=row.get('invest_income'),
                                    operate_profit=row.get('operate_profit')
                                )
                                db.add(income)
                        db.commit()
                        logger.info(f"Tushare 利润表查询成功并已存入数据库 - 条数: {len(df)}")
                except Exception as e:
                    logger.error(f"获取利润表失败 (Tushare): {e}", exc_info=True)

            # 2. 查询返回
            stmt = select(IncomeSheet).where(IncomeSheet.ts_code == code).order_by(
                IncomeSheet.end_date.desc()).limit(5)
            result = db.execute(stmt)
            incomes = result.scalars().all()

            if incomes:
                data = [{
                    "end_date": i.end_date,
                    "total_revenue": i.total_revenue,
                    "oper_cost": i.oper_cost,
                    "n_income": i.n_income,
                    "n_income_attr_p": i.n_income_attr_p,
                    "rd_exp": i.rd_exp,
                    "int_exp": i.int_exp,
                    "assets_impair_loss": i.assets_impair_loss,
                    "invest_income": i.invest_income,
                    "operate_profit": i.operate_profit
                } for i in incomes]
                return pd.DataFrame(data)

            return pd.DataFrame()

    async def get_cashflow_sheet(self, code: str):
        """获取现金流量表"""
        return await asyncio.to_thread(self._get_cashflow_sheet_sync, code)

    def _get_cashflow_sheet_sync(self, code: str):
        logger.info(f"正在获取现金流量表数据 - 代码: {code}")

        if self.use_mock:
            logger.info(f"使用 Mock 数据返回现金流量表 - 代码: {code}")
            return pd.DataFrame({
                "end_date": ["20231231", "20221231", "20211231"],
                "n_cashflow_act": [10000, 9000, 8000],
                "n_cashflow_inv_act": [-5000, -4000, -3000],
                "n_cashflow_fina_act": [-2000, -1000, -500],
                "c_cash_equ_end_period": [20000, 15000, 10000]
            })

        with SessionLocal() as db:
            # 1. 检查本地数据时效性
            stmt = select(func.max(CashFlow.end_date)).where(CashFlow.ts_code == code)
            max_date = db.execute(stmt).scalar()
            
            fetch_start = None
            today = datetime.now().strftime("%Y%m%d")
            
            if not max_date:
                # 无数据，默认获取最近 3 年
                fetch_start = (datetime.now() - pd.Timedelta(days=365*3)).strftime("%Y%m%d")
                logger.info(f"本地无现金流量表数据，初始化获取: {fetch_start} - {today}")
            else:
                # 检查是否过期 (超过 90 天)
                try:
                    max_date_dt = datetime.strptime(max_date, "%Y%m%d")
                    days_diff = (datetime.now() - max_date_dt).days
                    if days_diff > 90:
                        fetch_start = max_date
                        logger.info(f"本地现金流量表数据可能过时 (Latest: {max_date}, Diff: {days_diff} days)，尝试更新: {fetch_start} - {today}")
                except ValueError:
                    logger.error(f"日期格式错误: {max_date}")

            if fetch_start:
                try:
                    df = self.tushare_pro.cashflow(
                        ts_code=code, start_date=fetch_start, end_date=today,
                        fields='ts_code,end_date,net_profit,n_cashflow_act,n_cashflow_inv_act,n_cashflow_fina_act,c_pay_acq_const_fiolta,c_cash_equ_end_period'
                    )

                    if not df.empty:
                        # 去重
                        df = df.drop_duplicates(subset=['ts_code', 'end_date'])
                        # Replace NaN with None for database insertion
                        df = df.astype(object).where(pd.notnull(df), None)

                        for _, row in df.iterrows():
                            stmt = select(CashFlow).where(
                                and_(CashFlow.ts_code == row['ts_code'],
                                     CashFlow.end_date == row['end_date'])
                            )
                            exists = db.execute(stmt).scalars().first()

                            if not exists:
                                flow = CashFlow(
                                    ts_code=row['ts_code'],
                                    end_date=row['end_date'],
                                    net_profit=row.get('net_profit'),
                                    n_cashflow_act=row.get('n_cashflow_act'),
                                    n_cashflow_inv_act=row.get('n_cashflow_inv_act'),
                                    n_cashflow_fina_act=row.get('n_cashflow_fina_act'),
                                    c_pay_acq_const_fiolta=row.get('c_pay_acq_const_fiolta'),
                                    c_cash_equ_end_period=row.get('c_cash_equ_end_period')
                                )
                                db.add(flow)
                        db.commit()
                        logger.info(f"Tushare 现金流量表查询成功并已存入数据库 - 条数: {len(df)}")
                except Exception as e:
                    logger.error(f"获取现金流量表失败 (Tushare): {e}", exc_info=True)

            # 2. 查询返回
            stmt = select(CashFlow).where(CashFlow.ts_code == code).order_by(
                CashFlow.end_date.desc()).limit(5)
            result = db.execute(stmt)
            flows = result.scalars().all()

            if flows:
                data = [{
                    "end_date": f.end_date,
                    "n_cashflow_act": f.n_cashflow_act,
                    "n_cashflow_inv_act": f.n_cashflow_inv_act,
                    "n_cashflow_fina_act": f.n_cashflow_fina_act,
                    "c_cash_equ_end_period": f.c_cash_equ_end_period,
                    "c_pay_acq_const_fiolta": f.c_pay_acq_const_fiolta,
                    "net_profit": f.net_profit
                } for f in flows]
                return pd.DataFrame(data)

            return pd.DataFrame()

    async def get_balance_sheet(self, code: str):
        """获取资产负债表"""
        return await asyncio.to_thread(self._get_balance_sheet_sync, code)

    def _get_balance_sheet_sync(self, code: str):
        logger.info(f"正在获取资产负债表数据 - 代码: {code}")

        if self.use_mock:
            logger.info(f"使用 Mock 数据返回资产负债表 - 代码: {code}")
            return pd.DataFrame({
                "end_date": ["20231231", "20221231", "20211231"],
                "total_assets": [200000, 180000, 160000],
                "total_liab": [100000, 90000, 80000],
                "total_liab": [100000, 90000, 80000],
                "total_hldr_eqy_exc_min_int": [90000, 80000, 70000],
                "money_cap": [50000, 40000, 30000]
            })

        with SessionLocal() as db:
            # 1. 检查本地数据时效性
            stmt = select(func.max(BalanceSheet.end_date)).where(BalanceSheet.ts_code == code)
            max_date = db.execute(stmt).scalar()
            
            fetch_start = None
            today = datetime.now().strftime("%Y%m%d")
            
            if not max_date:
                # 无数据，默认获取最近 3 年
                fetch_start = (datetime.now() - pd.Timedelta(days=365*3)).strftime("%Y%m%d")
                logger.info(f"本地无资产负债表数据，初始化获取: {fetch_start} - {today}")
            else:
                # 检查是否过期 (超过 90 天)
                try:
                    max_date_dt = datetime.strptime(max_date, "%Y%m%d")
                    days_diff = (datetime.now() - max_date_dt).days
                    if days_diff > 90:
                        fetch_start = max_date
                        logger.info(f"本地资产负债表数据可能过时 (Latest: {max_date}, Diff: {days_diff} days)，尝试更新: {fetch_start} - {today}")
                except ValueError:
                    logger.error(f"日期格式错误: {max_date}")

            if fetch_start:
                try:
                    df = self.tushare_pro.balancesheet(
                        ts_code=code, start_date=fetch_start, 
                        fields='ts_code,end_date,money_cap,total_assets,total_liab,total_cur_assets,total_cur_liab,notes_receiv,accounts_receiv,oth_receiv,prepayment,div_receiv,int_receiv,inventories,contract_liab,cip,short_loan,long_loan,total_hldr_eqy_exc_min_int,total_hldr_eqy_inc_min_int')

                    if not df.empty:
                        # 去重
                        df = df.drop_duplicates(subset=['ts_code', 'end_date'])
                        # Replace NaN with None for database insertion
                        df = df.astype(object).where(pd.notnull(df), None)

                        for _, row in df.iterrows():
                            stmt = select(BalanceSheet).where(
                                and_(BalanceSheet.ts_code == row['ts_code'],
                                     BalanceSheet.end_date == row['end_date'])
                            )
                            exists = db.execute(stmt).scalars().first()

                            if not exists:
                                balance = BalanceSheet(
                                    ts_code=row['ts_code'],
                                    end_date=row['end_date'],
                                    total_assets=row.get('total_assets'),
                                    total_liab=row.get('total_liab'),
                                    total_cur_assets=row.get('total_cur_assets'),
                                    total_cur_liab=row.get('total_cur_liab'),
                                    notes_receiv=row.get('notes_receiv'),
                                    accounts_receiv=row.get('accounts_receiv'),
                                    oth_receiv=row.get('oth_receiv'),
                                    prepayment=row.get('prepayment'),
                                    div_receiv=row.get('div_receiv'),
                                    int_receiv=row.get('int_receiv'),
                                    inventory=row.get('inventories'),
                                    contract_liab=row.get('contract_liab'),
                                    cip=row.get('cip'),
                                    short_loan=row.get('short_loan'),
                                    long_loan=row.get('long_loan'),
                                    total_hldr_eqy_inc_min_int=row.get('total_hldr_eqy_inc_min_int'),
                                    total_hldr_eqy_exc_min_int=row.get('total_hldr_eqy_exc_min_int'),
                                    money_cap=row.get('money_cap')
                                )
                                db.add(balance)
                        db.commit()
                        logger.info(f"Tushare 资产负债表查询成功并已存入数据库 - 条数: {len(df)}")
                except Exception as e:
                    logger.error(f"获取资产负债表失败 (Tushare): {e}", exc_info=True)

            # 2. 查询返回
            stmt = select(BalanceSheet).where(BalanceSheet.ts_code == code).order_by(
                BalanceSheet.end_date.desc()).limit(5)
            result = db.execute(stmt)
            balances = result.scalars().all()

            if balances:
                data = [{
                    "end_date": b.end_date,
                    "total_assets": b.total_assets,
                    "total_liab": b.total_liab,
                    "total_cur_assets": b.total_cur_assets,
                    "total_cur_liab": b.total_cur_liab,
                    "notes_receiv": b.notes_receiv,
                    "accounts_receiv": b.accounts_receiv,
                    "oth_receiv": b.oth_receiv,
                    "prepayment": b.prepayment,
                    "div_receiv": b.div_receiv,
                    "int_receiv": b.int_receiv,
                    "inventory": b.inventory,
                    "contract_liab": b.contract_liab,
                    "cip": b.cip,
                    "short_loan": b.short_loan,
                    "long_loan": b.long_loan,
                    "total_hldr_eqy_inc_min_int": b.total_hldr_eqy_inc_min_int,
                    "total_hldr_eqy_exc_min_int": b.total_hldr_eqy_exc_min_int,
                    "money_cap": b.money_cap
                } for b in balances]
                return pd.DataFrame(data)


            return pd.DataFrame()

    async def get_top_holders(self, code: str):
        """获取前十大股东"""
        return await asyncio.to_thread(self._get_top_holders_sync, code)

    def _get_top_holders_sync(self, code: str):
        logger.info(f"正在获取前十大股东数据 - 代码: {code}")

        if self.use_mock:
            logger.info(f"使用 Mock 数据返回前十大股东 - 代码: {code}")
            return pd.DataFrame([
                {"holder_name": "某基金A", "hold_amount": 1000000},
                {"holder_name": "某保险B", "hold_amount": 800000}
            ])

        with SessionLocal() as db:
            # 1. 查库 (获取最近一期的)
            logger.info(f"查询本地数据库股东数据 - 代码: {code}")
            from models import TopHolders
            stmt = select(TopHolders).where(TopHolders.ts_code ==
                                            code).order_by(TopHolders.end_date.desc())
            result = db.execute(stmt)
            holders = result.scalars().all()

            if holders:
                # 简单返回最近一期的所有股东
                latest_date = holders[0].end_date
                current_holders = [
                    h for h in holders if h.end_date == latest_date]
                logger.info(
                    f"数据库命中股东数据 - 报告期: {latest_date}, 条数: {len(current_holders)}")
                data = [{
                    "holder_name": h.holder_name,
                    "hold_amount": h.hold_amount
                } for h in current_holders]
                return pd.DataFrame(data)

            # 2. 查Tushare
            logger.info(f"数据库数据不足，查询 Tushare API (股东) - 代码: {code}")
            try:
                start_date = (datetime.now() -
                              pd.Timedelta(days=365)).strftime("%Y%m%d")
                df = self.tushare_pro.top10_holders(
                    ts_code=code, start_date=start_date)

                if not df.empty:
                    for _, row in df.iterrows():
                        stmt = select(TopHolders).where(
                            and_(TopHolders.ts_code == row['ts_code'],
                                 TopHolders.end_date == row['end_date'],
                                 TopHolders.holder_name == row['holder_name'])
                        )
                        exists = db.execute(stmt).scalars().first()

                        if not exists:
                            holder = TopHolders(
                                ts_code=row['ts_code'],
                                ann_date=row.get('ann_date'),
                                end_date=row['end_date'],
                                holder_name=row['holder_name'],
                                hold_amount=row.get('hold_amount'),
                                hold_ratio=row.get('hold_ratio')
                            )
                            db.add(holder)
                    db.commit()
                    logger.info(f"Tushare 股东数据查询成功并已存入数据库 - 条数: {len(df)}")
                    return df
            except Exception as e:
                logger.error(f"获取前十大股东失败 (Tushare): {e}", exc_info=True)

            return pd.DataFrame()

    async def get_holder_number(self, code: str):
        """获取股东户数"""
        return await asyncio.to_thread(self._get_holder_number_sync, code)

    def _get_holder_number_sync(self, code: str):
        logger.info(f"正在获取股东户数数据 - 代码: {code}")

        if self.use_mock:
            return pd.DataFrame()

        with SessionLocal() as db:
            from models import StockHolderNumber
            
            # 1. 检查本地数据时效性
            stmt = select(func.max(StockHolderNumber.end_date)).where(StockHolderNumber.ts_code == code)
            max_date = db.execute(stmt).scalar()
            
            fetch_start = None
            today = datetime.now().strftime("%Y%m%d")
            
            if not max_date:
                # 无数据，默认获取最近 1 年
                fetch_start = (datetime.now() - pd.Timedelta(days=365)).strftime("%Y%m%d")
                logger.info(f"本地无股东户数数据，初始化获取: {fetch_start} - {today}")
            else:
                # 检查是否过期 (超过 90 天 - 参照财报逻辑)
                try:
                    max_date_dt = datetime.strptime(max_date, "%Y%m%d")
                    days_diff = (datetime.now() - max_date_dt).days
                    if days_diff > 90:
                        fetch_start = max_date
                        logger.info(f"本地股东户数数据可能过时 (Latest: {max_date}, Diff: {days_diff} days)，尝试更新: {fetch_start} - {today}")
                except ValueError:
                    logger.error(f"日期格式错误: {max_date}")

            if fetch_start:
                try:
                    df = self.tushare_pro.stk_holdernumber(ts_code=code, start_date=fetch_start, end_date=today)
                    
                    if not df.empty:
                        # 确保按日期升序排列以便计算
                        df = df.sort_values('end_date')
                        
                        # 尝试获取数据库中最新的记录（用于计算第一条新数据的变动）
                        # 查找 end_date < fetch_start 的最新一条
                        prev_holder_num = None
                        stmt = select(StockHolderNumber.holder_num).where(
                            and_(StockHolderNumber.ts_code == code, StockHolderNumber.end_date < df.iloc[0]['end_date'])
                        ).order_by(StockHolderNumber.end_date.desc()).limit(1)
                        prev_holder_num = db.execute(stmt).scalar()

                        # 计算变动
                        # shift(1) 获取上一行数据，对于第一行，如果 prev_holder_num 存在则使用它
                        df['prev_holder_num'] = df['holder_num'].shift(1)
                        
                        if prev_holder_num is not None:
                            df.iloc[0, df.columns.get_loc('prev_holder_num')] = prev_holder_num
                            
                        # 计算 diff 和 pct_change
                        # 只有当 prev_holder_num 存在（即非 NaN）时，第一行的计算才有效
                        df['holder_num_change'] = df['holder_num'] - df['prev_holder_num']
                        df['holder_num_change_pct'] = (df['holder_num'] - df['prev_holder_num']) / df['prev_holder_num'] * 100
                        
                        # 填充 NaN 为 None 或 0 (视需求而定，数据库 nullable 则用 None)
                        # 这里我们只存有意义的值，NaN 留为 None
                        
                        # 去重 (以防万一)
                        df = df.drop_duplicates(subset=['ts_code', 'end_date'])
                        
                        # 准备入库
                        df = df.astype(object).where(pd.notnull(df), None)
                        
                        records = []
                        for _, row in df.iterrows():
                            records.append({
                                "ts_code": row['ts_code'],
                                "ann_date": row.get('ann_date'),
                                "end_date": row['end_date'],
                                "holder_num": row.get('holder_num'),
                                "holder_num_change": row.get('holder_num_change'),
                                "holder_num_change_pct": row.get('holder_num_change_pct')
                            })
                            
                        if records:
                            stmt = mysql_insert(StockHolderNumber).values(records).prefix_with('IGNORE')
                            db.execute(stmt)
                            db.commit()
                            logger.info(f"股东户数数据更新完成(含计算变动)，新增 {len(records)} 条")
                except Exception as e:
                    logger.error(f"获取股东户数失败 (Tushare): {e}", exc_info=True)

            # 2. 查询返回 (最近 1 条)
            stmt = select(StockHolderNumber).where(StockHolderNumber.ts_code == code).order_by(
                StockHolderNumber.end_date.desc()).limit(1)
            result = db.execute(stmt)
            holder = result.scalars().first()

            if holder:
                 return pd.DataFrame([{
                     "end_date": holder.end_date,
                     "holder_num": holder.holder_num,
                     "holder_num_change": holder.holder_num_change,
                     "holder_num_change_pct": holder.holder_num_change_pct
                 }])

            return pd.DataFrame()


    async def get_moneyflow(self, code: str, latest_trade_date: str):
        """获取个股资金流向"""
        return await asyncio.to_thread(self._get_moneyflow_sync, code, latest_trade_date)

    def _get_moneyflow_sync(self, code: str, latest_trade_date: str):
        logger.info(f"正在获取资金流向数据 - 代码: {code}, 最新交易日: {latest_trade_date}")

        if self.use_mock:
            logger.info(f"使用 Mock 数据返回资金流向 - 代码: {code}")
            return pd.DataFrame({
                "trade_date": ["20231201", "20231130"],
                "buy_sm_vol": [1000, 1200],
                "buy_sm_amount": [10000, 12000],
                "net_mf_amount": [5000, -2000]
            })

        with SessionLocal() as db:
            # 1. 检查本地数据时效性
            stmt = select(func.max(MoneyFlow.trade_date)).where(MoneyFlow.ts_code == code)
            max_date = db.execute(stmt).scalar()
            
            fetch_start = None
            fetch_end = latest_trade_date
            
            if not max_date:
                # 无数据，默认获取最近 90 天
                fetch_start = (datetime.strptime(latest_trade_date, "%Y%m%d") - pd.Timedelta(days=90)).strftime("%Y%m%d")
                logger.info(f"本地无资金流向数据，初始化获取: {fetch_start} - {fetch_end}")
            elif max_date < latest_trade_date:
                # 数据滞后，增量更新
                fetch_start = (datetime.strptime(max_date, "%Y%m%d") + pd.Timedelta(days=1)).strftime("%Y%m%d")
                logger.info(f"本地资金流向数据滞后 (Max: {max_date} < Latest: {latest_trade_date})，更新范围: {fetch_start} - {fetch_end}")
            
            if fetch_start:
                try:
                    df = self.tushare_pro.moneyflow(ts_code=code, start_date=fetch_start, end_date=fetch_end)
                    if not df.empty:
                        for _, row in df.iterrows():
                            stmt = select(MoneyFlow).where(
                                and_(MoneyFlow.ts_code == row['ts_code'],
                                     MoneyFlow.trade_date == row['trade_date'])
                            )
                            exists = db.execute(stmt).scalars().first()

                            if not exists:
                                flow = MoneyFlow(
                                    ts_code=row['ts_code'],
                                    trade_date=row['trade_date'],
                                    buy_sm_vol=row.get('buy_sm_vol'),
                                    buy_sm_amount=row.get('buy_sm_amount'),
                                    sell_sm_vol=row.get('sell_sm_vol'),
                                    sell_sm_amount=row.get('sell_sm_amount'),
                                    buy_md_vol=row.get('buy_md_vol'),
                                    buy_md_amount=row.get('buy_md_amount'),
                                    sell_md_vol=row.get('sell_md_vol'),
                                    sell_md_amount=row.get('sell_md_amount'),
                                    buy_lg_vol=row.get('buy_lg_vol'),
                                    buy_lg_amount=row.get('buy_lg_amount'),
                                    sell_lg_vol=row.get('sell_lg_vol'),
                                    sell_lg_amount=row.get('sell_lg_amount'),
                                    buy_elg_vol=row.get('buy_elg_vol'),
                                    buy_elg_amount=row.get('buy_elg_amount'),
                                    sell_elg_vol=row.get('sell_elg_vol'),
                                    sell_elg_amount=row.get('sell_elg_amount'),
                                    net_mf_vol=row.get('net_mf_vol'),
                                    net_mf_amount=row.get('net_mf_amount')
                                )
                                db.add(flow)
                        db.commit()
                        logger.info(f"资金流向数据更新完成，新增 {len(df)} 条")
                except Exception as e:
                    logger.error(f"更新资金流向失败: {e}", exc_info=True)

            # 2. 查询返回 (最近 60 天)
            stmt = select(MoneyFlow).where(MoneyFlow.ts_code == code).order_by(
                MoneyFlow.trade_date.desc()).limit(60)
            result = db.execute(stmt)
            flows = result.scalars().all()

            if flows:
                 data = [{
                     "trade_date": f.trade_date,
                     "buy_sm_amount": f.buy_sm_amount,
                     "sell_sm_amount": f.sell_sm_amount,
                     "buy_md_amount": f.buy_md_amount,
                     "sell_md_amount": f.sell_md_amount,
                     "buy_lg_amount": f.buy_lg_amount,
                     "sell_lg_amount": f.sell_lg_amount,
                     "buy_elg_amount": f.buy_elg_amount,
                     "sell_elg_amount": f.sell_elg_amount,
                     "net_mf_amount": f.net_mf_amount
                 } for f in flows]
                 return pd.DataFrame(data)

            return pd.DataFrame()

    async def get_top_list(self, code: str, latest_trade_date: str):
        """获取龙虎榜数据"""
        return await asyncio.to_thread(self._get_top_list_sync, code, latest_trade_date)

    def _get_top_list_sync(self, code: str, latest_trade_date: str):
        logger.info(f"正在获取龙虎榜数据 - 代码: {code}, 最新交易日: {latest_trade_date}")

        if self.use_mock:
            return pd.DataFrame()

        with SessionLocal() as db:
            # 1. 检查全市场数据时效性 (TopList 是全市场数据)
            stmt = select(func.max(TopList.trade_date))
            max_date = db.execute(stmt).scalar()
            
            fetch_start = None
            fetch_end = latest_trade_date
            
            if not max_date:
                # 无数据，默认获取最近 15 天
                fetch_start = (datetime.strptime(latest_trade_date, "%Y%m%d") - pd.Timedelta(days=15)).strftime("%Y%m%d")
                logger.info(f"本地无龙虎榜数据，初始化获取: {fetch_start} - {fetch_end}")
            elif max_date < latest_trade_date:
                # 数据滞后，增量更新
                fetch_start = (datetime.strptime(max_date, "%Y%m%d") + pd.Timedelta(days=1)).strftime("%Y%m%d")
                logger.info(f"本地龙虎榜数据滞后 (Max: {max_date} < Latest: {latest_trade_date})，更新范围: {fetch_start} - {fetch_end}")
            
            if fetch_start:
                try:
                    # 获取需要更新的日期列表
                    dates_df = self.tushare_pro.trade_cal(exchange='', start_date=fetch_start, end_date=fetch_end, is_open='1')
                    if not dates_df.empty:
                        dates = dates_df['cal_date'].tolist()
                        for date in dates:
                            logger.info(f"获取全市场龙虎榜数据 - 日期: {date}")
                            try:
                                df = self.tushare_pro.top_list(trade_date=date)
                                if not df.empty:
                                    df = df.astype(object).where(pd.notnull(df), None)
                                    df = df.drop_duplicates(subset=['ts_code', 'trade_date', 'reason'])
                                    
                                    records = []
                                    for _, row in df.iterrows():
                                        records.append({
                                            "ts_code": row['ts_code'],
                                            "trade_date": row['trade_date'],
                                            "name": row.get('name'),
                                            "close": row.get('close'),
                                            "pct_change": row.get('pct_change'),
                                            "turnover_rate": row.get('turnover_rate'),
                                            "amount": row.get('amount'),
                                            "l_sell": row.get('l_sell'),
                                            "l_buy": row.get('l_buy'),
                                            "l_amount": row.get('l_amount'),
                                            "net_amount": row.get('net_amount'),
                                            "net_rate": row.get('net_rate'),
                                            "amount_rate": row.get('amount_rate'),
                                            "reason": row.get('reason')
                                        })
                                    
                                    if records:
                                        # 使用 INSERT IGNORE
                                        stmt = mysql_insert(TopList).values(records).prefix_with('IGNORE')
                                        db.execute(stmt)
                                        db.commit()
                            except Exception as e:
                                logger.warning(f"获取某日龙虎榜数据失败: {date}, {e}")
                except Exception as e:
                    logger.error(f"更新龙虎榜数据失败: {e}", exc_info=True)

            # 2. 查询返回
            stmt = select(TopList).where(TopList.ts_code == code).order_by(
                TopList.trade_date.desc()).limit(10)
            result = db.execute(stmt)
            tops = result.scalars().all()

            data = [{
                 "trade_date": t.trade_date,
                 "name": t.name,
                 "reason": t.reason,
                 "net_amount": t.net_amount,
                 "l_buy": t.l_buy,
                 "l_sell": t.l_sell
             } for t in tops]
            return pd.DataFrame(data)

    async def get_limit_list(self, code: str, latest_trade_date: str):
        """获取每日涨跌停统计 (连板/炸板)"""
        return await asyncio.to_thread(self._get_limit_list_sync, code, latest_trade_date)

    def _get_limit_list_sync(self, code: str, latest_trade_date: str):
        logger.info(f"正在获取涨跌停数据 - 代码: {code}")

        if self.use_mock:
            logger.info(f"使用 Mock 数据返回涨跌停数据 - 代码: {code}")
            return pd.DataFrame({
                "trade_date": ["20231201", "20231130"],
                "industry": ["白酒", "白酒"],
                "name": ["贵州茅台", "贵州茅台"],
                "close": [1700.0, 1680.0],
                "pct_chg": [10.0, 9.5],
                "open_times": [0, 1],
                "up_stat": ["1/1", "2/2"],
                "limit_times": [1, 2]
            })

        with SessionLocal() as db:
            from models import LimitList
            
            # 直接获取最近 60 天的数据
            today = datetime.now()
            start_date = (today - pd.Timedelta(days=60)).strftime("%Y%m%d")
            end_date = today.strftime("%Y%m%d")
            
            logger.info(f"强制刷新涨跌停数据: {start_date} - {end_date}")

            try:
                # limit_list_d 接口支持按股票代码查询
                # 不指定 fields 以获取所有字段
                df = self.tushare_pro.limit_list_d(
                    ts_code=code, 
                    start_date=start_date, 
                    end_date=end_date
                )

                if not df.empty:
                    # 去重
                    df = df.drop_duplicates(subset=['ts_code', 'trade_date'])
                    df = df.astype(object).where(pd.notnull(df), None)
                    
                    # 准备返回的数据列表
                    data_list = []
                    records_to_insert = []
                    
                    for _, row in df.iterrows():
                        # 收集数据用于返回 (包含所有字段)
                        item_data = {
                            "trade_date": row['trade_date'],
                            "ts_code": row['ts_code'],
                            "industry": row.get('industry'),
                            "name": row.get('name'),
                            "close": row.get('close'),
                            "pct_chg": row.get('pct_chg'),
                            "amount": row.get('amount'),
                            "limit_amount": row.get('limit_amount'),
                            "float_mv": row.get('float_mv'),
                            "total_mv": row.get('total_mv'),
                            "turnover_ratio": row.get('turnover_ratio'),
                            "fd_amount": row.get('fd_amount'),
                            "first_time": row.get('first_time'),
                            "last_time": row.get('last_time'),
                            "open_times": row.get('open_times'),
                            "up_stat": row.get('up_stat'),
                            "limit_times": row.get('limit_times'),
                            "limit": row.get('limit')
                        }
                        data_list.append(item_data)

                        records_to_insert.append(item_data)

                    # 删除该股票的历史数据
                    db.execute(delete(LimitList).where(LimitList.ts_code == code))
                    
                    # 批量插入新数据
                    if records_to_insert:
                        db.bulk_insert_mappings(LimitList, records_to_insert)
                        
                    db.commit()
                    logger.info(f"Tushare 涨跌停数据更新成功 (Delete & Insert) - 条数: {len(df)}")
                    
                    # 直接返回 Tushare 获取的数据
                    return pd.DataFrame(data_list)
                else:
                    logger.info(f"该时间段无涨跌停数据: {start_date} - {end_date}")
                    
            except Exception as e:
                logger.error(f"获取涨跌停数据失败 (Tushare): {e}", exc_info=True)

            return pd.DataFrame()

    async def get_daily_basic(self, code: str, latest_trade_date: str):
        """获取每日指标 (PE/PB/PS/市值等)"""
        return await asyncio.to_thread(self._get_daily_basic_sync, code, latest_trade_date)

    def _get_daily_basic_sync(self, code: str, latest_trade_date: str):
        logger.info(f"正在获取每日指标数据 - 代码: {code}, 最新交易日: {latest_trade_date}")

        if self.use_mock:
            return pd.DataFrame()

        with SessionLocal() as db:
            # 1. 检查本地数据时效性
            stmt = select(func.max(DailyBasic.trade_date)).where(DailyBasic.ts_code == code)
            max_date = db.execute(stmt).scalar()
            
            fetch_start = None
            fetch_end = latest_trade_date
            
            if not max_date:
                # 无数据，默认获取最近 1 年
                fetch_start = (datetime.strptime(latest_trade_date, "%Y%m%d") - pd.Timedelta(days=365)).strftime("%Y%m%d")
                logger.info(f"本地无每日指标数据，初始化获取: {fetch_start} - {fetch_end}")
            elif max_date < latest_trade_date:
                # 数据滞后，增量更新
                fetch_start = (datetime.strptime(max_date, "%Y%m%d") + pd.Timedelta(days=1)).strftime("%Y%m%d")
                logger.info(f"本地每日指标数据滞后 (Max: {max_date} < Latest: {latest_trade_date})，更新范围: {fetch_start} - {fetch_end}")
            
            if fetch_start:
                try:
                    df = self.tushare_pro.daily_basic(
                        ts_code=code, 
                        start_date=fetch_start, 
                        end_date=fetch_end,
                        fields='ts_code,trade_date,close,turnover_rate,turnover_rate_f,volume_ratio,pe,pe_ttm,pb,ps,ps_ttm,dv_ratio,dv_ttm,total_share,float_share,free_share,total_mv,circ_mv'
                    )
                    
                    if not df.empty:
                        # Replace NaN with None
                        df = df.astype(object).where(pd.notnull(df), None)
                        
                        records = []
                        for _, row in df.iterrows():
                            records.append({
                                "ts_code": row['ts_code'],
                                "trade_date": row['trade_date'],
                                "close": row.get('close'),
                                "turnover_rate": row.get('turnover_rate'),
                                "turnover_rate_f": row.get('turnover_rate_f'),
                                "volume_ratio": row.get('volume_ratio'),
                                "pe": row.get('pe'),
                                "pe_ttm": row.get('pe_ttm'),
                                "pb": row.get('pb'),
                                "ps": row.get('ps'),
                                "ps_ttm": row.get('ps_ttm'),
                                "dv_ratio": row.get('dv_ratio'),
                                "dv_ttm": row.get('dv_ttm'),
                                "total_share": row.get('total_share'),
                                "float_share": row.get('float_share'),
                                "free_share": row.get('free_share'),
                                "total_mv": row.get('total_mv'),
                                "circ_mv": row.get('circ_mv')
                            })
                        
                        if records:
                            stmt = mysql_insert(DailyBasic).values(records).prefix_with('IGNORE')
                            db.execute(stmt)
                            db.commit()
                            logger.info(f"每日指标数据更新完成，新增 {len(records)} 条")
                except Exception as e:
                    logger.error(f"更新每日指标数据失败: {e}", exc_info=True)

            # 2. 查询返回 (最近 1 条)
            stmt = select(DailyBasic).where(DailyBasic.ts_code == code).order_by(
                DailyBasic.trade_date.desc()).limit(1)
            result = db.execute(stmt)
            basic = result.scalars().first()

            if basic:
                 return pd.DataFrame([{
                     "ts_code": basic.ts_code,
                     "trade_date": basic.trade_date,
                     "close": basic.close,
                     "turnover_rate": basic.turnover_rate,
                     "turnover_rate_f": basic.turnover_rate_f,
                     "volume_ratio": basic.volume_ratio,
                     "pe": basic.pe,
                     "pe_ttm": basic.pe_ttm,
                     "pb": basic.pb,
                     "ps": basic.ps,
                     "ps_ttm": basic.ps_ttm,
                     "dv_ratio": basic.dv_ratio,
                     "dv_ttm": basic.dv_ttm,
                     "total_share": basic.total_share,
                     "float_share": basic.float_share,
                     "free_share": basic.free_share,
                     "total_mv": basic.total_mv,
                     "circ_mv": basic.circ_mv
                 }])

            return pd.DataFrame()

    async def get_daily_basic_history(self, code: str):
        """获取历史每日指标 (用于计算估值分位)"""
        return await asyncio.to_thread(self._get_daily_basic_history_sync, code)

    def _get_daily_basic_history_sync(self, code: str):
        logger.info(f"正在获取历史估值数据 (15年) - 代码: {code}")

        if self.use_mock:
            return pd.DataFrame()

        with SessionLocal() as db:
            # 1. 确定时间范围
            end_date = datetime.now().strftime("%Y%m%d")
            start_date = (datetime.now() - pd.Timedelta(days=365*15)).strftime("%Y%m%d")
            
            # 2. 检查本地数据最新日期
            stmt = select(func.max(DailyBasic.trade_date)).where(DailyBasic.ts_code == code)
            max_date = db.execute(stmt).scalar()
            
            yesterday = (datetime.now() - pd.Timedelta(days=1)).strftime("%Y%m%d")
            
            need_update = False
            if not max_date:
                logger.info(f"本地无历史估值数据，需全量获取")
                need_update = True
            elif max_date < yesterday:
                logger.info(f"本地数据非最新 (Max: {max_date}, Yesterday: {yesterday})，需更新")
                need_update = True
            else:
                logger.info(f"本地数据已是最新 (Max: {max_date})")
                
            if need_update:
                logger.info(f"开始从 Tushare 同步历史估值数据 (15年一次性获取)...")
                try:
                    # 一次性获取 15 年数据
                    df = self.tushare_pro.daily_basic(
                        ts_code=code, 
                        start_date=start_date, 
                        end_date=end_date,
                        fields='ts_code,trade_date,close,turnover_rate,turnover_rate_f,volume_ratio,pe,pe_ttm,pb,ps,ps_ttm,dv_ratio,dv_ttm,total_share,float_share,free_share,total_mv,circ_mv'
                    )
                    
                    if not df.empty:
                        # 去重
                        df = df.drop_duplicates(subset=['ts_code', 'trade_date'])
                        
                        # Replace NaN with None for MySQL
                        df = df.astype(object).where(pd.notnull(df), None)
                        
                        records = []
                        for _, row in df.iterrows():
                            records.append({
                                "ts_code": row['ts_code'],
                                "trade_date": row['trade_date'],
                                "close": row.get('close'),
                                "turnover_rate": row.get('turnover_rate'),
                                "turnover_rate_f": row.get('turnover_rate_f'),
                                "volume_ratio": row.get('volume_ratio'),
                                "pe": row.get('pe'),
                                "pe_ttm": row.get('pe_ttm'),
                                "pb": row.get('pb'),
                                "ps": row.get('ps'),
                                "ps_ttm": row.get('ps_ttm'),
                                "dv_ratio": row.get('dv_ratio'),
                                "dv_ttm": row.get('dv_ttm'),
                                "total_share": row.get('total_share'),
                                "float_share": row.get('float_share'),
                                "free_share": row.get('free_share'),
                                "total_mv": row.get('total_mv'),
                                "circ_mv": row.get('circ_mv')
                            })
                        
                        # 使用 INSERT IGNORE
                        if records:
                            stmt = mysql_insert(DailyBasic).values(records).prefix_with('IGNORE')
                            db.execute(stmt)
                            db.commit()
                            logger.info(f"历史估值数据入库成功，新增 {len(records)} 条 (含忽略重复)")
                    else:
                        logger.info("Tushare 未返回数据")
                        
                except Exception as e:
                    logger.error(f"同步历史估值数据失败: {e}", exc_info=True)

            # 3. 查库返回
            stmt = select(DailyBasic.trade_date, DailyBasic.pe_ttm, DailyBasic.pb).where(
                and_(DailyBasic.ts_code == code,
                     DailyBasic.trade_date >= start_date)
            ).order_by(DailyBasic.trade_date.asc())
            result = db.execute(stmt)
            rows = result.all()
            return pd.DataFrame(rows, columns=['trade_date', 'pe_ttm', 'pb'])

    async def get_fina_indicator(self, code: str):
        """获取财务指标数据 (存货周转天数等)"""
        return await asyncio.to_thread(self._get_fina_indicator_sync, code)

    def _get_fina_indicator_sync(self, code: str):
        logger.info(f"正在获取财务指标数据 - 代码: {code}")

        if self.use_mock:
            return pd.DataFrame()

        with SessionLocal() as db:
            # 1. 检查本地数据时效性
            stmt = select(func.max(FinaIndicator.end_date)).where(FinaIndicator.ts_code == code)
            max_date = db.execute(stmt).scalar()
            
            fetch_start = None
            today = datetime.now().strftime("%Y%m%d")
            
            if not max_date:
                # 无数据，默认获取最近 5 年
                fetch_start = (datetime.now() - pd.Timedelta(days=365*5)).strftime("%Y%m%d")
                logger.info(f"本地无财务指标数据，初始化获取: {fetch_start} - {today}")
            else:
                # 检查是否过期 (超过 90 天)
                try:
                    max_date_dt = datetime.strptime(max_date, "%Y%m%d")
                    days_diff = (datetime.now() - max_date_dt).days
                    if days_diff > 90:
                        fetch_start = max_date
                        logger.info(f"本地财务指标数据可能过时 (Latest: {max_date}, Diff: {days_diff} days)，尝试更新: {fetch_start} - {today}")
                except ValueError:
                    logger.error(f"日期格式错误: {max_date}")

            if fetch_start:
                try:
                    df = self.tushare_pro.fina_indicator(
                        ts_code=code, 
                        start_date=fetch_start, 
                        end_date=today,
                        fields='ts_code,end_date,invturn_days,arturn_days,roe,grossprofit_margin,netprofit_margin,debt_to_assets'
                    )
                    
                    if not df.empty:
                        # Replace NaN with None
                        df = df.astype(object).where(pd.notnull(df), None)
                        
                        records = []
                        for _, row in df.iterrows():
                            records.append({
                                "ts_code": row['ts_code'],
                                "end_date": row['end_date'],
                                "inv_turn_days": row.get('invturn_days'),
                                "ar_turn_days": row.get('arturn_days'),
                                "roe": row.get('roe'),
                                "gross_margin": row.get('grossprofit_margin'),
                                "netprofit_margin": row.get('netprofit_margin'),
                                "debt_to_assets": row.get('debt_to_assets')
                            })
                        
                        # 使用 INSERT IGNORE
                        if records:
                            stmt = mysql_insert(FinaIndicator).values(records).prefix_with('IGNORE')
                            db.execute(stmt)
                            db.commit()
                            logger.info(f"财务指标数据入库成功，新增 {len(records)} 条")
                except Exception as e:
                    logger.error(f"获取财务指标数据失败: {e}", exc_info=True)

            # 2. 查询返回
            stmt = select(FinaIndicator).where(
                FinaIndicator.ts_code == code
            ).order_by(desc(FinaIndicator.end_date)).limit(5)
            result = db.execute(stmt)
            rows = result.scalars().all()
            
            if rows:
                data = []
                for row in rows:
                    data.append({
                        "ts_code": row.ts_code,
                        "end_date": row.end_date,
                        "inv_turn_days": row.inv_turn_days,
                        "ar_turn_days": row.ar_turn_days,
                        "roe": row.roe,
                        "gross_margin": row.gross_margin,
                        "netprofit_margin": row.netprofit_margin,
                        "debt_to_assets": row.debt_to_assets
                    })
                return pd.DataFrame(data)

            return pd.DataFrame()

    async def get_yield_curve(self, latest_trade_date: str):
        """获取国债收益率曲线 (10年期)"""
        return await asyncio.to_thread(self._get_yield_curve_sync, latest_trade_date)

    def _get_yield_curve_sync(self, latest_trade_date: str):
        logger.info(f"正在获取国债收益率数据 (10年期), 最新交易日: {latest_trade_date}")

        if self.use_mock:
            return 2.3  # Mock value

        with SessionLocal() as db:
            # 1. 检查本地数据时效性
            stmt = select(func.max(YieldCurve.trade_date)).where(YieldCurve.ts_code == '10y')
            max_date = db.execute(stmt).scalar()
            
            fetch_start = None
            fetch_end = latest_trade_date
            
            if not max_date:
                # 无数据，默认获取最近 10 天
                fetch_start = (datetime.strptime(latest_trade_date, "%Y%m%d") - pd.Timedelta(days=10)).strftime("%Y%m%d")
                logger.info(f"本地无国债收益率数据，初始化获取: {fetch_start} - {fetch_end}")
            elif max_date < latest_trade_date:
                # 数据滞后，增量更新
                fetch_start = (datetime.strptime(max_date, "%Y%m%d") + pd.Timedelta(days=1)).strftime("%Y%m%d")
                logger.info(f"本地国债收益率数据滞后 (Max: {max_date} < Latest: {latest_trade_date})，更新范围: {fetch_start} - {fetch_end}")
            
            if fetch_start:
                try:
                    # curve_type='0' (中债国债收益率曲线)
                    df = self.tushare_pro.yc_cb(curve_type='0', start_date=fetch_start, end_date=fetch_end)
                    
                    if not df.empty:
                        # 筛选 10年期
                        # df columns: trade_date, curve_type, yield, period ...
                        # period might be 10.0 or '10.0'
                        df_10y = df[df['curve_term'].astype(float) == 10.0].sort_values('trade_date', ascending=True)
                        
                        if not df_10y.empty:
                            records = []
                            for _, row in df_10y.iterrows():
                                records.append({
                                    "ts_code": '10y',
                                    "trade_date": row['trade_date'],
                                    "yield_rate": row['yield']
                                })
                            
                            if records:
                                stmt = mysql_insert(YieldCurve).values(records).prefix_with('IGNORE')
                                db.execute(stmt)
                                db.commit()
                                logger.info(f"国债收益率数据更新完成，新增 {len(records)} 条")
                except Exception as e:
                    logger.error(f"更新国债收益率失败: {e}", exc_info=True)

            # 2. 查询返回 (最近 1 条)
            stmt = select(YieldCurve).where(YieldCurve.ts_code == '10y').order_by(
                YieldCurve.trade_date.desc()).limit(1)
            result = db.execute(stmt)
            curve = result.scalars().first()

            if curve:
                return curve.yield_rate
            
            return None
