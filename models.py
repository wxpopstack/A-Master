from sqlalchemy import Column, String, Float, Date, Integer, Text, BigInteger, UniqueConstraint
from database import Base

class StockBasic(Base):
    __tablename__ = "stock_basic"

    ts_code = Column(String(20), primary_key=True, index=True, comment="TS代码")
    symbol = Column(String(20), comment="股票代码")
    name = Column(String(50), comment="股票名称")
    area = Column(String(50), comment="地域")
    industry = Column(String(50), comment="所属行业")
    market = Column(String(50), comment="市场类型")
    list_date = Column(String(20), comment="上市日期")

class DailyPrice(Base):
    __tablename__ = "daily_price"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ts_code = Column(String(20), index=True, comment="股票代码")
    trade_date = Column(String(20), index=True, comment="交易日期")
    open = Column(Float, comment="开盘价")
    high = Column(Float, comment="最高价")
    low = Column(Float, comment="最低价")
    close = Column(Float, comment="收盘价")
    pre_close = Column(Float, comment="昨收价")
    change = Column(Float, comment="涨跌额")
    pct_chg = Column(Float, comment="涨跌幅")
    vol = Column(Float, comment="成交量")
    amount = Column(Float, comment="成交额")
    ma5 = Column(Float, comment="5日均线")
    ma10 = Column(Float, comment="10日均线")
    ma20 = Column(Float, comment="20日均线")
    ma60 = Column(Float, comment="60日均线")
    macd_dif = Column(Float, comment="MACD DIF")
    macd_dea = Column(Float, comment="MACD DEA")
    macd = Column(Float, comment="MACD")
    kdj_k = Column(Float, comment="KDJ K")
    kdj_d = Column(Float, comment="KDJ D")
    kdj_j = Column(Float, comment="KDJ J")
    rsi_6 = Column(Float, comment="RSI 6")

    __table_args__ = (
        UniqueConstraint('ts_code', 'trade_date', name='uix_code_date'),
    )

class IncomeSheet(Base):
    __tablename__ = "income_sheet"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    ts_code = Column(String(20), index=True, comment="TS代码")
    end_date = Column(String(20), index=True, comment="报告期")
    basic_eps = Column(Float, comment="基本每股收益")
    total_revenue = Column(Float, comment="营业总收入")
    oper_cost = Column(Float, comment="营业成本")
    n_income = Column(Float, comment="净利润")
    n_income_attr_p = Column(Float, comment="归母净利润")
    rd_exp = Column(Float, comment="研发费用")
    int_exp = Column(Float, comment="利息费用")
    assets_impair_loss = Column(Float, comment="资产减值损失")
    invest_income = Column(Float, comment="投资收益")
    operate_profit = Column(Float, comment="营业利润")
    
    # 同比增长率 (预计算字段，可选)
    revenue_yoy = Column(Float, nullable=True, comment="营收同比增长率(%)")
    net_profit_yoy = Column(Float, nullable=True, comment="净利同比增长率(%)")

    __table_args__ = (
        UniqueConstraint('ts_code', 'end_date', name='uix_income_code_date'),
    )

class TopHolders(Base):
    __tablename__ = "top_holders"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ts_code = Column(String(20), index=True, comment="TS代码")
    ann_date = Column(String(20), index=True, comment="公告日期")
    end_date = Column(String(20), index=True, comment="报告期")
    holder_name = Column(String(100), comment="股东名称")
    hold_amount = Column(Float, comment="持有数量")
    hold_ratio = Column(Float, comment="持有比例")
    
    __table_args__ = (
        UniqueConstraint('ts_code', 'end_date', 'holder_name', name='uix_holder_code_date_name'),
    )

class CashFlow(Base):
    __tablename__ = "cashflow"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ts_code = Column(String(20), index=True, comment="TS代码")
    end_date = Column(String(20), index=True, comment="报告期")
    net_profit = Column(Float, comment="净利润")
    n_cashflow_act = Column(Float, comment="经营活动产生的现金流量净额")
    n_cashflow_inv_act = Column(Float, comment="投资活动产生的现金流量净额")
    n_cashflow_fina_act = Column(Float, comment="筹资活动产生的现金流量净额")
    c_pay_acq_const_fiolta = Column(Float, comment="购建固定资产、无形资产和其他长期资产支付的现金")
    c_cash_equ_end_period = Column(Float, comment="期末现金及现金等价物余额")

    __table_args__ = (
        UniqueConstraint('ts_code', 'end_date', name='uix_cashflow_code_date'),
    )

