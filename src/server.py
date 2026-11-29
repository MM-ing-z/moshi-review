"""HTTP 后端服务：纯标准库实现，提供 REST 接口 + 静态前端。

启动：
    .venv\\Scripts\\python.exe src\\server.py
然后浏览器打开 http://127.0.0.1:8765
"""

from __future__ import annotations

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from models import (EXECUTION_GRADES, EMOTIONS, MARKET_PHASES, MARKET_STYLES,
                    MARKETS, THEME_DRIVES, THEME_SCALES, THEME_STAGES,
                    THEME_TRENDS, CYCLE_PHASES, THEME_RELATIONS,
                    TREND_LEVELS, TREND_STAGES, TREND_REASONS,
                    LEADER_STATES, EMOTION_STAGES, VERDICTS, ERROR_REASONS,
                    STOCK_ROLES, THEME_VITALITY, LEADER_CRITERIA, THEME_LIFECYCLE,
                    THEME_MARKET_POS, MARKET_ENV, MARKET_ENV_IMPACT,
                    MarketSnapshot, Pattern, Review, Theme, Trade)
from store import Store
from report import write_daily_report, REPORT_DIR

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB_DIR = os.path.join(ROOT_DIR, "web")
HOST = os.environ.get("MOSHI_HOST", "127.0.0.1")
PORT = int(os.environ.get("MOSHI_PORT", "8765"))
ACCESS_TOKEN = os.environ.get("MOSHI_TOKEN", "").strip()


def _to_dict(obj) -> dict:
    data = obj.__dict__.copy()
    return data


def _open_segment(segments_json: str) -> str:
    """只保留「进行中」（无止期）的最后一段，避免历史段逐日累积重复。"""
    if not segments_json:
        return ""
    try:
        arr = json.loads(segments_json)
    except (ValueError, TypeError):
        return ""
    if not isinstance(arr, list) or not arr:
        return ""
    last = arr[-1]
    if not isinstance(last, dict) or last.get("to"):
        return ""
    keep = {k: last.get(k, "") for k in ("from", "to", "stage", "reason")}
    if not any(keep.values()):
        return ""
    keep["to"] = ""
    return json.dumps([keep], ensure_ascii=False)


