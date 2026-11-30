"""SQLite 存储层：建表、增删改查、统计。

数据库文件位于项目根目录下的 data/trading.db。
"""

from __future__ import annotations

import datetime as _dt
import os
import sqlite3
import threading
from typing import List, Optional

from models import MarketCycle, MarketSnapshot, Pattern, Review, Theme, Trade

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "data", "trading.db")


def _now() -> str:
    return _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class Store:
    def __init__(self, db_path: str = DB_PATH):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False, timeout=10)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA synchronous=NORMAL")
        self._lock = threading.RLock()
        self._init_schema()

    # ------------------------------------------------------------ 建表 ----
    def _init_schema(self) -> None:
        with self._lock:
            cur = self.conn.cursor()
            cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS patterns (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT NOT NULL UNIQUE,
                market      TEXT,
                timeframe   TEXT,
                setup_desc  TEXT,
                entry_rule  TEXT,
                stop_rule   TEXT,
                target_rule TEXT,
                position_rule TEXT,
                invalid_rule  TEXT,
                notes       TEXT,
                tags        TEXT,
                created_at  TEXT,
                updated_at  TEXT
            );

            CREATE TABLE IF NOT EXISTS trades (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                trade_date   TEXT NOT NULL,
                code         TEXT NOT NULL,
                name         TEXT,
                side         TEXT,
                pattern_name TEXT,
                price        REAL,
                quantity     INTEGER,
                amount       REAL,
                status       TEXT,
                pnl          REAL,
                pnl_pct      REAL,
                follow_plan  INTEGER,
                reason       TEXT,
                deviation    TEXT
            );

            CREATE TABLE IF NOT EXISTS reviews (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                trade_date     TEXT NOT NULL UNIQUE,
                market_context TEXT,
                plan           TEXT,
                execution      TEXT,
                deviation      TEXT,
                emotion        TEXT,
                grade          TEXT,
                lessons        TEXT,
                sh_index       TEXT,
                sz_index       TEXT,
                cyb_index      TEXT,
                kc50_index     TEXT,
                turnover       TEXT,
                turnover_change TEXT,
                up_count       TEXT,
                down_count     TEXT,
                limit_up       TEXT,
                limit_down     TEXT,
                style          TEXT,
                leading_sectors TEXT,
                lagging_sectors TEXT,
                phase_note     TEXT,
                raw_text       TEXT,
                move_direction TEXT,
                driver         TEXT,
                catalyst       TEXT,
                root_cause     TEXT,
                sustainability TEXT,
                cycle_phase    TEXT,
                is_retreat     INTEGER DEFAULT 0,
                max_board           TEXT,
                board_count         TEXT,
                broken_rate         TEXT,
                limit_up_premium    TEXT,
                leader_state        TEXT,
                emotion_stage       TEXT,
                big_loss_count      TEXT,
                board_ladder        TEXT,
                limit_down_board    TEXT,
                prev_forecast       TEXT,
                today_actual        TEXT,
                verdict             TEXT,
                error_reason        TEXT,
                next_index_view     TEXT,
                next_focus          TEXT,
                next_buy_rule       TEXT,
                next_abandon_rule   TEXT,
                next_risk           TEXT,
                next_position_plan  TEXT,
                total_position      TEXT,
                available_cash      TEXT,
                holdings            TEXT,
                completed      INTEGER DEFAULT 0,
                created_at     TEXT,
                updated_at     TEXT
            );

            CREATE TABLE IF NOT EXISTS market_snapshots (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                trade_date      TEXT NOT NULL UNIQUE,
                sh_index        REAL,
                sz_index        REAL,
                cyb_index       REAL,
                kc50_index      REAL,
                turnover        REAL,
                turnover_change REAL,
                up_count        INTEGER,
                down_count      INTEGER,
                limit_up        INTEGER,
                limit_down      INTEGER,
                style           TEXT,
                leading_sectors TEXT,
                lagging_sectors TEXT,
                market_phase    TEXT,
                phase_note      TEXT,
                trend_year      TEXT,
                trend_month     TEXT,
                trend_week      TEXT,
                trend_day       TEXT,
                trend_year_from TEXT,
                trend_year_note TEXT,
                trend_month_from TEXT,
                trend_month_note TEXT,
                trend_week_from TEXT,
                trend_week_note TEXT,
                trend_day_from  TEXT,
                trend_day_note  TEXT,
                trend_month_stage TEXT,
                trend_week_stage  TEXT,
                trend_day_stage   TEXT,
                trend_month_segments TEXT,
                trend_week_segments  TEXT,
                trend_day_segments   TEXT,
                raw_text        TEXT,
                created_at      TEXT,
                updated_at      TEXT
            );

            CREATE TABLE IF NOT EXISTS themes (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                name          TEXT NOT NULL,
                start_date    TEXT,
                scale         TEXT,
                drive         TEXT,
                stage         TEXT,
                note          TEXT,
                breakout_date TEXT,
                peak_date     TEXT,
                fade_date     TEXT,
                trend         TEXT,
                relation      TEXT,
                cycle_id      TEXT,
                strength      INTEGER DEFAULT 0,
                stocks        TEXT,
                vitality      TEXT,
                leader_height TEXT,
                ladder_health TEXT,
                volume_trend  TEXT,
                divergence    TEXT,
                vitality_note TEXT,
                created_at    TEXT,
                updated_at    TEXT
            );

            CREATE TABLE IF NOT EXISTS market_cycles (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                start_date  TEXT NOT NULL,
                end_date    TEXT,
                basis       TEXT,
                conviction  TEXT,
                note        TEXT,
                month_note  TEXT,
                week_note   TEXT,
                day_note    TEXT,
                created_at  TEXT,
                updated_at  TEXT
            );

            CREATE INDEX IF NOT EXISTS idx_mcycles_start ON market_cycles(start_date);
            CREATE INDEX IF NOT EXISTS idx_trades_date ON trades(trade_date);
            CREATE INDEX IF NOT EXISTS idx_trades_code ON trades(code);
            CREATE INDEX IF NOT EXISTS idx_trades_pattern ON trades(pattern_name);
            """
        )
        self.conn.commit()
        self._migrate()

    def _migrate(self) -> None:
        """对旧库做增量迁移，保证新字段存在。"""
        with self._lock:
            cols = [r[1] for r in self.conn.execute("PRAGMA table_info(reviews)").fetchall()]
            for col in ("sh_index", "sz_index", "cyb_index", "kc50_index",
                        "turnover", "turnover_change", "up_count", "down_count",
                        "limit_up", "limit_down", "style", "leading_sectors",
                        "lagging_sectors", "phase_note", "raw_text"):
                if col not in cols:
                    self.conn.execute(
                        f"ALTER TABLE reviews ADD COLUMN {col} TEXT DEFAULT ''")
            if "completed" not in cols:
                self.conn.execute(
                    "ALTER TABLE reviews ADD COLUMN completed INTEGER DEFAULT 0")
            for col in ("move_direction", "driver", "catalyst", "root_cause",
                        "sustainability", "cycle_phase"):
                if col not in cols:
                    self.conn.execute(
                        f"ALTER TABLE reviews ADD COLUMN {col} TEXT DEFAULT ''")
            if "is_retreat" not in cols:
                self.conn.execute(
                    "ALTER TABLE reviews ADD COLUMN is_retreat INTEGER DEFAULT 0")
            for col in ("max_board", "board_count", "broken_rate", "limit_up_premium",
                        "leader_state", "emotion_stage", "big_loss_count",
                        "board_ladder", "limit_down_board",
                        "prev_forecast", "today_actual", "verdict", "error_reason",
                        "next_index_view", "next_focus", "next_buy_rule",
                        "next_abandon_rule", "next_risk", "next_position_plan",
                        "total_position", "available_cash", "holdings"):
                if col not in cols:
                    self.conn.execute(
                        f"ALTER TABLE reviews ADD COLUMN {col} TEXT DEFAULT ''")
            self.conn.commit()

            scols = [r[1] for r in self.conn.execute(
                "PRAGMA table_info(market_snapshots)").fetchall()]
            for col in ("trend_year", "trend_month", "trend_week", "trend_day"):
                if col not in scols:
                    self.conn.execute(
                        f"ALTER TABLE market_snapshots ADD COLUMN {col} TEXT DEFAULT ''")
            for col in ("trend_year_from", "trend_year_note",
                        "trend_month_from", "trend_month_note",
                        "trend_week_from", "trend_week_note",
                        "trend_day_from", "trend_day_note",
                        "trend_month_stage", "trend_week_stage", "trend_day_stage",
                        "trend_month_segments", "trend_week_segments",
                        "trend_day_segments"):
                if col not in scols:
                    self.conn.execute(
                        f"ALTER TABLE market_snapshots ADD COLUMN {col} TEXT DEFAULT ''")
            self.conn.commit()

            tcols = [r[1] for r in self.conn.execute("PRAGMA table_info(themes)").fetchall()]
            for col in ("breakout_date", "peak_date", "fade_date", "trend",
                        "relation", "cycle_id"):
                if col not in tcols:
                    self.conn.execute(
                        f"ALTER TABLE themes ADD COLUMN {col} TEXT DEFAULT ''")
            for col in ("stocks", "vitality", "leader_height", "ladder_health",
                        "volume_trend", "divergence", "vitality_note"):
                if col not in tcols:
                    self.conn.execute(
                        f"ALTER TABLE themes ADD COLUMN {col} TEXT DEFAULT ''")
            for col in ("lifecycle", "phases", "market_pos", "linkage_note",
                        "market_env", "env_impact"):
                if col not in tcols:
                    self.conn.execute(
                        f"ALTER TABLE themes ADD COLUMN {col} TEXT DEFAULT ''")
            if "run_days" not in tcols:
                self.conn.execute(
                    "ALTER TABLE themes ADD COLUMN run_days INTEGER DEFAULT 0")
            if "strength" not in tcols:
                self.conn.execute(
                    "ALTER TABLE themes ADD COLUMN strength INTEGER DEFAULT 0")
            self.conn.commit()

    # ------------------------------------------------------------ 模式 ----
    def add_pattern(self, p: Pattern) -> int:
        now = _now()
        with self._lock:
            cur = self.conn.execute(
                """INSERT INTO patterns (name, market, timeframe, setup_desc, entry_rule,
                   stop_rule, target_rule, position_rule, invalid_rule, notes, tags,
                   stocks, vitality, leader_height, ladder_health, volume_trend,
                   divergence, vitality_note, created_at, updated_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (p.name, p.market, p.timeframe, p.setup_desc, p.entry_rule, p.stop_rule,
                 p.target_rule, p.position_rule, p.invalid_rule, p.notes, p.tags,
                 p.stocks, p.vitality, p.leader_height, p.ladder_health,
                 p.volume_trend, p.divergence, p.vitality_note, now, now),
            )
            self.conn.commit()
            return cur.lastrowid

    def update_pattern(self, p: Pattern) -> None:
        with self._lock:
            self.conn.execute(
                """UPDATE patterns SET market=?, timeframe=?, setup_desc=?, entry_rule=?,
                   stop_rule=?, target_rule=?, position_rule=?, invalid_rule=?, notes=?,
                   tags=?, stocks=?, vitality=?, leader_height=?, ladder_health=?,
                   volume_trend=?, divergence=?, vitality_note=?, updated_at=? WHERE name=?""",
                (p.market, p.timeframe, p.setup_desc, p.entry_rule, p.stop_rule,
                 p.target_rule, p.position_rule, p.invalid_rule, p.notes, p.tags,
                 p.stocks, p.vitality, p.leader_height, p.ladder_health,
                 p.volume_trend, p.divergence, p.vitality_note, _now(), p.name),
            )
            self.conn.commit()

    def get_pattern(self, name: str) -> Optional[Pattern]:
        with self._lock:
            row = self.conn.execute("SELECT * FROM patterns WHERE name=?", (name,)).fetchone()
        return self._row_to_pattern(row) if row else None

    def list_patterns(self, keyword: str = "") -> List[Pattern]:
        with self._lock:
            if keyword:
                kw = f"%{keyword}%"
                rows = self.conn.execute(
                    "SELECT * FROM patterns WHERE name LIKE ? OR setup_desc LIKE ? "
                    "OR tags LIKE ? OR notes LIKE ? ORDER BY name",
                    (kw, kw, kw, kw),
                ).fetchall()
            else:
                rows = self.conn.execute("SELECT * FROM patterns ORDER BY name").fetchall()
        return [self._row_to_pattern(r) for r in rows]

    def delete_pattern(self, name: str) -> int:
        with self._lock:
            cur = self.conn.execute("DELETE FROM patterns WHERE name=?", (name,))
            self.conn.commit()
            return cur.rowcount

    # ------------------------------------------------------------ 交易 ----
    def add_trade(self, t: Trade) -> int:
        if t.amount == 0 and t.price and t.quantity:
            t.amount = round(t.price * t.quantity, 2)
        with self._lock:
            cur = self.conn.execute(
                """INSERT INTO trades (trade_date, code, name, side, pattern_name, price,
                   quantity, amount, status, pnl, pnl_pct, follow_plan, reason, deviation)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (t.trade_date, t.code, t.name, t.side, t.pattern_name, t.price, t.quantity,
                 t.amount, t.status, t.pnl, t.pnl_pct, int(t.follow_plan), t.reason,
                 t.deviation),
            )
            self.conn.commit()
            return cur.lastrowid

    def list_trades(self, trade_date: str = "", code: str = "",
                    pattern_name: str = "") -> List[Trade]:
        sql = "SELECT * FROM trades WHERE 1=1"
        args: list = []
        if trade_date:
            sql += " AND trade_date=?"
            args.append(trade_date)
        if code:
            sql += " AND code=?"
            args.append(code)
        if pattern_name:
            sql += " AND pattern_name=?"
            args.append(pattern_name)
        sql += " ORDER BY trade_date DESC, id DESC"
        with self._lock:
            rows = self.conn.execute(sql, args).fetchall()
        return [self._row_to_trade(r) for r in rows]

    def delete_trade(self, trade_id: int) -> int:
        with self._lock:
            cur = self.conn.execute("DELETE FROM trades WHERE id=?", (trade_id,))
            self.conn.commit()
            return cur.rowcount

    # ------------------------------------------------------------ 复盘 ----
    def add_review(self, r: Review) -> int:
        now = _now()
        with self._lock:
            cur = self.conn.execute(
                """INSERT INTO reviews (trade_date, market_context, plan, execution,
                   deviation, emotion, grade, lessons,
                   sh_index, sz_index, cyb_index, kc50_index,
                   turnover, turnover_change, up_count, down_count, limit_up, limit_down,
                   style, leading_sectors, lagging_sectors, phase_note, raw_text,
                   move_direction, driver, catalyst,
                   root_cause, sustainability, cycle_phase, is_retreat,
                   max_board, board_count, broken_rate, limit_up_premium, leader_state,
                   emotion_stage, big_loss_count, board_ladder, limit_down_board,
                   prev_forecast, today_actual, verdict,
                   error_reason, next_index_view, next_focus, next_buy_rule,
                   next_abandon_rule, next_risk, next_position_plan,
                   total_position, available_cash, holdings, completed,
                   created_at, updated_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (r.trade_date, r.market_context, r.plan, r.execution, r.deviation,
                 r.emotion, r.grade, r.lessons,
                 r.sh_index, r.sz_index, r.cyb_index, r.kc50_index,
                 r.turnover, r.turnover_change, r.up_count, r.down_count,
                 r.limit_up, r.limit_down,
                 r.style, r.leading_sectors, r.lagging_sectors, r.phase_note, r.raw_text,
                 r.move_direction, r.driver, r.catalyst,
                 r.root_cause, r.sustainability, r.cycle_phase, int(r.is_retreat),
                 r.max_board, r.board_count, r.broken_rate, r.limit_up_premium,
                 r.leader_state, r.emotion_stage, r.big_loss_count,
                 r.board_ladder, r.limit_down_board,
                 r.prev_forecast, r.today_actual, r.verdict, r.error_reason,
                 r.next_index_view, r.next_focus, r.next_buy_rule, r.next_abandon_rule,
                 r.next_risk, r.next_position_plan,
                 r.total_position, r.available_cash, r.holdings,
                 int(r.completed), now, now),
            )
            self.conn.commit()
            return cur.lastrowid

    def update_review(self, r: Review) -> None:
        with self._lock:
            self.conn.execute(
                """UPDATE reviews SET market_context=?, plan=?, execution=?, deviation=?,
                   emotion=?, grade=?, lessons=?,
                   sh_index=?, sz_index=?, cyb_index=?, kc50_index=?,
                   turnover=?, turnover_change=?, up_count=?, down_count=?,
                   limit_up=?, limit_down=?,
                   style=?, leading_sectors=?, lagging_sectors=?, phase_note=?, raw_text=?,
                   move_direction=?, driver=?, catalyst=?,
                   root_cause=?, sustainability=?, cycle_phase=?, is_retreat=?,
                   max_board=?, board_count=?, broken_rate=?, limit_up_premium=?,
                   leader_state=?, emotion_stage=?, big_loss_count=?,
                   board_ladder=?, limit_down_board=?,
                   prev_forecast=?, today_actual=?, verdict=?, error_reason=?,
                   next_index_view=?, next_focus=?, next_buy_rule=?, next_abandon_rule=?,
                   next_risk=?, next_position_plan=?,
                   total_position=?, available_cash=?, holdings=?,
                   completed=?, updated_at=? WHERE trade_date=?""",
                (r.market_context, r.plan, r.execution, r.deviation, r.emotion, r.grade,
                 r.lessons,
                 r.sh_index, r.sz_index, r.cyb_index, r.kc50_index,
                 r.turnover, r.turnover_change, r.up_count, r.down_count,
                 r.limit_up, r.limit_down,
                 r.style, r.leading_sectors, r.lagging_sectors, r.phase_note, r.raw_text,
                 r.move_direction, r.driver, r.catalyst, r.root_cause,
                 r.sustainability, r.cycle_phase, int(r.is_retreat),
                 r.max_board, r.board_count, r.broken_rate, r.limit_up_premium,
                 r.leader_state, r.emotion_stage, r.big_loss_count,
                 r.board_ladder, r.limit_down_board,
                 r.prev_forecast, r.today_actual, r.verdict, r.error_reason,
                 r.next_index_view, r.next_focus, r.next_buy_rule, r.next_abandon_rule,
                 r.next_risk, r.next_position_plan,
                 r.total_position, r.available_cash, r.holdings,
                 int(r.completed), _now(), r.trade_date),
            )
            self.conn.commit()

    def get_review(self, trade_date: str) -> Optional[Review]:
        with self._lock:
            row = self.conn.execute(
                "SELECT * FROM reviews WHERE trade_date=?", (trade_date,)
            ).fetchone()
        return self._row_to_review(row) if row else None

    def previous_review(self, trade_date: str) -> Optional[Review]:
        """取早于指定日期的上一条复盘。"""
        with self._lock:
            row = self.conn.execute(
                "SELECT * FROM reviews WHERE trade_date < ? ORDER BY trade_date DESC LIMIT 1",
                (trade_date,),
            ).fetchone()
        return self._row_to_review(row) if row else None

    def list_reviews(self, limit: int = 50) -> List[Review]:
        with self._lock:
            rows = self.conn.execute(
                "SELECT * FROM reviews ORDER BY trade_date DESC LIMIT ?", (limit,)
            ).fetchall()
        return [self._row_to_review(r) for r in rows]

    def list_reviews_between(self, start: str, end: str) -> List[Review]:
        with self._lock:
            rows = self.conn.execute(
                """SELECT * FROM reviews WHERE trade_date >= ? AND trade_date <= ?
                   ORDER BY trade_date ASC""",
                (start, end),
            ).fetchall()
        return [self._row_to_review(r) for r in rows]

    # -------------------------------------------------------- 大盘快照 ----
    def get_snapshot(self, trade_date: str) -> Optional[MarketSnapshot]:
        with self._lock:
            row = self.conn.execute(
                "SELECT * FROM market_snapshots WHERE trade_date=?", (trade_date,)
            ).fetchone()
        return self._row_to_snapshot(row) if row else None

    def recent_snapshots(self, before: str = "") -> List[MarketSnapshot]:
        """按日期倒序取快照，供题材分析时读取当前大盘环境。"""
        with self._lock:
            if before:
                rows = self.conn.execute(
                    "SELECT * FROM market_snapshots WHERE trade_date <= ? "
                    "ORDER BY trade_date DESC", (before,)).fetchall()
            else:
                rows = self.conn.execute(
                    "SELECT * FROM market_snapshots ORDER BY trade_date DESC").fetchall()
        return [self._row_to_snapshot(r) for r in rows]

    def latest_trend_before(self, trade_date: str) -> Optional[MarketSnapshot]:
        """取早于指定日期、最近一条带趋势数据的快照，用于新一天继承长期趋势。"""
        with self._lock:
            row = self.conn.execute(
                """SELECT * FROM market_snapshots
                   WHERE trade_date < ?
                     AND (COALESCE(trend_month_from,'') <> ''
                       OR COALESCE(trend_month_stage,'') <> ''
                       OR COALESCE(trend_month_segments,'') <> ''
                       OR COALESCE(trend_week_from,'') <> ''
                       OR COALESCE(trend_week_stage,'') <> ''
                       OR COALESCE(trend_week_segments,'') <> ''
                       OR COALESCE(trend_day_from,'') <> ''
                       OR COALESCE(trend_day_stage,'') <> ''
                       OR COALESCE(trend_day_segments,'') <> '')
                   ORDER BY trade_date DESC LIMIT 1""",
                (trade_date,),
            ).fetchone()
        return self._row_to_snapshot(row) if row else None

    def save_snapshot(self, s: MarketSnapshot) -> int:
        """新增或更新某日大盘快照（按 trade_date 唯一）。"""
        now = _now()
        with self._lock:
            existing = self.conn.execute(
                "SELECT id FROM market_snapshots WHERE trade_date=?", (s.trade_date,)
            ).fetchone()
            if existing:
                self.conn.execute(
                    """UPDATE market_snapshots SET sh_index=?, sz_index=?, cyb_index=?,
                       kc50_index=?, turnover=?, turnover_change=?, up_count=?,
                       down_count=?, limit_up=?, limit_down=?, style=?,
                       leading_sectors=?, lagging_sectors=?, market_phase=?,
                       phase_note=?, trend_year=?, trend_month=?, trend_week=?,
                       trend_day=?, trend_year_from=?, trend_year_note=?,
                       trend_month_from=?, trend_month_note=?, trend_week_from=?,
                       trend_week_note=?, trend_day_from=?, trend_day_note=?,
                       trend_month_stage=?, trend_week_stage=?, trend_day_stage=?,
                       trend_month_segments=?, trend_week_segments=?,
                       trend_day_segments=?,
                       raw_text=?, updated_at=? WHERE trade_date=?""",
                    (s.sh_index, s.sz_index, s.cyb_index, s.kc50_index, s.turnover,
                     s.turnover_change, s.up_count, s.down_count, s.limit_up,
                     s.limit_down, s.style, s.leading_sectors, s.lagging_sectors,
                     s.market_phase, s.phase_note, s.trend_year, s.trend_month,
                     s.trend_week, s.trend_day, s.trend_year_from, s.trend_year_note,
                     s.trend_month_from, s.trend_month_note, s.trend_week_from,
                     s.trend_week_note, s.trend_day_from, s.trend_day_note,
                     s.trend_month_stage, s.trend_week_stage, s.trend_day_stage,
                     s.trend_month_segments, s.trend_week_segments,
                     s.trend_day_segments,
                     s.raw_text, now, s.trade_date),
                )
                self.conn.commit()
                return existing["id"]
            cur = self.conn.execute(
                """INSERT INTO market_snapshots (trade_date, sh_index, sz_index,
                   cyb_index, kc50_index, turnover, turnover_change, up_count,
                   down_count, limit_up, limit_down, style, leading_sectors,
                   lagging_sectors, market_phase, phase_note, trend_year,
                   trend_month, trend_week, trend_day, trend_year_from,
                   trend_year_note, trend_month_from, trend_month_note,
                   trend_week_from, trend_week_note, trend_day_from,
                   trend_day_note, trend_month_stage, trend_week_stage,
                   trend_day_stage, trend_month_segments, trend_week_segments,
                   trend_day_segments, raw_text, created_at, updated_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (s.trade_date, s.sh_index, s.sz_index, s.cyb_index, s.kc50_index,
                 s.turnover, s.turnover_change, s.up_count, s.down_count,
                 s.limit_up, s.limit_down, s.style, s.leading_sectors,
                 s.lagging_sectors, s.market_phase, s.phase_note, s.trend_year,
                 s.trend_month, s.trend_week, s.trend_day, s.trend_year_from,
                 s.trend_year_note, s.trend_month_from, s.trend_month_note,
                 s.trend_week_from, s.trend_week_note, s.trend_day_from,
                 s.trend_day_note, s.trend_month_stage, s.trend_week_stage,
                 s.trend_day_stage, s.trend_month_segments, s.trend_week_segments,
                 s.trend_day_segments, s.raw_text, now, now),
            )
            self.conn.commit()
            return cur.lastrowid

    def list_snapshots(self, limit: int = 30) -> List[MarketSnapshot]:
        with self._lock:
            rows = self.conn.execute(
                "SELECT * FROM market_snapshots ORDER BY trade_date DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [self._row_to_snapshot(r) for r in rows]

    def list_snapshots_between(self, start: str, end: str) -> List[MarketSnapshot]:
        with self._lock:
            rows = self.conn.execute(
                """SELECT * FROM market_snapshots WHERE trade_date >= ? AND trade_date <= ?
                   ORDER BY trade_date ASC""",
                (start, end),
            ).fetchall()
        return [self._row_to_snapshot(r) for r in rows]

    # ------------------------------------------------------------ 统计 ----
    def stats_by_pattern(self) -> List[dict]:
        """按模式统计交易表现：笔数、胜率、总盈亏、平均盈亏比例。"""
        with self._lock:
            rows = self.conn.execute(
                """SELECT pattern_name,
                          COUNT(*)                       AS trades,
                          SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) AS wins,
                          SUM(CASE WHEN pnl < 0 THEN 1 ELSE 0 END) AS losses,
                          COALESCE(SUM(pnl), 0)          AS total_pnl,
                          COALESCE(AVG(pnl_pct), 0)      AS avg_pnl_pct,
                          SUM(CASE WHEN follow_plan=0 THEN 1 ELSE 0 END) AS violations
                   FROM trades
                   WHERE pattern_name != ''
                   GROUP BY pattern_name
                   ORDER BY total_pnl DESC"""
            ).fetchall()
        return [dict(r) for r in rows]

    # ---------------------------------------------------------- row 转换 ----
    @staticmethod
    def _row_to_pattern(row: sqlite3.Row) -> Pattern:
        d = dict(row)
        return Pattern(
            id=d["id"], name=d["name"], market=d["market"], timeframe=d["timeframe"],
            setup_desc=d["setup_desc"], entry_rule=d["entry_rule"],
            stop_rule=d["stop_rule"], target_rule=d["target_rule"],
            position_rule=d["position_rule"], invalid_rule=d["invalid_rule"],
            notes=d["notes"], tags=d["tags"],
            stocks=d.get("stocks") or "",
            vitality=d.get("vitality") or "",
            leader_height=d.get("leader_height") or "",
            ladder_health=d.get("ladder_health") or "",
            volume_trend=d.get("volume_trend") or "",
            divergence=d.get("divergence") or "",
            vitality_note=d.get("vitality_note") or "",
            created_at=d["created_at"],
            updated_at=d["updated_at"],
        )

    @staticmethod
    def _row_to_trade(row: sqlite3.Row) -> Trade:
        d = dict(row)
        return Trade(
            id=d["id"], trade_date=d["trade_date"], code=d["code"], name=d["name"],
            side=d["side"], pattern_name=d["pattern_name"], price=d["price"],
            quantity=d["quantity"], amount=d["amount"], status=d["status"],
            pnl=d["pnl"], pnl_pct=d["pnl_pct"], follow_plan=bool(d["follow_plan"]),
            reason=d["reason"], deviation=d["deviation"],
        )

    @staticmethod
    def _row_to_review(row: sqlite3.Row) -> Review:
        d = dict(row)
        return Review(
            id=d["id"], trade_date=d["trade_date"], market_context=d["market_context"],
            plan=d["plan"], execution=d["execution"], deviation=d["deviation"],
            emotion=d["emotion"], grade=d["grade"], lessons=d["lessons"],
            sh_index=d.get("sh_index") or "", sz_index=d.get("sz_index") or "",
            cyb_index=d.get("cyb_index") or "",
            kc50_index=d.get("kc50_index") or "",
            turnover=d.get("turnover") or "",
            turnover_change=d.get("turnover_change") or "",
            up_count=d.get("up_count") or "",
            down_count=d.get("down_count") or "",
            limit_up=d.get("limit_up") or "",
            limit_down=d.get("limit_down") or "",
            style=d.get("style") or "",
            leading_sectors=d.get("leading_sectors") or "",
            lagging_sectors=d.get("lagging_sectors") or "",
            phase_note=d.get("phase_note") or "",
            raw_text=d.get("raw_text") or "",
            move_direction=d["move_direction"] or "", driver=d["driver"] or "",
            catalyst=d["catalyst"] or "", root_cause=d["root_cause"] or "",
            sustainability=d["sustainability"] or "", cycle_phase=d["cycle_phase"] or "",
            max_board=d.get("max_board") or "", board_count=d.get("board_count") or "",
            broken_rate=d.get("broken_rate") or "",
            limit_up_premium=d.get("limit_up_premium") or "",
            leader_state=d.get("leader_state") or "",
            emotion_stage=d.get("emotion_stage") or "",
            big_loss_count=d.get("big_loss_count") or "",
            board_ladder=d.get("board_ladder") or "",
            limit_down_board=d.get("limit_down_board") or "",
            prev_forecast=d.get("prev_forecast") or "",
            today_actual=d.get("today_actual") or "",
            verdict=d.get("verdict") or "",
            error_reason=d.get("error_reason") or "",
            next_index_view=d.get("next_index_view") or "",
            next_focus=d.get("next_focus") or "",
            next_buy_rule=d.get("next_buy_rule") or "",
            next_abandon_rule=d.get("next_abandon_rule") or "",
            next_risk=d.get("next_risk") or "",
            next_position_plan=d.get("next_position_plan") or "",
            total_position=d.get("total_position") or "",
            available_cash=d.get("available_cash") or "",
            holdings=d.get("holdings") or "",
            is_retreat=bool(d["is_retreat"]), completed=bool(d["completed"]),
            created_at=d["created_at"], updated_at=d["updated_at"],
        )

    @staticmethod
    def _row_to_snapshot(row: sqlite3.Row) -> MarketSnapshot:
        d = dict(row)
        return MarketSnapshot(
            id=d["id"], trade_date=d["trade_date"], sh_index=d["sh_index"],
            sz_index=d["sz_index"], cyb_index=d["cyb_index"],
            kc50_index=d["kc50_index"], turnover=d["turnover"],
            turnover_change=d["turnover_change"], up_count=d["up_count"],
            down_count=d["down_count"], limit_up=d["limit_up"],
            limit_down=d["limit_down"], style=d["style"],
            leading_sectors=d["leading_sectors"], lagging_sectors=d["lagging_sectors"],
            market_phase=d["market_phase"], phase_note=d["phase_note"],
            trend_year=d["trend_year"], trend_month=d["trend_month"],
            trend_week=d["trend_week"], trend_day=d["trend_day"],
            trend_year_from=d["trend_year_from"] or "",
            trend_year_note=d["trend_year_note"] or "",
            trend_month_from=d["trend_month_from"] or "",
            trend_month_note=d["trend_month_note"] or "",
            trend_week_from=d["trend_week_from"] or "",
            trend_week_note=d["trend_week_note"] or "",
            trend_day_from=d["trend_day_from"] or "",
            trend_day_note=d["trend_day_note"] or "",
            trend_month_stage=d["trend_month_stage"] or "",
            trend_week_stage=d["trend_week_stage"] or "",
            trend_day_stage=d["trend_day_stage"] or "",
            trend_month_segments=d["trend_month_segments"] or "",
            trend_week_segments=d["trend_week_segments"] or "",
            trend_day_segments=d["trend_day_segments"] or "",
            raw_text=d["raw_text"], created_at=d["created_at"],
            updated_at=d["updated_at"],
        )

    # -------------------------------------------------------- 题材周期 ----
    def add_theme(self, t: Theme) -> int:
        now = _now()
        with self._lock:
            cur = self.conn.execute(
                """INSERT INTO themes (name, start_date, scale, drive, stage, note,
                   breakout_date, peak_date, fade_date, trend, relation, cycle_id,
                   strength, stocks, vitality, leader_height, ladder_health,
                   volume_trend, divergence, vitality_note, lifecycle, run_days,
                   phases, market_pos, linkage_note, market_env, env_impact,
                   created_at, updated_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (t.name, t.start_date, t.scale, t.drive, t.stage, t.note,
                 t.breakout_date, t.peak_date, t.fade_date, t.trend, t.relation,
                 t.cycle_id, t.strength, t.stocks, t.vitality, t.leader_height,
                 t.ladder_health, t.volume_trend, t.divergence, t.vitality_note,
                 t.lifecycle, t.run_days, t.phases, t.market_pos, t.linkage_note,
                 t.market_env, t.env_impact, now, now),
            )
            self.conn.commit()
            return cur.lastrowid

    def update_theme(self, t: Theme) -> None:
        with self._lock:
            self.conn.execute(
                """UPDATE themes SET name=?, start_date=?, scale=?, drive=?, stage=?,
                   note=?, breakout_date=?, peak_date=?, fade_date=?, trend=?,
                   relation=?, cycle_id=?, strength=?, stocks=?, vitality=?,
                   leader_height=?, ladder_health=?, volume_trend=?, divergence=?,
                   vitality_note=?, lifecycle=?, run_days=?, phases=?, market_pos=?,
                   linkage_note=?, market_env=?, env_impact=?, updated_at=? WHERE id=?""",
                (t.name, t.start_date, t.scale, t.drive, t.stage, t.note,
                 t.breakout_date, t.peak_date, t.fade_date, t.trend, t.relation,
                 t.cycle_id, t.strength, t.stocks, t.vitality, t.leader_height,
                 t.ladder_health, t.volume_trend, t.divergence, t.vitality_note,
                 t.lifecycle, t.run_days, t.phases, t.market_pos, t.linkage_note,
                 t.market_env, t.env_impact, _now(), t.id),
            )
            self.conn.commit()

    def get_theme(self, theme_id: int) -> Optional[Theme]:
        with self._lock:
            row = self.conn.execute("SELECT * FROM themes WHERE id=?", (theme_id,)).fetchone()
        return self._row_to_theme(row) if row else None

    def list_themes(self) -> List[Theme]:
        with self._lock:
            rows = self.conn.execute(
                "SELECT * FROM themes ORDER BY start_date DESC, id DESC").fetchall()
        return [self._row_to_theme(r) for r in rows]

    def delete_theme(self, theme_id: int) -> int:
        with self._lock:
            cur = self.conn.execute("DELETE FROM themes WHERE id=?", (theme_id,))
            self.conn.commit()
            return cur.rowcount

    @staticmethod
    def _row_to_theme(row: sqlite3.Row) -> Theme:
        d = dict(row)
        return Theme(
            id=d["id"], name=d["name"], start_date=d["start_date"],
            scale=d["scale"], drive=d["drive"], stage=d["stage"],
            note=d["note"], breakout_date=d["breakout_date"] or "",
            peak_date=d["peak_date"] or "", fade_date=d["fade_date"] or "",
            trend=d["trend"] or "", relation=d["relation"] or "",
            cycle_id=d["cycle_id"] or "", strength=d["strength"] or 0,
            stocks=d["stocks"] or "", vitality=d["vitality"] or "",
            leader_height=d["leader_height"] or "", ladder_health=d["ladder_health"] or "",
            volume_trend=d["volume_trend"] or "", divergence=d["divergence"] or "",
            vitality_note=d["vitality_note"] or "",
            lifecycle=d.get("lifecycle") or "", run_days=d.get("run_days") or 0,
            phases=d.get("phases") or "", market_pos=d.get("market_pos") or "",
            linkage_note=d.get("linkage_note") or "",
            market_env=d.get("market_env") or "",
            env_impact=d.get("env_impact") or "",
            created_at=d["created_at"], updated_at=d["updated_at"],
        )

    # -------------------------------------------------------- 行情周期 ----
    def add_cycle(self, c: MarketCycle) -> int:
        now = _now()
        with self._lock:
            cur = self.conn.execute(
                """INSERT INTO market_cycles (start_date, end_date, basis, conviction,
                   note, month_note, week_note, day_note, created_at, updated_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (c.start_date, c.end_date, c.basis, c.conviction, c.note,
                 c.month_note, c.week_note, c.day_note, now, now),
            )
            self.conn.commit()
            return cur.lastrowid

    def update_cycle(self, c: MarketCycle) -> None:
        with self._lock:
            self.conn.execute(
                """UPDATE market_cycles SET start_date=?, end_date=?, basis=?,
                   conviction=?, note=?, month_note=?, week_note=?, day_note=?,
                   updated_at=? WHERE id=?""",
                (c.start_date, c.end_date, c.basis, c.conviction, c.note,
                 c.month_note, c.week_note, c.day_note, _now(), c.id),
            )
            self.conn.commit()

    def get_cycle(self, cycle_id: int) -> Optional[MarketCycle]:
        with self._lock:
            row = self.conn.execute(
                "SELECT * FROM market_cycles WHERE id=?", (cycle_id,)).fetchone()
        return self._row_to_cycle(row) if row else None

    def list_cycles(self) -> List[MarketCycle]:
        with self._lock:
            rows = self.conn.execute(
                "SELECT * FROM market_cycles ORDER BY start_date DESC, id DESC").fetchall()
        return [self._row_to_cycle(r) for r in rows]

    def cycle_at(self, date: str) -> Optional[MarketCycle]:
        """查询某日期落在哪个行情周期，找不到返回 None。"""
        with self._lock:
            row = self.conn.execute(
                """SELECT * FROM market_cycles
                   WHERE start_date <= ?
                     AND (end_date IS NULL OR end_date = '' OR end_date >= ?)
                   ORDER BY start_date DESC LIMIT 1""",
                (date, date),
            ).fetchone()
        return self._row_to_cycle(row) if row else None

    def delete_cycle(self, cycle_id: int) -> int:
        with self._lock:
            cur = self.conn.execute("DELETE FROM market_cycles WHERE id=?", (cycle_id,))
            self.conn.commit()
            return cur.rowcount

    @staticmethod
    def _row_to_cycle(row: sqlite3.Row) -> MarketCycle:
        d = dict(row)
        return MarketCycle(
            id=d["id"], start_date=d["start_date"] or "", end_date=d["end_date"] or "",
            basis=d["basis"] or "", conviction=d["conviction"] or "",
            note=d["note"] or "", month_note=d["month_note"] or "",
            week_note=d["week_note"] or "", day_note=d["day_note"] or "",
            created_at=d["created_at"] or "", updated_at=d["updated_at"] or "",
        )

    def close(self) -> None:
        self.conn.close()