class BalanceSheet(Base):
    __tablename__ = "balancesheet"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ts_code = Column(String(20), index=True, comment="TS代码")
    end_date = Column(String(20), index=True, comment="报告期")
    total_assets = Column(Float, comment="资产总计")
    total_liab = Column(Float, comment="负债合计")
    total_cur_assets = Column(Float, comment="流动资产合计")
    total_cur_liab = Column(Float, comment="流动负债合计")
    notes_receiv = Column(Float, comment="应收票据")
    accounts_receiv = Column(Float, comment="应收账款")
    oth_receiv = Column(Float, comment="其他应收款")
    prepayment = Column(Float, comment="预付款项")
    div_receiv = Column(Float, comment="应收股利")
    int_receiv = Column(Float, comment="应收利息")
    inventory = Column(Float, comment="存货")
    contract_liab = Column(Float, comment="合同负债")
    cip = Column(Float, comment="在建工程")
    short_loan = Column(Float, comment="短期借款")
    long_loan = Column(Float, comment="长期借款")
    total_hldr_eqy_exc_min_int = Column(Float, comment="股东权益合计(不含少数股东权益)")
    total_hldr_eqy_inc_min_int = Column(Float, comment="股东权益合计(含少数股东权益)")
    money_cap = Column(Float, comment="货币资金")
    
    # 关键比率字段 (可选，或者在分析时计算)
    # 资产负债率 = total_liab / total_assets

    __table_args__ = (
        UniqueConstraint('ts_code', 'end_date', name='uix_balance_code_date'),
    )

class MoneyFlow(Base):
    __tablename__ = "moneyflow"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ts_code = Column(String(20), index=True, comment="TS代码")
    trade_date = Column(String(20), index=True, comment="交易日期")
    buy_sm_vol = Column(Integer, comment="小单买入量")
    buy_sm_amount = Column(Float, comment="小单买入金额")
    sell_sm_vol = Column(Integer, comment="小单卖出量")
    sell_sm_amount = Column(Float, comment="小单卖出金额")
    buy_md_vol = Column(Integer, comment="中单买入量")
    buy_md_amount = Column(Float, comment="中单买入金额")
    sell_md_vol = Column(Integer, comment="中单卖出量")
    sell_md_amount = Column(Float, comment="中单卖出金额")
    buy_lg_vol = Column(Integer, comment="大单买入量")
    buy_lg_amount = Column(Float, comment="大单买入金额")
    sell_lg_vol = Column(Integer, comment="大单卖出量")
    sell_lg_amount = Column(Float, comment="大单卖出金额")
    buy_elg_vol = Column(Integer, comment="特大单买入量")
    buy_elg_amount = Column(Float, comment="特大单买入金额")
    sell_elg_vol = Column(Integer, comment="特大单卖出量")
    sell_elg_amount = Column(Float, comment="特大单卖出金额")
    net_mf_vol = Column(Integer, comment="净流入量")
    net_mf_amount = Column(Float, comment="净流入额")

    __table_args__ = (
        UniqueConstraint('ts_code', 'trade_date', name='uix_moneyflow_code_date'),
    )

class TopList(Base):
    __tablename__ = "top_list"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ts_code = Column(String(20), index=True, comment="TS代码")
    trade_date = Column(String(20), index=True, comment="交易日期")
    name = Column(String(50), comment="名称")
    close = Column(Float, comment="收盘价")
    pct_change = Column(Float, comment="涨跌幅")
    turnover_rate = Column(Float, comment="换手率")
    amount = Column(Float, comment="成交额")
    l_sell = Column(Float, comment="龙虎榜卖出额")
    l_buy = Column(Float, comment="龙虎榜买入额")
    l_amount = Column(Float, comment="龙虎榜成交额")
    net_amount = Column(Float, comment="龙虎榜净买入额")
    net_rate = Column(Float, comment="龙虎榜净买入额占比")
    amount_rate = Column(Float, comment="龙虎榜成交额占比")
    reason = Column(String(500), comment="上榜理由")

    __table_args__ = (
        UniqueConstraint('ts_code', 'trade_date', 'reason', name='uix_toplist_code_date_reason'),
    )