LOGIN_PAGE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>访问口令</title>
<style>
* { box-sizing: border-box; }
body { margin: 0; min-height: 100vh; display: flex; align-items: center; justify-content: center;
       background: #f5f6f8; font-family: -apple-system, "Segoe UI", "Microsoft YaHei", sans-serif; }
.card { width: 340px; padding: 32px 28px; background: #fff; border-radius: 12px;
        box-shadow: 0 8px 28px rgba(0,0,0,.08); }
h1 { margin: 0 0 6px; font-size: 20px; color: #1f2329; }
p { margin: 0 0 20px; font-size: 13px; color: #8a9099; }
input { width: 100%; height: 40px; padding: 0 12px; font-size: 14px; color: #1f2329;
        border: 1px solid #dcdfe6; border-radius: 8px; outline: none; }
input:focus { border-color: #3370ff; }
button { width: 100%; height: 40px; margin-top: 14px; font-size: 14px; color: #fff;
         background: #3370ff; border: 0; border-radius: 8px; cursor: pointer; }
button:hover { background: #245bdb; }
.err { margin-top: 12px; font-size: 13px; color: #e5484d; min-height: 18px; }
</style>
</head>
<body>
<div class="card">
  <h1>交易复盘系统</h1>
  <p>请输入访问口令</p>
  <input id="tok" type="password" placeholder="访问口令" autocomplete="current-password">
  <button id="go">进入</button>
  <div class="err" id="err"></div>
</div>
<script>
(function () {
  var SET = {{TOKEN_SET}};
  if (!SET) { location.replace('/'); return; }
  function submit() {
    var v = document.getElementById('tok').value.trim();
    if (!v) { document.getElementById('err').textContent = '口令不能为空'; return; }
    document.cookie = 'moshi_token=' + encodeURIComponent(v) + '; path=/; max-age=31536000; SameSite=Lax';
    location.replace('/');
  }
  document.getElementById('go').addEventListener('click', submit);
  document.getElementById('tok').addEventListener('keydown', function (e) {
    if (e.key === 'Enter') submit();
  });
  document.getElementById('tok').focus();
})();
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    store = None

    # ---------------------------------------------------------- 访问口令 ----
    def _cookie_token(self) -> str:
        raw = self.headers.get("Cookie", "") or ""
        for part in raw.split(";"):
            k, _, v = part.strip().partition("=")
            if k == "moshi_token":
                return v
        return ""

    def _request_token(self) -> str:
        tok = self._cookie_token()
        if tok:
            return tok
        auth = self.headers.get("Authorization", "") or ""
        if auth.startswith("Bearer "):
            return auth[7:].strip()
        return ""

    def _authorized(self) -> bool:
        if not ACCESS_TOKEN:
            return True
        return self._request_token() == ACCESS_TOKEN

    def _send_login_page(self) -> None:
        html = LOGIN_PAGE.replace("{{TOKEN_SET}}", "1" if ACCESS_TOKEN else "0")
        body = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    # ---------------------------------------------------------- 基础响应 ----
    def _send_json(self, payload, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: str) -> None:
        try:
            with open(path, "rb") as f:
                content = f.read()
        except FileNotFoundError:
            self._send_json({"error": "not found"}, 404)
            return
        ext = os.path.splitext(path)[1].lower()
        ctype = {
            ".html": "text/html; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".js": "application/javascript; charset=utf-8",
            ".json": "application/json; charset=utf-8",
            ".md": "text/markdown; charset=utf-8",
        }.get(ext, "application/octet-stream")
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", 0))
        if not length:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def log_message(self, fmt, *args):
        sys.stderr.write("[%s] %s\n" % (self.log_date_time_string(), fmt % args))

    # ---------------------------------------------------------------- GET ----
    def do_GET(self) -> None:
        u = urlparse(self.path)
        path, qs = u.path, parse_qs(u.query)

        if not self._authorized():
            if path == "/api/auth-check":
                self._send_json({"ok": False}, 401)
                return
            if path.startswith("/api/"):
                self._send_json({"error": "未授权，请先输入访问口令"}, 401)
                return
            self._send_login_page()
            return
        if path == "/api/auth-check":
            self._send_json({"ok": True})
            return

        if path == "/" or path == "/index.html":
            self._send_file(os.path.join(WEB_DIR, "index.html"))
            return
        if path.startswith("/static/"):
            rel = os.path.normpath(path[len("/static/"):]).lstrip("\\/")
            target = os.path.join(WEB_DIR, rel)
            if not os.path.abspath(target).startswith(os.path.abspath(WEB_DIR) + os.sep):
                self._send_json({"error": "forbidden"}, 403)
                return
            self._send_file(target)
            return
        if path.startswith("/reports/"):
            target = os.path.join(REPORT_DIR, os.path.basename(path))
            self._send_file(target)
            return

        if path == "/api/meta":
            self._send_json({
                "markets": MARKETS,
                "emotions": EMOTIONS,
                "grades": EXECUTION_GRADES,
                "styles": MARKET_STYLES,
                "phases": MARKET_PHASES,
                "trends": TREND_LEVELS,
                "trend_stages": TREND_STAGES,
                "trend_reasons": TREND_REASONS,
                "theme_scales": THEME_SCALES,
                "theme_drives": THEME_DRIVES,
                "theme_stages": THEME_STAGES,
                "theme_trends": THEME_TRENDS,
                "cycle_phases": CYCLE_PHASES,
                "theme_relations": THEME_RELATIONS,
                "leader_states": LEADER_STATES,
                "emotion_stages": EMOTION_STAGES,
                "verdicts": VERDICTS,
                "error_reasons": ERROR_REASONS,
                "stock_roles": STOCK_ROLES,
                "theme_vitality": THEME_VITALITY,
                "theme_lifecycle": THEME_LIFECYCLE,
                "theme_market_pos": THEME_MARKET_POS,
                "market_env": MARKET_ENV,
                "market_env_impact": MARKET_ENV_IMPACT,
                "leader_criteria": LEADER_CRITERIA,
                "ladder_health": ["完整", "断层", "独苗"],
                "volume_trend": ["放量", "维持", "缩量"],
                "divergence": ["一致", "分歧", "分歧转一致", "一致转分歧"],
            })
            return
        if path == "/api/patterns":
            kw = qs.get("q", [""])[0]
            self._send_json([_to_dict(p) for p in self.store.list_patterns(kw)])
            return
        if path == "/api/trades":
            self._send_json([_to_dict(t) for t in self.store.list_trades(
                trade_date=qs.get("date", [""])[0],
                code=qs.get("code", [""])[0],
                pattern_name=qs.get("pattern", [""])[0],
            )])
            return
        if path == "/api/reviews":
            self._send_json([_to_dict(r) for r in self.store.list_reviews()])
            return
        if path == "/api/review":
            date = qs.get("date", [""])[0]
            r = self.store.get_review(date)
            self._send_json(_to_dict(r) if r else {})
            return
        if path == "/api/prev-review":
            date = qs.get("before", [""])[0]
            r = self.store.previous_review(date) if date else None
            self._send_json(_to_dict(r) if r else {})
            return
        if path == "/api/snapshot":
            date = qs.get("date", [""])[0]
            s = self.store.get_snapshot(date)
            self._send_json(_to_dict(s) if s else {})
            return
        if path == "/api/latest-trend":
            date = qs.get("before", [""])[0]
            s = self.store.latest_trend_before(date) if date else None
            if not s:
                self._send_json({})
                return
            payload = {}
            for lv in ("month", "week", "day"):
                raw_seg = getattr(s, f"trend_{lv}_segments", "")
                carried = _open_segment(raw_seg)
                if not carried:
                    legacy_stage = getattr(s, f"trend_{lv}_stage", "") or ""
                    legacy_from = getattr(s, f"trend_{lv}_from", "") or ""
                    if legacy_stage or legacy_from:
                        carried = json.dumps(
                            [{"from": legacy_from, "to": "", "stage": legacy_stage,
                              "reason": ""}], ensure_ascii=False)
                payload[f"trend_{lv}_segments"] = carried
            payload["source_date"] = s.trade_date
            self._send_json(payload)
            return
        if path == "/api/themes":
            self._send_json([_to_dict(t) for t in self.store.list_themes()])
            return
        if path == "/api/history":
            start = qs.get("start", [""])[0]
            end = qs.get("end", [""])[0]
            if start and end:
                reviews = self.store.list_reviews_between(start, end)
                snaps = {s.trade_date: s for s in self.store.list_snapshots_between(start, end)}
            else:
                limit = int(qs.get("limit", ["30"])[0] or 30)
                snaps = {s.trade_date: s for s in self.store.list_snapshots(limit * 4)}
                reviews = self.store.list_reviews(limit)
            days = []
            for r in reviews:
                s = snaps.get(r.trade_date)
                days.append({
                    "trade_date": r.trade_date,
                    "sh_index": r.sh_index, "sz_index": r.sz_index,
                    "cyb_index": r.cyb_index, "kc50_index": r.kc50_index,
                    "turnover": r.turnover,
                    "turnover_change": r.turnover_change,
                    "up_count": r.up_count, "down_count": r.down_count,
                    "limit_up": r.limit_up, "limit_down": r.limit_down,
                    "style": r.style,
                    "market_phase": s.market_phase if s else "",
                    "phase_note": r.phase_note,
                    "leading_sectors": r.leading_sectors,
                    "lagging_sectors": r.lagging_sectors,
                    "trend_month_segments": s.trend_month_segments if s else "",
                    "trend_week_segments": s.trend_week_segments if s else "",
                    "trend_day_segments": s.trend_day_segments if s else "",
                    "has_review": True,
                    "review": {
                        "grade": r.grade, "emotion": r.emotion,
                        "market_context": r.market_context,
                        "move_direction": r.move_direction,
                        "driver": r.driver, "catalyst": r.catalyst,
                        "root_cause": r.root_cause,
                        "sustainability": r.sustainability,
                        "cycle_phase": r.cycle_phase, "is_retreat": r.is_retreat,
                        "max_board": r.max_board, "board_count": r.board_count,
                        "broken_rate": r.broken_rate,
                        "limit_up_premium": r.limit_up_premium,
                        "leader_state": r.leader_state,
                        "emotion_stage": r.emotion_stage,
                        "big_loss_count": r.big_loss_count,
                        "board_ladder": r.board_ladder,
                        "limit_down_board": r.limit_down_board,
                        "verdict": r.verdict,
                        "error_reason": r.error_reason,
                        "lessons": r.lessons,
                        "next_index_view": r.next_index_view,
                        "next_focus": r.next_focus,
                        "next_risk": r.next_risk,
                        "total_position": r.total_position,
                        "completed": r.completed,
                    },
                })
            for td, s in snaps.items():
                if any(d["trade_date"] == td for d in days):
                    continue
                days.append({
                    "trade_date": td,
                    "sh_index": s.sh_index, "sz_index": s.sz_index,
                    "cyb_index": s.cyb_index, "kc50_index": s.kc50_index,
                    "turnover": s.turnover,
                    "turnover_change": s.turnover_change,
                    "up_count": s.up_count, "down_count": s.down_count,
                    "limit_up": s.limit_up, "limit_down": s.limit_down,
                    "style": s.style, "market_phase": s.market_phase,
                    "phase_note": s.phase_note,
                    "leading_sectors": s.leading_sectors,
                    "lagging_sectors": s.lagging_sectors,
                    "trend_month_segments": s.trend_month_segments,
                    "trend_week_segments": s.trend_week_segments,
                    "trend_day_segments": s.trend_day_segments,
                    "has_review": False,
                    "review": None,
                })
            days.sort(key=lambda d: d["trade_date"], reverse=True)
            self._send_json(days)
            return
        if path == "/api/market-context":
            before = qs.get("before", [""])[0]
            snaps = self.store.recent_snapshots(before)
            reviews = self.store.list_reviews(12)
            rv = {}
            for r in reviews:
                rv[r.trade_date] = r
            days = []
            for s in snaps[:8]:
                r = rv.get(s.trade_date)
                days.append({
                    "trade_date": s.trade_date,
                    "sh_index": s.sh_index, "cyb_index": s.cyb_index,
                    "turnover": s.turnover,
                    "turnover_change": s.turnover_change,
                    "limit_up": s.limit_up, "limit_down": s.limit_down,
                    "up_count": s.up_count, "down_count": s.down_count,
                    "style": s.style, "market_phase": s.market_phase,
                    "leading_sectors": s.leading_sectors,
                    "lagging_sectors": s.lagging_sectors,
                    "max_board": r.max_board if r else "",
                    "board_count": r.board_count if r else "",
                    "broken_rate": r.broken_rate if r else "",
                    "limit_up_premium": r.limit_up_premium if r else "",
                    "leader_state": r.leader_state if r else "",
                    "emotion_stage": r.emotion_stage if r else "",
                    "big_loss_count": r.big_loss_count if r else "",
                    "cycle_phase": r.cycle_phase if r else "",
                    "is_retreat": r.is_retreat if r else False,
                })
            self._send_json(days)
            return
        if path == "/api/stats":
            self._send_json(self.store.stats_by_pattern())
            return
        if path == "/api/report":
            self._handle_report(qs.get("date", [""])[0])
            return

        self._send_json({"error": "not found"}, 404)

    # --------------------------------------------------------------- POST ----
    def do_POST(self) -> None:
        u = urlparse(self.path)
        path = u.path
        if not self._authorized():
            self._send_json({"error": "未授权，请先输入访问口令"}, 401)
            return
        try:
            data = self._read_json()
        except Exception as e:  # noqa: BLE001
            self._send_json({"error": f"bad json: {e}"}, 400)
            return
        try:
            self._handle_post(path, data)
        except (ValueError, TypeError) as e:
            self._send_json({"error": f"参数不合法: {e}"}, 400)

    def _handle_post(self, path: str, data: dict) -> None:
        if path == "/api/patterns":
            p = Pattern(**{k: data.get(k, "") for k in
                           ["name", "market", "timeframe", "setup_desc", "entry_rule",
                            "stop_rule", "target_rule", "position_rule", "invalid_rule",
                            "notes", "tags", "stocks", "vitality", "leader_height",
                            "ladder_health", "volume_trend", "divergence",
                            "vitality_note"]})
            if not p.name:
                self._send_json({"error": "模式名称不能为空"}, 400)
                return
            existing = self.store.get_pattern(p.name)
            if existing:
                self.store.update_pattern(p)
                self._send_json({"ok": True, "updated": True})
            else:
                pid = self.store.add_pattern(p)
                self._send_json({"ok": True, "id": pid})
            return

        if path == "/api/trades":
            t = Trade(
                trade_date=data.get("trade_date", ""),
                code=data.get("code", ""),
                name=data.get("name", ""),
                side=data.get("side", "买入"),
                pattern_name=data.get("pattern_name", ""),
                price=float(data.get("price") or 0),
                quantity=int(data.get("quantity") or 0),
                amount=float(data.get("amount") or 0),
                status=data.get("status", "持仓中"),
                pnl=float(data.get("pnl") or 0),
                pnl_pct=float(data.get("pnl_pct") or 0),
                follow_plan=bool(data.get("follow_plan", True)),
                reason=data.get("reason", ""),
                deviation=data.get("deviation", ""),
            )
            if not t.trade_date or not t.code:
                self._send_json({"error": "交易日与代码必填"}, 400)
                return
            tid = self.store.add_trade(t)
            self._send_json({"ok": True, "id": tid})
            return

        if path == "/api/reviews":
            r = Review(
                trade_date=data.get("trade_date", ""),
                market_context=data.get("market_context", ""),
                plan=data.get("plan", ""),
                execution=data.get("execution", ""),
                deviation=data.get("deviation", ""),
                emotion=data.get("emotion", "冷静"),
                grade=data.get("grade", "B 良好"),
                lessons=data.get("lessons", ""),
                sh_index=str(data.get("sh_index", "")),
                sz_index=str(data.get("sz_index", "")),
                cyb_index=str(data.get("cyb_index", "")),
                kc50_index=str(data.get("kc50_index", "")),
                turnover=str(data.get("turnover", "")),
                turnover_change=str(data.get("turnover_change", "")),
                up_count=str(data.get("up_count", "")),
                down_count=str(data.get("down_count", "")),
                limit_up=str(data.get("limit_up", "")),
                limit_down=str(data.get("limit_down", "")),
                style=data.get("style", ""),
                leading_sectors=data.get("leading_sectors", ""),
                lagging_sectors=data.get("lagging_sectors", ""),
                phase_note=data.get("phase_note", ""),
                raw_text=data.get("raw_text", ""),
                move_direction=data.get("move_direction", ""),
                driver=data.get("driver", ""),
                catalyst=data.get("catalyst", ""),
                root_cause=data.get("root_cause", ""),
                sustainability=data.get("sustainability", ""),
                cycle_phase=data.get("cycle_phase", ""),
                max_board=data.get("max_board", ""),
                board_count=data.get("board_count", ""),
                broken_rate=data.get("broken_rate", ""),
                limit_up_premium=data.get("limit_up_premium", ""),
                leader_state=data.get("leader_state", ""),
                emotion_stage=data.get("emotion_stage", ""),
                big_loss_count=data.get("big_loss_count", ""),
                board_ladder=data.get("board_ladder", ""),
                limit_down_board=data.get("limit_down_board", ""),
                prev_forecast=data.get("prev_forecast", ""),
                today_actual=data.get("today_actual", ""),
                verdict=data.get("verdict", ""),
                error_reason=data.get("error_reason", ""),
                next_index_view=data.get("next_index_view", ""),
                next_focus=data.get("next_focus", ""),
                next_buy_rule=data.get("next_buy_rule", ""),
                next_abandon_rule=data.get("next_abandon_rule", ""),
                next_risk=data.get("next_risk", ""),
                next_position_plan=data.get("next_position_plan", ""),
                total_position=data.get("total_position", ""),
                available_cash=data.get("available_cash", ""),
                holdings=data.get("holdings", ""),
                is_retreat=bool(data.get("is_retreat", False)),
                completed=bool(data.get("completed", False)),
            )
            if not r.trade_date:
                self._send_json({"error": "交易日必填"}, 400)
                return
            if self.store.get_review(r.trade_date):
                self.store.update_review(r)
                self._send_json({"ok": True, "updated": True})
            else:
                rid = self.store.add_review(r)
                self._send_json({"ok": True, "id": rid})
            return

        if path == "/api/snapshot":
            s = MarketSnapshot(
                trade_date=data.get("trade_date", ""),
                sh_index=float(data.get("sh_index") or 0),
                sz_index=float(data.get("sz_index") or 0),
                cyb_index=float(data.get("cyb_index") or 0),
                kc50_index=float(data.get("kc50_index") or 0),
                turnover=float(data.get("turnover") or 0),
                turnover_change=float(data.get("turnover_change") or 0),
                up_count=int(data.get("up_count") or 0),
                down_count=int(data.get("down_count") or 0),
                limit_up=int(data.get("limit_up") or 0),
                limit_down=int(data.get("limit_down") or 0),
                style=data.get("style", ""),
                leading_sectors=data.get("leading_sectors", ""),
                lagging_sectors=data.get("lagging_sectors", ""),
                market_phase=data.get("market_phase", ""),
                phase_note=data.get("phase_note", ""),
                trend_year=data.get("trend_year", ""),
                trend_month=data.get("trend_month", ""),
                trend_week=data.get("trend_week", ""),
                trend_day=data.get("trend_day", ""),
                trend_year_from=data.get("trend_year_from", ""),
                trend_year_note=data.get("trend_year_note", ""),
                trend_month_from=data.get("trend_month_from", ""),
                trend_month_note=data.get("trend_month_note", ""),
                trend_week_from=data.get("trend_week_from", ""),
                trend_week_note=data.get("trend_week_note", ""),
                trend_day_from=data.get("trend_day_from", ""),
                trend_day_note=data.get("trend_day_note", ""),
                trend_month_stage=data.get("trend_month_stage", ""),
                trend_week_stage=data.get("trend_week_stage", ""),
                trend_day_stage=data.get("trend_day_stage", ""),
                trend_month_segments=data.get("trend_month_segments", ""),
                trend_week_segments=data.get("trend_week_segments", ""),
                trend_day_segments=data.get("trend_day_segments", ""),
                raw_text=data.get("raw_text", ""),
            )
            if not s.trade_date:
                self._send_json({"error": "交易日必填"}, 400)
                return
            sid = self.store.save_snapshot(s)
            self._send_json({"ok": True, "id": sid})
            return

        if path == "/api/themes":
            name = data.get("name", "").strip()
            if not name:
                self._send_json({"error": "题材名称不能为空"}, 400)
                return
            tid = data.get("id")
            t = Theme(
                name=name,
                start_date=data.get("start_date", ""),
                scale=data.get("scale", "中"),
                drive=data.get("drive", "中"),
                stage=data.get("stage", "爆发期"),
                note=data.get("note", ""),
                breakout_date=data.get("breakout_date", ""),
                peak_date=data.get("peak_date", ""),
                fade_date=data.get("fade_date", ""),
                trend=data.get("trend", ""),
                relation=data.get("relation", ""),
                cycle_id=data.get("cycle_id", ""),
                strength=int(data.get("strength") or 0),
                stocks=data.get("stocks", ""),
                vitality=data.get("vitality", ""),
                leader_height=data.get("leader_height", ""),
                ladder_health=data.get("ladder_health", ""),
                volume_trend=data.get("volume_trend", ""),
                divergence=data.get("divergence", ""),
                vitality_note=data.get("vitality_note", ""),
                lifecycle=data.get("lifecycle", ""),
                run_days=int(data.get("run_days") or 0),
                phases=data.get("phases", ""),
                market_pos=data.get("market_pos", ""),
                linkage_note=data.get("linkage_note", ""),
                market_env=data.get("market_env", ""),
                env_impact=data.get("env_impact", ""),
            )
            if tid:
                t.id = int(tid)
                self.store.update_theme(t)
                self._send_json({"ok": True, "updated": True})
            else:
                nid = self.store.add_theme(t)
                self._send_json({"ok": True, "id": nid})
            return

        self._send_json({"error": "not found"}, 404)

    # ------------------------------------------------------------- DELETE ----
    def do_DELETE(self) -> None:
        u = urlparse(self.path)
        parts = u.path.strip("/").split("/")
        if not self._authorized():
            self._send_json({"error": "未授权，请先输入访问口令"}, 401)
            return
        if len(parts) == 3 and parts[0] == "api":
            kind, ident = parts[1], parts[2]
            try:
                if kind == "trades":
                    n = self.store.delete_trade(int(ident))
                    self._send_json({"ok": True, "deleted": n})
                    return
                if kind == "patterns":
                    n = self.store.delete_pattern(ident)
                    self._send_json({"ok": True, "deleted": n})
                    return
                if kind == "themes":
                    n = self.store.delete_theme(int(ident))
                    self._send_json({"ok": True, "deleted": n})
                    return
            except ValueError:
                self._send_json({"error": "标识必须为数字 id"}, 400)
                return
        self._send_json({"error": "not found"}, 404)

    # ------------------------------------------------------------- 复盘导出 ----
    def _handle_report(self, date: str) -> None:
        if not date:
            self._send_json({"error": "缺少 date"}, 400)
            return
        review = self.store.get_review(date)
        trades = self.store.list_trades(trade_date=date)
        patterns = {p.name: p for p in self.store.list_patterns()}
        path = write_daily_report(date, review, trades, patterns)
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        body = json.dumps({"ok": True, "url": f"/reports/{os.path.basename(path)}"},
                          ensure_ascii=False).encode("utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    Handler.store = Store()
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    shown = HOST if HOST != "0.0.0.0" else "本机所有网卡"
    print(f"交易模式系统已启动: http://{HOST}:{PORT}  ({shown})")
    if HOST == "0.0.0.0":
        print(f"局域网/Tailscale 访问: http://<本机IP>:{PORT}")
    print("访问口令: " + ("已启用" if ACCESS_TOKEN else "未设置（仅建议本机使用）"))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。")
    finally:
        Handler.store.close()
        server.server_close()


if __name__ == "__main__":
    main()
