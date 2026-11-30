"""数据模型定义：交易模式、交易记录、复盘日志。

设计原则：
- 全部使用标准库 dataclass，无第三方依赖。
- 面向 A 股：以「模式」为中心组织，交易记录引用模式，复盘日志按交易日记录。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


# ---------------------------------------------------------------- 常量 ----
MARKETS = ["沪市", "深市", "创业板", "科创板", "北交所"]

TRADE_SIDES = ["买入", "卖出"]

TRADE_STATUS = ["持仓中", "已平仓", "已止损", "已止盈"]

# 复盘评级：对当日执行质量的自我评价
EXECUTION_GRADES = ["A 完美", "B 良好", "C 一般", "D 差", "E 违规"]

# 情绪标签，用于记录主观状态，便于后续归因
EMOTIONS = ["冷静", "犹豫", "恐惧", "贪婪", "FOMO", "焦躁", "自信"]

# 当日市场风格（盘中走势形态）
MARKET_STYLES = [
    "高开低走", "低开低走", "高开高走", "低开高走",
    "冲高回落", "探底回升", "窄幅震荡", "宽幅震荡",
    "单边上涨", "单边下跌", "震荡上行", "震荡下行",
]

# 当前市场阶段 / 行情延续判断（用于描述「近一段时间的行情」）
MARKET_PHASES = [
    "上涨趋势中", "下跌趋势中", "震荡市", "高位滞涨", "低位筑底",
    "放量突破", "缩量调整", "情绪冰点", "情绪亢奋", "分化轮动",
]

# 多级别趋势判断：方向
TREND_LEVELS = ["上升趋势", "下降趋势", "横盘震荡"]

# 行情周期：底部结构依据（判断一段行情能否持续的根基）
CYCLE_BASIS = [
    "日线底部结构", "周期协调性", "指数协调性", "单日大阳确定性",
    "量能配合", "情绪冰点反转", "政策催化", "龙头带动",
]

# 行情周期：持续性判断（决定持股还是减仓）
CYCLE_CONVICTIONS = ["安心持股", "谨慎观察", "准备减仓", "已结束"]

# 多级别趋势判断：运行阶段（可自由填写）
# 按 月/周/日 三级分别给出阶段语言：月线看位置(低几/高几)与趋势段，周线看结构，日线看节奏
TREND_STAGES = [
    # —— 月线级别：寻底与筑底（低几 = 低点序列序号，用于定位下跌到什么程度）——
    "低九", "低八", "低七", "低六", "低五", "低四", "低三", "低二", "低一",
    "寻底盘整", "低位筑底", "筑底完成", "底部抬高",
    # —— 月线级别：主升与见顶（高几 = 高点序列序号）——
    "高一", "高二", "高三", "高四", "高五", "高六", "高七", "高八", "高九",
    "突破确认", "加速段", "高位钝化", "高位见顶", "顶部构筑",
    # —— 月线级别：下跌与调整 ——
    "下降初期", "下降中段", "下降末段", "衰竭段", "止跌信号",
    "上升中的调整", "回踩确认", "震荡整理",
    # —— 周线级别：结构 ——
    "周线突破", "周线回踩", "周线加速", "周线破位", "周线反抽", "周线背离",
    # —— 日线级别：节奏与情绪 ——
    "日内加速", "日内分歧", "日内修复", "情绪冰点", "情绪低迷",
    "情绪修复", "情绪亢奋", "情绪退潮",
]

# 涨跌驱动原因（可自由填写）
# 分三层：长周期(月线级别的宏观/资金/政策)、中周期(周线级别的板块轮动)、短周期(日线级别的个股与消息)
TREND_REASONS = [
    # —— 长周期：宏观与流动性（决定月线方向）——
    "货币宽松", "货币收紧", "降息预期", "加息预期",
    "经济复苏", "经济见顶", "经济衰退", "通胀压力", "通缩压力",
    "汇率波动", "人民币贬值", "人民币升值",
    "外资流入", "外资流出", "增量资金入场", "存量博弈",
    "注册制改革", "监管收紧", "救市政策", "国家队护盘",
    "估值修复", "估值泡沫", "盈利周期见底", "盈利周期见顶",
    # —— 长周期：重大政策与制度 ——
    "重大政策利好", "重大政策利空", "行业景气反转", "产业升级",
    "地缘冲突", "国际关系变化", "美股走弱", "美股走强",
    # —— 中周期：板块与题材轮动（决定周线结构）——
    "新题材出现", "旧题材退潮", "主线切换", "板块轮动", "风格切换",
    "题材接力", "高低切换", "主线发酵", "主线退潮",
    "板块补涨", "板块分化", "资金分流", "资金回流",
    # —— 短周期：个股与消息（决定日线节奏）——
    "龙头带动", "龙头断板", "龙头炸板", "龙头加速",
    "业绩预期", "业绩暴雷", "消息面利好", "消息面利空",
    "突发事件", "政策利好", "政策收紧",
    "获利回吐", "恐慌抛售", "抄底资金", "机构调仓",
    "技术面突破", "技术面破位", "量能放大", "量能萎缩",
    "外围市场", "资金流入", "资金撤离",
]

# 题材周期跟踪
THEME_SCALES = ["大", "中", "小"]          # 题材规模大小
THEME_DRIVES = ["强", "中", "弱"]          # 带动性强弱
THEME_STAGES = ["爆发期", "顶点期", "衰退期"]  # 题材所处运行阶段

# 情绪温度：龙头状态（可自由填写）
LEADER_STATES = [
    "加速成功", "换手晋级", "分歧转一致", "一致转分歧",
    "断板", "一字板", "天地板", "炸板回落", "无龙头",
]

# 情绪温度：情绪周期阶段（可自由填写）
EMOTION_STAGES = [
    "冰点", "冰点修复", "发酵", "加速", "高潮", "分歧", "退潮", "混沌",
]

# 预判验证：判定结果
VERDICTS = ["对", "部分对", "错"]

# 预判验证：错因归类（可自由填写）
ERROR_REASONS = [
    "方向错", "时机错", "幅度错", "逻辑错", "情绪影响",
    "仓位错", "止损太晚", "追高", "卖飞", "过度自信", "侥幸心理",
]
THEME_TRENDS = ["发酵中", "强化中", "见顶中", "退潮中"]  # 题材自身强弱变化
CYCLE_PHASES = ["启动期", "主升期", "分歧期", "退潮期", "混沌期"]  # 市场整体炒作大周期
THEME_RELATIONS = ["独立", "并存", "衔接", "退潮衔接"]  # 与同周期其他题材的关系

# 题材内个股角色（区分梯队位置与作用）
STOCK_ROLES = [
    "龙头", "中军", "前锋", "跟风", "独狼", "补涨",
]

# 判断题材是否继续的核心维度信号（每维度：继续 / 完结）
THEME_VITALITY = ["强延续", "延续", "分歧", "走弱", "已完结"]

# 题材在大盘周期中的位置（题材与大盘互相影响，不存在独立存在）
THEME_MARKET_POS = ["领涨主线", "共振跟随", "逆势独立", "滞后补涨", "退潮补跌"]

# 大盘环境档位（题材分析的前置条件，决定同样的题材信号该怎么解读）
MARKET_ENV = ["主升环境", "震荡环境", "退潮环境", "冰点环境"]

# 大盘环境如何影响题材研判（每个环境对应不同的解读口径）
MARKET_ENV_IMPACT = {
    "主升环境": "环境加持：题材信号可看高一线，容错大，分歧容易被重新拉回",
    "震荡环境": "环境中性：只做最核心的题材和最强的龙头，跟风股一律不参与",
    "退潮环境": "环境压制：题材梯队看似完整也要降级判断，优先看谁在逆势",
    "冰点环境": "环境压制：任何延续性都要打折，只关注穿越冰点的新主线萌芽",
}

# 题材生命周期阶段（可长可短，允许一轮炒作内多次分歧-再启动）
THEME_LIFECYCLE = [
    "潜伏期", "启动期", "主升期", "高位分歧", "二波启动", "退潮期", "已完结",
]

# 龙头股判定维度（用于辅助识别谁是龙头）
LEADER_CRITERIA = [
    "身位最高", "率先启动", "率先回封", "抗跌最强", "带动性最强",
    "成交额居前", "市场辨识度高", "分歧日表现最好",
]


# ------------------------------------------------------------ 交易模式 ----
@dataclass
class Pattern:
    """一个「交易模式」，即一套可复用的规则。

    模式是这套系统的核心资产，每个模式沉淀一条结构化记录，
    随着实盘和复盘不断迭代。
    """

    name: str                                  # 模式名称，如「均线多头回踩」
    market: str = "沪深主板"                    # 适用市场
    timeframe: str = "日线"                     # 适用周期，如 日线/周线/60分钟
    setup_desc: str = ""                       # 形态识别特征：什么时候该关注

    entry_rule: str = ""                       # 入场触发条件
    stop_rule: str = ""                        # 止损规则
    target_rule: str = ""                      # 目标 / 离场规则
    position_rule: str = ""                    # 仓位管理
    invalid_rule: str = ""                     # 失效 / 不参与条件

    notes: str = ""                            # 备注与心得
    tags: str = ""                             # 逗号分隔标签，便于检索
    id: Optional[int] = None
    created_at: str = ""
    updated_at: str = ""

    # —— 题材内个股名单（JSON：每项 名称/角色/连板/备注）——
    stocks: str = ""                           # 个股明细 JSON

    # —— 延续性判断（决定题材是继续还是走完）——
    vitality: str = ""                         # 综合延续性：强延续/延续/分歧/走弱/已完结
    leader_height: str = ""                    # 龙头当前高度（板数）
    ladder_health: str = ""                    # 梯队健康度：完整/断层/独苗
    volume_trend: str = ""                     # 量能趋势：放量/维持/缩量
    divergence: str = ""                       # 分歧转一致情况
    vitality_note: str = ""                    # 延续性判断说明


# ------------------------------------------------------------ 交易记录 ----
@dataclass
class Trade:
    """一笔实际操作，必须关联到一个模式（便于统计模式表现）。"""

    trade_date: str                            # 交易日 YYYY-MM-DD
    code: str                                  # 股票代码，如 600519
    name: str = ""                             # 股票名称
    side: str = "买入"                          # 买入 / 卖出
    pattern_name: str = ""                     # 归属的模式名称
    price: float = 0.0                         # 成交价
    quantity: int = 0                          # 数量（股）
    amount: float = 0.0                        # 成交金额（自动=价*量）
    status: str = "持仓中"                      # 持仓中/已平仓/已止损/已止盈
    pnl: float = 0.0                           # 盈亏金额（平仓后填写）
    pnl_pct: float = 0.0                       # 盈亏比例 %
    follow_plan: bool = True                   # 是否严格遵循模式规则
    reason: str = ""                           # 本次操作理由
    deviation: str = ""                        # 与计划的偏差
    id: Optional[int] = None


# ------------------------------------------------------------ 复盘日志 ----
@dataclass
class Review:
    """某一天的复盘日志，固定字段构成复盘闭环。"""

    trade_date: str                            # 交易日 YYYY-MM-DD
    market_context: str = ""                   # 大盘/板块环境判断
    plan: str = ""                             # 当日既定计划
    execution: str = ""                        # 实际执行情况
    deviation: str = ""                        # 执行偏差
    emotion: str = "冷静"                       # 情绪状态
    grade: str = "B 良好"                       # 执行评级
    lessons: str = ""                           # 总结与改进

    # —— 当日盘面快照（大盘情绪）——
    sh_index: str = ""                          # 沪指涨跌 %
    sz_index: str = ""                          # 深成指涨跌 %
    cyb_index: str = ""                         # 创业板指涨跌 %
    kc50_index: str = ""                        # 科创50涨跌 %
    turnover: str = ""                          # 成交额（亿）
    turnover_change: str = ""                   # 成交额变化 %
    up_count: str = ""                          # 上涨家数
    down_count: str = ""                        # 下跌家数
    limit_up: str = ""                          # 涨停家数
    limit_down: str = ""                        # 跌停家数
    style: str = ""                             # 市场风格
    leading_sectors: str = ""                   # 领涨板块
    lagging_sectors: str = ""                   # 领跌板块
    phase_note: str = ""                        # 阶段判断说明
    raw_text: str = ""                          # 收评原文（备份）

    # —— 涨跌归因（找本质、找根源）——
    move_direction: str = ""                   # 当日方向：大涨 / 大跌 / 震荡 等
    driver: str = ""                           # 核心驱动（谁在领涨/领跌）
    catalyst: str = ""                         # 催化事件（消息/政策/事件）
    root_cause: str = ""                       # 根本原因（本质是什么）
    sustainability: str = ""                   # 持续性判断（一日游/波段/趋势）

    # —— 周期背景 ——
    cycle_phase: str = ""                      # 当前市场炒作大周期阶段
    is_retreat: bool = False                   # 是否处于整体退潮

    # —— 情绪温度（量化周期定位）——
    max_board: str = ""                        # 最高连板高度
    board_count: str = ""                      # 连板家数（2板及以上）
    broken_rate: str = ""                      # 炸板率 %
    limit_up_premium: str = ""                 # 昨日涨停今日平均表现 %
    leader_state: str = ""                     # 龙头状态
    emotion_stage: str = ""                    # 情绪阶段
    big_loss_count: str = ""                   # 大面家数（跌幅>7%）
    board_ladder: str = ""                     # 连板梯队（每行：板数|个股，如 3板|XX）
    limit_down_board: str = ""                 # 跌停板明细（每行：名称|原因）

    # —— 预判验证（复盘闭环核心）——
    prev_forecast: str = ""                    # 昨日预判（可从昨日预案带入）
    today_actual: str = ""                     # 今日实际走势
    verdict: str = ""                          # 判定：对 / 部分对 / 错
    error_reason: str = ""                     # 错因反思

    # —— 明日预案 ——
    next_index_view: str = ""                  # 明日指数预判
    next_focus: str = ""                       # 明日重点标的/题材
    next_buy_rule: str = ""                    # 买入条件
    next_abandon_rule: str = ""                # 放弃条件
    next_risk: str = ""                        # 主要风险点
    next_position_plan: str = ""               # 仓位计划

    # —— 持仓与仓位 ——
    total_position: str = ""                   # 当前总仓位 %
    available_cash: str = ""                   # 可用资金
    holdings: str = ""                         # 持仓明细（每行：名称|成本|持有理由|卖出条件）

    completed: bool = False                     # 复盘是否已结束（结束复盘后标记为完成）
    id: Optional[int] = None
    created_at: str = ""
    updated_at: str = ""


# ------------------------------------------------------------ 大盘快照 ----
@dataclass
class MarketSnapshot:
    """某交易日的大盘结构化快照，可从「收评原文」提取或手工填写。

    覆盖：主要指数涨跌幅、量能、涨跌家数、市场风格、领涨领跌板块、
    以及「当前市场处于什么阶段」的主观判断。
    """

    trade_date: str                            # 交易日 YYYY-MM-DD

    sh_index: float = 0.0                      # 沪指涨跌幅 %
    sz_index: float = 0.0                      # 深成指涨跌幅 %
    cyb_index: float = 0.0                     # 创业板指涨跌幅 %
    kc50_index: float = 0.0                    # 科创50涨跌幅 %

    turnover: float = 0.0                      # 两市成交额（亿元）
    turnover_change: float = 0.0               # 较上日变化（亿元），正=放量 负=缩量

    up_count: int = 0                          # 上涨家数
    down_count: int = 0                        # 下跌家数
    limit_up: int = 0                          # 涨停家数
    limit_down: int = 0                        # 跌停家数

    style: str = ""                            # 当日市场风格（见 MARKET_STYLES）
    leading_sectors: str = ""                  # 领涨板块
    lagging_sectors: str = ""                  # 领跌板块
    market_phase: str = ""                     # 当前市场阶段 / 行情延续判断
    phase_note: str = ""                       # 阶段判断的补充说明（近一段行情延续）

    trend_year: str = ""                       # 年线级别趋势（历史字段，仅保留兼容）
    trend_month: str = ""                      # 月线级别趋势（最大周期）
    trend_week: str = ""                       # 周线级别趋势
    trend_day: str = ""                        # 日线级别趋势

    trend_year_from: str = ""                  # 年线趋势起始（历史字段，仅保留兼容）
    trend_year_note: str = ""                  # 年线趋势说明（历史字段，仅保留兼容）
    trend_month_from: str = ""                 # 月线趋势起始年月
    trend_month_note: str = ""                 # 月线趋势说明
    trend_week_from: str = ""                  # 周线趋势起始日期
    trend_week_note: str = ""                  # 周线趋势说明
    trend_day_from: str = ""                   # 日线趋势起始日期
    trend_day_note: str = ""                   # 日线趋势说明

    trend_month_stage: str = ""                # 月线运行阶段（低九/寻底盘整/上升中的调整…）
    trend_week_stage: str = ""                 # 周线运行阶段
    trend_day_stage: str = ""                  # 日线运行阶段

    trend_month_segments: str = ""             # 月线多段区间（JSON 字符串）
    trend_week_segments: str = ""              # 周线多段区间（JSON 字符串）
    trend_day_segments: str = ""               # 日线多段区间（JSON 字符串）

    raw_text: str = ""                         # 收评原文（备份）
    id: Optional[int] = None
    created_at: str = ""
    updated_at: str = ""


# ------------------------------------------------------------ 题材周期 ----
@dataclass
class Theme:
    """一个正在跟踪的题材，记录其从爆发到衰退的完整运行周期。

    题材是「寻找机会」的抓手：记录题材出现的起始日期（爆发点）、
    规模大小、带动性强弱，以及当前所处的运行阶段。
    """

    name: str                                  # 题材名称，如「固态电池」
    start_date: str = ""                       # 起始日期（爆发点）YYYY-MM-DD
    scale: str = "中"                          # 题材规模：大 / 中 / 小
    drive: str = "中"                          # 带动性：强 / 中 / 弱
    stage: str = "爆发期"                      # 当前阶段：爆发期 / 顶点期 / 衰退期
    note: str = ""                             # 备注（题材逻辑、催化等）

    # —— 关键节点日期（可只填部分，走完再补齐）——
    breakout_date: str = ""                    # 爆发点日期（正式放量拉升）
    peak_date: str = ""                        # 顶点日期（未走完可留空）
    fade_date: str = ""                        # 衰退起始日期（未走完可留空）

    # —— 周期归属与强弱 ——
    trend: str = ""                            # 题材自身强弱变化：发酵/强化/见顶/退潮
    relation: str = ""                         # 与同周期其他题材关系：独立/并存/衔接/退潮衔接
    cycle_id: str = ""                         # 所属炒作大周期标识（如 2025-11）
    strength: int = 0                          # 跟踪强度评分 0-10（越高越值得盯）

    # —— 题材内个股名单（JSON：每项 名称/角色/连板/判定依据）——
    stocks: str = ""                           # 个股明细 JSON

    # —— 生命周期阶段与日期（记录"已运行多少天"，不必等走完才填）——
    lifecycle: str = ""                        # 生命周期阶段：潜伏/启动/主升/高位分歧/二波/退潮/已完结
    run_days: int = 0                          # 已运行天数（自动计算或手填）
    phases: str = ""                           # 多段炒作区间 JSON：[{name,from,to,note}]，支持分歧后再启动

    # —— 与大盘 / 情绪周期的关联（题材不是独立存在的）——
    market_pos: str = ""                       # 在大盘中的位置：领涨主线/共振跟随/逆势独立/滞后补涨/退潮补跌
    linkage_note: str = ""                     # 与大盘共振说明：大盘强它更强？大盘弱它抗跌？
    market_env: str = ""                       # 分析时所处的大盘环境：主升/震荡/退潮/冰点（研判前置条件）
    env_impact: str = ""                       # 该环境如何影响本次研判（加持/中性/压制）

    # —— 延续性判断（决定题材是继续还是走完）——
    vitality: str = ""                         # 综合延续性：强延续/延续/分歧/走弱/已完结
    leader_height: str = ""                    # 龙头当前高度（板数）
    ladder_health: str = ""                    # 梯队健康度：完整/断层/独苗
    volume_trend: str = ""                     # 量能趋势：放量/维持/缩量
    divergence: str = ""                       # 分歧转一致情况
    vitality_note: str = ""                    # 延续性判断说明

    id: Optional[int] = None
    created_at: str = ""
    updated_at: str = ""


# ------------------------------------------------------------ 行情周期 ----
@dataclass
class MarketCycle:
    """一段行情周期：从起爆日（第 1 天）开始，记录到何时结束。

    一条记录就是一个完整周期，通过开区间 end_date 表示尚未结束。
    「运行第几天」由起爆日与查询日自动推算，不单独存。
    底部的结构依据决定这段行情能否持续，是判断能否安心持股的核心。
    """

    start_date: str                            # 起爆日期（= 运行第 1 天）YYYY-MM-DD
    end_date: str = ""                         # 结束日期，空=进行中

    basis: str = ""                            # 底部依据 JSON 数组（见 CYCLE_BASIS）
    conviction: str = "安心持股"               # 持续性判断（见 CYCLE_CONVICTIONS）
    note: str = ""                             # 节点备注（关键节点说明）

    month_note: str = ""                       # 月线级别的位置说明
    week_note: str = ""                        # 周线级别的结构说明
    day_note: str = ""                         # 日线级别的节奏说明

    id: Optional[int] = None
    created_at: str = ""
    updated_at: str = ""