class LimitList(Base):
    __tablename__ = "limit_list"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ts_code = Column(String(20), index=True, comment="TS代码")
    trade_date = Column(String(20), index=True, comment="交易日期")
    industry = Column(String(50), comment="所属行业")
    name = Column(String(50), comment="股票名称")
    close = Column(Float, comment="收盘价")
    pct_chg = Column(Float, comment="涨跌幅")
    amount = Column(Float, comment="成交额")
    limit_amount = Column(Float, comment="板上成交金额")
    float_mv = Column(Float, comment="流通市值")
    total_mv = Column(Float, comment="总市值")
    turnover_ratio = Column(Float, comment="换手率")
    fd_amount = Column(Float, comment="封单金额")
    first_time = Column(String(20), comment="首次封板时间")
    last_time = Column(String(20), comment="最后封板时间")
    open_times = Column(Integer, comment="炸板次数(跌停为开板次数)")
    up_stat = Column(String(20), comment="涨停统计(N/T=T天有N次涨停)")
    limit_times = Column(Integer, comment="连板数")
    limit = Column(String(10), comment="涨跌停状态(D跌停U涨停Z炸板)")

    __table_args__ = (
        UniqueConstraint('ts_code', 'trade_date', name='uix_limitlist_code_date'),
    )


class DailyBasic(Base):
    __tablename__ = "daily_basic"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ts_code = Column(String(20), index=True, comment="TS代码")
    trade_date = Column(String(20), index=True, comment="交易日期")
    close = Column(Float, comment="当日收盘价")
    turnover_rate = Column(Float, comment="换手率")
    turnover_rate_f = Column(Float, comment="换手率(自由流通股)")
    volume_ratio = Column(Float, comment="量比")
    pe = Column(Float, comment="市盈率(总市值/净利润)")
    pe_ttm = Column(Float, comment="市盈率(TTM)")
    pb = Column(Float, comment="市净率")
    ps = Column(Float, comment="市销率")
    ps_ttm = Column(Float, comment="市销率(TTM)")
    dv_ratio = Column(Float, comment="股息率(%)")
    dv_ttm = Column(Float, comment="股息率(TTM)(%)")
    total_share = Column(Float, comment="总股本")
    float_share = Column(Float, comment="流通股本")
    free_share = Column(Float, comment="自由流通股本")
    total_mv = Column(Float, comment="总市值")
    circ_mv = Column(Float, comment="流通市值")

    __table_args__ = (
        UniqueConstraint('ts_code', 'trade_date', name='uix_dailybasic_code_date'),
    )

class FinaIndicator(Base):
    __tablename__ = "fina_indicator"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ts_code = Column(String(20), index=True, comment="TS代码")
    end_date = Column(String(20), index=True, comment="报告期")
    inv_turn_days = Column(Float, comment="存货周转天数")
    ar_turn_days = Column(Float, comment="应收账款周转天数")
    roe = Column(Float, comment="净资产收益率")
    gross_margin = Column(Float, comment="毛利率")
    netprofit_margin = Column(Float, comment="销售净利率")
    debt_to_assets = Column(Float, comment="资产负债率")
    
    __table_args__ = (
        UniqueConstraint('ts_code', 'end_date', name='uix_fina_indicator_code_date'),
    )

class YieldCurve(Base):
    __tablename__ = "yield_curve"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ts_code = Column(String(20), index=True, comment="TS代码") # e.g. '10y'
    trade_date = Column(String(20), index=True, comment="交易日期")
    yield_rate = Column(Float, comment="收益率(%)")

    __table_args__ = (
        UniqueConstraint('ts_code', 'trade_date', name='uix_yield_curve_code_date'),
    )

class TradeCal(Base):
    __tablename__ = "trade_cal"

    id = Column(Integer, primary_key=True, autoincrement=True)
    exchange = Column(String(10), comment="交易所 SSE上交所 SZSE深交所")
    cal_date = Column(String(20), index=True, comment="日历日期")
    is_open = Column(Integer, comment="是否交易 0休市 1交易")
    pretrade_date = Column(String(20), comment="上一个交易日")

    __table_args__ = (
        UniqueConstraint('exchange', 'cal_date', name='uix_trade_cal_exchange_date'),
    )

class StockHolderNumber(Base):
    __tablename__ = "stock_holder_number"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ts_code = Column(String(20), index=True, comment="TS代码")
    ann_date = Column(String(20), comment="公告日期")
    end_date = Column(String(20), index=True, comment="截止日期")
    holder_num = Column(Integer, comment="股东户数")
    holder_num_change = Column(Integer, comment="户数变动")
    holder_num_change_pct = Column(Float, comment="户数变动比例")

    __table_args__ = (
        UniqueConstraint('ts_code', 'end_date', name='uix_holder_num_code_date'),
    )
