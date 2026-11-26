"""复盘报告导出：把某一天的记录生成 Markdown 复盘日报。

导出文件保存在 data/reports/ 目录下，便于归档与回顾。
"""

from __future__ import annotations

import os

from models import Pattern, Review, Trade

REPORT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          "data", "reports")


def _section(title: str, body: str) -> str:
    body = (body or "").strip() or "（未填写）"
    return f"### {title}\n\n{body}\n"


def build_daily_report(trade_date: str, review: "Review | None",
                       trades: "list[Trade]", patterns: "dict[str, Pattern]") -> str:
    lines = [f"# 交易复盘 · {trade_date}\n"]

    if review:
        lines.append(_section("大盘 / 板块环境", review.market_context))
        lines.append(_section("当日计划", review.plan))
        lines.append(_section("实际执行", review.execution))
        lines.append(_section("执行偏差", review.deviation))
        lines.append(f"### 情绪状态\n\n{review.emotion}\n")
        lines.append(f"### 执行评级\n\n{review.grade}\n")
        lines.append(_section("总结与改进", review.lessons))
    else:
        lines.append("> 本日尚未填写复盘日志，建议补充后再归档。\n")

    lines.append("## 当日交易\n")
    if not trades:
        lines.append("（当日无交易记录）\n")
    else:
        lines.append("| 代码 | 名称 | 方向 | 模式 | 价格 | 数量 | 金额 | 状态 | 盈亏 | 盈亏% | 守纪 |")
        lines.append("|------|------|------|------|------|------|------|------|------|-------|------|")
        for t in trades:
            lines.append(
                f"| {t.code} | {t.name} | {t.side} | {t.pattern_name} | {t.price} | "
                f"{t.quantity} | {t.amount} | {t.status} | {t.pnl} | {t.pnl_pct} | "
                f"{'是' if t.follow_plan else '否'} |"
            )
        lines.append("")
        for t in trades:
            if t.reason or t.deviation:
                lines.append(_section(f"{t.code} {t.name} · 操作理由",
                                      t.reason))
                if t.deviation:
                    lines.append(_section(f"{t.code} {t.name} · 偏差", t.deviation))

        linked = [patterns.get(t.pattern_name) for t in trades if t.pattern_name]
        linked = [p for p in linked if p]
        if linked:
            lines.append("## 涉及模式速查\n")
            for p in linked:
                if p is None:
                    continue
                lines.append(f"### 模式：{p.name}（{p.timeframe}）")
                lines.append(f"- 识别：{p.setup_desc or '—'}")
                lines.append(f"- 入场：{p.entry_rule or '—'}")
                lines.append(f"- 止损：{p.stop_rule or '—'}")
                lines.append(f"- 离场：{p.target_rule or '—'}")
                lines.append(f"- 失效：{p.invalid_rule or '—'}")
                lines.append("")

    return "\n".join(lines)


def write_daily_report(trade_date: str, review, trades, patterns) -> str:
    os.makedirs(REPORT_DIR, exist_ok=True)
    content = build_daily_report(trade_date, review, trades, patterns)
    path = os.path.join(REPORT_DIR, f"{trade_date}.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    return path