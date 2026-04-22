# A-Master 智能诊股系统

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-latest-green.svg)](https://fastapi.tiangolo.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**A-Master** 是一款基于大语言模型 (LLM) 的新一代智能证券分析系统。它旨在通过 AI 技术模拟人类高级分析师的思维链路，为用户提供实时、深度且客观的 A 股投资诊断报告。

系统整合了**金融数据处理能力**与**生成式 AI 的理解能力**，能够从基本面、技术面、资金面和行业面四个维度对上市公司进行全方位体检，并以秒级速度生成结构化的投资建议，显著降低了专业投研的门槛和时间成本。

## 核心特性

- **多维度 AI 分析**: 内置 5 个专门的分析 Agent（基本面、技术面、资金面、行业面、首席投资官），模拟专业投研团队的协作模式
- **流式响应 (Streaming)**: 采用 Server-Sent Events (SSE) 技术，实时推送分析进度和结果，提供类似 ChatGPT 的流畅体验
- **智能数据缓存 (Lazy Load)**: 优先查询本地数据库，自动处理数据过期和增量更新，最小化外部 API 调用成本
- **多模型支持**: 兼容 OpenAI (GPT-4o) 和 Google Gemini 等主流 LLM，支持通过配置灵活切换
- **Mock 开发模式**: 内置完整的 Mock 数据机制，无需 API Key 即可进行全流程开发和 UI 调试
- **行业定制分析**: 拒绝千篇一律的模板，针对科技、消费、周期、金融等不同行业自动加载专属分析框架

## 商业价值

| 价值维度 | 说明 |
|---------|------|
| **降本增效** | 自动化处理繁杂的财报数据、行情走势和舆情信息，将传统需数小时的研报撰写缩短至分钟级 |
| **专业平权** | 让普通投资者也能获得类似机构投研团队的深度分析视角（如"侦探模式"财务排雷、量化技术指标解读） |
| **实时决策** | 结合实时行情与动态交易日历，确保分析结果的时效性，辅助盘中快速决策 |
| **交互创新** | 采用类似 ChatGPT 的流式输出体验，提供沉浸式的智能投顾服务 |

## 核心功能亮点

A-Master 创新性地引入了 **"多智能体协作" (Multi-Agent)** 架构，由五位虚拟专家组成的投研团队并行工作，最终由首席投资官汇总决策：

### 基本面分析 Agent (Fundamental)

**角色设定**: 资深基本面分析师，擅长通过"侦探模式"挖掘数据背后的经营真相。

**行业定制逻辑**: 系统针对不同行业自动加载专属分析框架：

| 行业类型 | 分析重点 |
|---------|---------|
| 科技/高成长 | PEG、研发转化率、烧钱速度 (Burn Rate)、现金跑道 (Runway) |
| 大消费/制造 | 杜邦分析 (ROE 驱动力)、营运效率 (存货/应收周转天数) |
| 周期/资源 | 供需周期、产能资本开支 (Capex)、PB-Band 估值 |
| 高股息/公用事业 | 股息率 vs 国债收益率、自由现金流 (FCF) |
| 金融服务 | 资产质量、拨备覆盖率、资本充足率 |
| 创新药/BioTech | 研发管线 (Pipeline)、现金跑道、催化剂事件 |

**估值透视**: 结合历史 5-10 年的 PE/PB 分位，直观判定当前股价是处于"低估黄金坑"还是"泡沫高风险区"。

### 技术面分析 Agent (Technical)

**角色设定**: 推崇"量价时空"法则的资深技术分析师。

- **量价时空**: 从趋势、动能、量能、空间四个维度综合研判
- **信号捕捉**: 实时捕捉 MACD 金叉/死叉、顶/底背离信号，并结合 KDJ/RSI 判断超买或超卖状态
- **量能分析**: 深度解析成交量变化，识别"放量突破"、"缩量回调"等关键形态

### 资金与筹码分析 Agent (Funds)

**角色设定**: 资金博弈专家 (Smart Money Tracker)。

- **主力追踪**: 全周期 (1日/5日/20日/60日) 监控大单与超大单净流入，识破主力吸筹、洗盘或出货意图
- **筹码分布**: 分析股东户数变化趋势，判断筹码是趋于集中还是发散
- **游资动向**: 解析龙虎榜上榜席位，识别游资炒作热度

### 行业与宏观洞察 Agent (News)

**角色设定**: 舆情风控专家。

- **实时情报**: 利用 LLM 内建知识库获取行业宏观背景与政策导向
- **舆情定性**: 对行业前景进行宏观定性分析

### 首席投资官决策 Agent (CIO Summary)

**角色设定**: 首席投资官 (CIO)。

- **冲突仲裁**: 综合上述四份报告，当基本面与技术面发生背离时（如"业绩好但破位下跌"），根据投资周期动态调整权重
- **最终建议**: 输出明确的评级（买入/增持/中性/卖出）以及具体的操作策略（如建仓区间、止损位）

---

## 快速开始

### 环境要求

- Python 3.10+
- MySQL 8.0+

### 安装步骤

1. **克隆项目**
   ```bash
   git clone https://github.com/before31/amaster.git
   cd amaster
   ```

2. **创建虚拟环境(或自行使用 conda 管理环境)**
   ```bash
   python -m venv venv
   source venv/bin/activate  # macOS/Linux
   # venv\Scripts\activate  # Windows
   ```

3. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

4. **配置环境变量**
   
   复制 `.env.example` (如果不存在则新建) 为 `.env`，并按注释要求填写对应配置项。

5. **初始化数据库**
   
   系统启动时会自动检查并创建表结构。你也可以手动运行：
   ```bash
   python -m scripts.init_db
   ```

6. **启动服务**
   ```bash
   uvicorn main:app --reload
   ```
   
   服务默认运行在 `http://127.0.0.1:8000`。

---

## 项目架构

### 目录结构

```text
amaster/
├── config.py              # 全局配置管理
├── database.py            # 数据库连接与 Session 管理
├── main.py                # FastAPI 应用入口
├── models.py              # SQLAlchemy 数据模型定义
├── routers/               # API 路由定义
│   └── analyze.py         # 核心分析接口 (包含流式响应逻辑)
├── services/              # 核心业务逻辑
│   ├── analyzer.py        # 股票分析器 (协调各 Agent)
│   ├── analyzers/         # 分析维度模块 (Fundamental, Technical, Funds, News)
│   ├── data_provider.py   # 数据提供者 (封装 Tushare & DB)
│   ├── llm_client.py      # LLM 客户端 (统一接口)
│   ├── prompts/           # Prompt 模板管理
│   └── llm/               # LLM Provider 实现 (Gemini, OpenAI)
├── scripts/               # 实用脚本 (数据初始化、测试等)
├── static/                # 前端静态资源
└── logs/                  # 系统日志与 LLM 调试日志
```

### 系统架构

```mermaid
graph TB
    subgraph 用户层
        User[用户] -->|股票代码| API[API Gateway]
    end

    subgraph 分析层
        API --> Analyzer[StockAnalyzer]
        Analyzer --> F[基本面]
        Analyzer --> T[技术面]
        Analyzer --> S[资金面]
        Analyzer --> N[行业面]
        F & T & S & N -->|并行分析| LLM[LLM Client]
    end

    subgraph 数据层
        DP[DataProvider] -->|优先| DB[MySQL 缓存]
        DP -->|补全| TS[Tushare API]
        TS -->|Upsert| DB
    end

    Analyzer --> DP
    LLM -->|SSE 流式| API -->|实时报告| User
```

**核心流程**:

1. 用户输入股票代码，API Gateway 接收请求
2. StockAnalyzer 编排 4 个 Agent 并行分析
3. DataProvider 优先查本地缓存，缺数据时自动从 Tushare 补全
4. 各 Agent 将结构化数据通过 Prompt 发送给 LLM
5. LLM 流式输出分析结论，通过 SSE 实时推送给用户

---

## 核心模块详解

### DataProvider (数据层)

`services/data_provider.py` 实现了智能的 "Lazy Load" 策略：

1. **优先查库**: 收到数据请求时，首先查询本地 MySQL
2. **自动补全**: 如果本地无数据或数据过期，自动调用 Tushare API 获取最新数据
3. **增量更新**: 获取的数据会自动 `Upsert` 到数据库，构建本地资产
4. **数据时效性检查**:
   - 日频数据: 每次分析前检查交易日历，自动增量拉取缺失行情
   - 财务数据: 智能判断财报披露期，尝试拉取最新报告
5. **Mock 支持**: `USE_MOCK_TUSHARE=True` 时返回预定义假数据

#### Tushare 接口依赖

| 类别 | 接口 | 说明 |
|-----|------|------|
| 基础数据 | `stock_basic` | 股票列表（代码、名称、上市日期） |
| | `trade_cal` | 交易日历 |
| 行情数据 | `daily` | 日线行情（前复权） |
| | `daily_basic` | 每日指标（PE、PB、市值、换手率） |
| | `limit_list_d` | 涨跌停及连板统计 |
| 财务数据 | `income` | 利润表 |
| | `balancesheet` | 资产负债表 |
| | `cashflow` | 现金流量表 |
| | `yield_curve` | 国债收益率曲线 |
| | `fina_indicator` | 财务指标（ROE、毛利率等） |
| 资金数据 | `moneyflow` | 个股资金流向 |
| | `top_list` | 龙虎榜明细 |
| | `top10_holders` | 前十大股东 |

### StockAnalyzer (分析层)

`services/analyzer.py` 编排 4 个并行分析任务，具体逻辑拆分至 `services/analyzers/`:

| Agent | 文件 | 分析重点 |
|-------|------|---------|
| Fundamental | `analyzers/fundamental.py` | 财务数据、估值分位、行业定制框架 |
| Technical | `analyzers/technical.py` | MA均线、MACD/KDJ/RSI、涨跌停 |
| Funds | `analyzers/funds.py` | 股东变动、主力流向、龙虎榜 |
| News | `analyzers/news.py` | 行业宏观、政策导向 |

### LLMClient (模型层)

`services/llm_client.py` 提供统一 LLM 调用接口：

- **Provider 模式**: 通过 `services/llm/` 适配器支持不同模型厂商
- **Prompt Logging**: 自动记录所有 Prompt 输入和 LLM 输出到 `logs/llm_debug/`
- **流式支持**: 统一封装 `analyze_stream` 接口，支持打字机效果

---

## 前端架构

采用轻量级原生技术栈，无需复杂构建流程：

| 技术 | 说明 |
|-----|------|
| HTML5 & ES6+ | 原生开发，零依赖构建 |
| TailwindCSS | CDN 引入，原子化 CSS |
| Marked.js | 前端实时渲染 Markdown |

### 核心文件 (`static/`)

- `index.html`: 单页应用布局，包含搜索框、加载动画、仪表盘网格和总结报告区域
- `app.js`: 智能搜索、流式解析、实时渲染 Markdown

---

## API 文档

### 股票分析接口

- **URL**: `/api/analyze`
- **Method**: `POST`
- **Content-Type**: `application/json`

**请求参数**:
```json
{
  "stock_code": "600519.SH",
  "stock_name": "贵州茅台"  // 可选
}
```

**响应**: 返回 `text/event-stream` (SSE)，客户端按行解析 JSON。

**事件类型**:

| 类型 | 说明 |
|-----|------|
| `meta` | 股票基础信息（名称、现价） |
| `fundamental` / `technical` / `funds` / `news` | 各维度分析片段 |
| `conclusion` | 最终汇总报告片段 |
| `done` | 分析结束信号 |
| `error` | 错误信息 |

**示例数据流**:
```json
{"type": "meta", "data": {"code": "600519.SH", "name": "贵州茅台", "price": 1700.50}}
{"type": "fundamental", "content": "贵州茅台..."}
{"type": "conclusion", "content": "综合来看..."}
{"type": "done"}
```

---

## 开发指南

### Mock 模式

开发阶段建议开启 Mock 模式以节省 Token：

- `USE_MOCK_TUSHARE=True`: 使用内置假数据，不连接 Tushare
- `USE_MOCK_LLM=True`: 使用预设固定回复，不连接 LLM

### 添加新的分析维度

1. 在 `services/analyzers/` 下创建新分析器模块，实现 `get_prompt` 方法
2. 在 `StockAnalyzer` 中初始化该分析器
3. 在 `StockAnalyzer` 中添加 `analyze_xxx` 和 `analyze_xxx_stream` 方法
4. 在 `routers/analyze.py` 的 `tasks` 列表中注册新任务

### 数据库迁移

修改 `models.py` 后需同步更新数据库。项目启动时自动建表（仅新增表），字段修改建议使用 Alembic 或手动执行 SQL。

---

## Roadmap

A-Master 目前已完成了从数据采集、多维分析到报告生成的完整闭环。未来计划在以下方向持续演进：

1. **个性化投顾**: 结合用户持仓与风险偏好，生成定制化调仓建议
2. **多模态交互**: 支持图表交互 (Text-to-Chart) 及语音问答，降低使用门槛
3. **回测系统**: 引入历史回测功能，验证 AI 策略有效性，提升建议可信度
4. **实盘跟踪**: 建立投资组合跟踪模块，验证历史推荐的收益率

---

## License

本项目采用 MIT 协议开源，详见 [LICENSE](LICENSE) 文件。

---

## Disclaimer

**投资风险提示**: 本系统生成的分析报告仅供参考，不构成任何投资建议。股市有风险，投资需谨慎。请根据自身风险承受能力独立做出投资决策。

---

## Acknowledgments

- 数据来源: [Tushare Pro](https://tushare.pro/)
- LLM 支持: [Google Gemini](https://ai.google.dev/) / [OpenAI](https://openai.com/)