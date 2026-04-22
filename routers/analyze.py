from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
import asyncio
import time
from sqlalchemy.orm import Session
from database import get_db
from services.analyzer import StockAnalyzer
from services.data_provider import DataProvider
from logger_config import get_logger

# 获取当前模块的 logger
logger = get_logger(__name__)

router = APIRouter()

class AnalyzeRequest(BaseModel):
    stock_code: str
    stock_name: str = None

@router.get("/stocks")
async def get_all_stocks():
    """获取所有股票列表"""
    data_provider = DataProvider()
    stocks = await data_provider.get_all_stocks_basic()
    return {"stocks": stocks}

from fastapi.responses import StreamingResponse
import json

@router.post("/analyze")
async def analyze_stock(request: AnalyzeRequest):
    """股票分析接口 - 执行完整的多维度分析 (流式响应)"""
    code = request.stock_code
    start_time = time.time()
    
    logger.info("=" * 80)
    logger.info(f"收到股票分析请求(流式) - 股票代码: {code}, 股票名称: {request.stock_name}")
    logger.info("=" * 80)
    
    async def event_generator():
        try:
            # 创建分析器和数据提供者
            analyzer = StockAnalyzer()
            data_provider = DataProvider()
            
            # 获取最新交易日期
            latest_trade_date = await data_provider.get_latest_trade_date()
            
            # 获取基础信息
            basic_info_df = await data_provider.get_stock_basic(code)
            stock_name = request.stock_name or code
            basic_info_dict = {}
            if not basic_info_df.empty:
                basic_info_dict = basic_info_df.iloc[0].to_dict()
                stock_name = basic_info_dict.get('name', stock_name)
            
            price_df = await data_provider.get_daily_price(code, latest_trade_date)
            
            current_price = 0.0
            if price_df is not None and not price_df.empty:
                # 获取最新收盘价 (DataFrame)
                current_price = float(price_df['close'].iloc[-1])
            
            # 发送基础信息事件
            yield json.dumps({
                "type": "meta",
                "data": {
                    "code": code,
                    "name": stock_name,
                    "price": current_price
                }
            }) + "\n"
            
            # 定义一个辅助函数来处理单个流式任务
            async def process_stream_task(task_name, stream_coroutine, queue):
                full_content = []
                try:
                    async for chunk in stream_coroutine:
                        if chunk:
                            full_content.append(chunk)
                            await queue.put({
                                "type": task_name,
                                "content": chunk
                            })
                except Exception as e:
                    logger.error(f"任务 {task_name} 失败: {e}")
                    await queue.put({
                        "type": "error",
                        "task": task_name,
                        "message": str(e)
                    })
                return "".join(full_content)

            # 创建队列和任务
            queue = asyncio.Queue()
            
            # 启动 4 个并行任务
            tasks = [
                process_stream_task("fundamental", analyzer.analyze_fundamental_stream(code, latest_trade_date), queue),
                process_stream_task("technical", analyzer.analyze_technical_stream(code, latest_trade_date), queue),
                process_stream_task("funds", analyzer.analyze_funds_stream(code, latest_trade_date), queue),
                process_stream_task("news", analyzer.analyze_news_stream(code, latest_trade_date), queue)
            ]
            
            # 使用 asyncio.gather 并发运行，但我们需要在它们运行时不断从 queue 读取
            # 所以我们不能简单 await gather，而是要启动它们作为后台任务
            
            # 创建后台任务
            background_tasks = [asyncio.create_task(t) for t in tasks]
            
            # 追踪完成的任务数
            completed_count = 0
            total_tasks = len(tasks)
            
            # 收集完整结果用于汇总
            results = {}
            task_names = ["fundamental", "technical", "funds", "news"]
            
            while completed_count < total_tasks:
                # 等待队列消息或任务完成
                # 这里有个技巧：如果队列空了，但任务还没完，我们需要等待
                # 如果所有任务都完了，队列也空了，就退出
                
                # 优先消耗队列
                while not queue.empty():
                    item = await queue.get()
                    yield json.dumps(item) + "\n"
                
                # 检查任务状态
                done_tasks = [t for t in background_tasks if t.done()]
                if len(done_tasks) > completed_count:
                    # 有新任务完成了
                    # 获取结果并保存
                    for i, task in enumerate(background_tasks):
                        if task.done() and task_names[i] not in results:
                            try:
                                results[task_names[i]] = task.result()
                            except Exception as e:
                                results[task_names[i]] = f"Error: {str(e)}"
                    completed_count = len(done_tasks)
                
                if completed_count == total_tasks and queue.empty():
                    break
                    
                # 稍微 sleep 避免死循环占用 CPU (虽然 queue.get 会阻塞，但我们用了 while not empty)
                # 实际上应该用 asyncio.wait 等待 queue.get 和 tasks 完成
                # 但为了简单，我们可以用一个小超时的 queue.get
                try:
                    item = await asyncio.wait_for(queue.get(), timeout=0.1)
                    yield json.dumps(item) + "\n"
                except asyncio.TimeoutError:
                    continue
            
            # 确保队列清空
            while not queue.empty():
                item = await queue.get()
                yield json.dumps(item) + "\n"

            logger.info("4 个分析任务全部完成，开始汇总")
            
            # 开始汇总任务
            async for chunk in analyzer.summarize_stream(code, results):
                yield json.dumps({
                    "type": "conclusion",
                    "content": chunk
                }) + "\n"
                
            logger.info("汇总任务完成")
            
            # 发送结束信号
            yield json.dumps({"type": "done"}) + "\n"
            
        except Exception as e:
            logger.error(f"流式分析过程中发生错误: {e}", exc_info=True)
            yield json.dumps({"type": "error", "message": str(e)}) + "\n"

    return StreamingResponse(event_generator(), media_type="application/x-ndjson")
