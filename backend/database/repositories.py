from __future__ import annotations
from copy import deepcopy
from datetime import datetime, timezone
from sqlalchemy import delete, select
from database.models import (
    PaperTradingAccountRecord,
    PaperTradingEquityCurveRecord,
    PaperTradingOrderRecord,
    PaperTradingPositionRecord,
    PaperTradingSessionRecord,
    PaperTradingTradeRecord,
    StockPriceDaily,
    TrainedModelRecord,
)


class MarketDataRepository:

    def __init__(self, session_factory):
        self._session_factory = session_factory

    def upsert_price_rows(self, rows, meta):
        """Insert or update rows for a symbol/period/adjust tuple."""
        if not rows:
            return 0

        with self._session_factory() as session:
            existing_rows = session.execute(
                select(StockPriceDaily).where(
                    StockPriceDaily.symbol == meta["symbol"],
                    StockPriceDaily.period == meta["period"],
                    StockPriceDaily.adjust == meta["adjust"],
                    StockPriceDaily.trade_date.in_([row["trade_date"] for row in rows]),
                )
            ).scalars()
            existing_map = {item.trade_date.isoformat(): item for item in existing_rows}

            for row in rows:
                trade_date = datetime.strptime(row["trade_date"], "%Y-%m-%d").date()
                record = existing_map.get(row["trade_date"])
                if record is None:
                    record = StockPriceDaily(
                        symbol=meta["symbol"],
                        name=meta.get("name"),
                        market=meta.get("market"),
                        secid=meta.get("secid"),
                        period=meta["period"],
                        adjust=meta["adjust"],
                        trade_date=trade_date,
                        source="eastmoney",
                    )
                    session.add(record)

                record.name = meta.get("name")
                record.market = meta.get("market")
                record.secid = meta.get("secid")
                record.open = row.get("open")
                record.high = row.get("high")
                record.low = row.get("low")
                record.close = row.get("close")
                record.volume = row.get("volume")
                record.amount = row.get("amount")
                record.amplitude = row.get("amplitude")
                record.change_pct = row.get("change_pct")
                record.change = row.get("change")
                record.turnover_rate = row.get("turnover_rate")

            session.commit()

        return len(rows)

    def get_price_rows(self, symbol, start_date=None, end_date=None, limit=200, period="day", adjust="none"):
        """Read rows from the local database."""
        with self._session_factory() as session:
            stmt = select(StockPriceDaily).where(
                StockPriceDaily.symbol == symbol,
                StockPriceDaily.period == period,
                StockPriceDaily.adjust == adjust,
            )

            if start_date:
                stmt = stmt.where(StockPriceDaily.trade_date >= start_date)
            if end_date:
                stmt = stmt.where(StockPriceDaily.trade_date <= end_date)

            stmt = stmt.order_by(StockPriceDaily.trade_date.desc()).limit(limit)
            rows = list(session.execute(stmt).scalars())

        rows.reverse()
        return [
            {
                "trade_date": item.trade_date.isoformat(),
                "symbol": item.symbol,
                "open": item.open,
                "high": item.high,
                "low": item.low,
                "close": item.close,
                "volume": item.volume,
                "amount": item.amount,
                "amplitude": item.amplitude,
                "change_pct": item.change_pct,
                "change": item.change,
                "turnover_rate": item.turnover_rate,
            }
            for item in rows
        ]


class TrainedModelRepository:
    """Persist and query trained-model metadata."""

    def __init__(self, session_factory):
        self._session_factory = session_factory

    def save_model_record(self, payload):
        """Insert a trained-model metadata record."""
        with self._session_factory() as session:
            record = TrainedModelRecord(**payload)
            session.add(record)
            session.commit()
            session.refresh(record)
        return record

    def get_model_record(self, model_id):
        """Load a trained-model metadata record by model id."""
        with self._session_factory() as session:
            stmt = select(TrainedModelRecord).where(TrainedModelRecord.model_id == model_id)
            return session.execute(stmt).scalar_one_or_none()


class PaperTradingRepository:
    """Persist and restore paper-trading sessions."""

    def __init__(self, session_factory):
        self._session_factory = session_factory

    def save_session(self, session_payload):
        """Insert or update both the session snapshot and normalized paper-trading tables."""
        session_id = str(session_payload.get("sessionId") or "").strip()
        account = session_payload.get("account") if isinstance(session_payload.get("account"), dict) else {}
        account_id = str(account.get("account_id") or "").strip()
        status = str(session_payload.get("status") or "running").strip().lower() or "running"
        if not session_id:
            raise ValueError("sessionId is required for persisted paper trading sessions.")
        if not account_id:
            raise ValueError("account.account_id is required for persisted paper trading sessions.")

        with self._session_factory() as session:
            stmt = select(PaperTradingSessionRecord).where(PaperTradingSessionRecord.session_id == session_id)
            record = session.execute(stmt).scalar_one_or_none()
            if record is None:
                record = PaperTradingSessionRecord(
                    session_id=session_id,
                    account_id=account_id,
                )
                session.add(record)

            record.account_id = account_id
            record.status = status
            record.session_state = deepcopy(session_payload)
            self._upsert_account(session, session_id=session_id, account_id=account_id, account=account)
            self._replace_positions(session, session_id=session_id, positions=session_payload.get("positions", []))
            self._replace_orders(session, session_id=session_id, orders=session_payload.get("orders", []))
            self._replace_trades(session, session_id=session_id, trades=session_payload.get("trades", []))
            self._replace_equity_curve(
                session,
                session_id=session_id,
                equity_curve=session_payload.get("equity_curve", []),
            )
            session.commit()
            session.refresh(record)
            return self._deserialize_session(session, record)

    def get_session(self, session_id):
        """Load a persisted paper-trading session by session id."""
        with self._session_factory() as session:
            stmt = select(PaperTradingSessionRecord).where(PaperTradingSessionRecord.session_id == session_id)
            record = session.execute(stmt).scalar_one_or_none()
            return self._deserialize_session(session, record)

    def get_latest_session(self):
        """Load the most recently updated persisted paper-trading session."""
        with self._session_factory() as session:
            stmt = select(PaperTradingSessionRecord).order_by(
                PaperTradingSessionRecord.updated_at.desc(),
                PaperTradingSessionRecord.id.desc(),
            )
            record = session.execute(stmt).scalars().first()
            return self._deserialize_session(session, record)

    def _deserialize_session(self, session, record):
        if record is None:
            return None
        account_record = session.execute(
            select(PaperTradingAccountRecord).where(PaperTradingAccountRecord.session_id == record.session_id)
        ).scalar_one_or_none()
        if account_record is None:
            return deepcopy(record.session_state or {})

        positions = list(
            session.execute(
                select(PaperTradingPositionRecord)
                .where(PaperTradingPositionRecord.session_id == record.session_id)
                .order_by(PaperTradingPositionRecord.symbol.asc(), PaperTradingPositionRecord.id.asc())
            ).scalars()
        )
        orders = list(
            session.execute(
                select(PaperTradingOrderRecord)
                .where(PaperTradingOrderRecord.session_id == record.session_id)
                .order_by(PaperTradingOrderRecord.event_time.desc(), PaperTradingOrderRecord.id.desc())
            ).scalars()
        )
        trades = list(
            session.execute(
                select(PaperTradingTradeRecord)
                .where(PaperTradingTradeRecord.session_id == record.session_id)
                .order_by(PaperTradingTradeRecord.event_time.desc(), PaperTradingTradeRecord.id.desc())
            ).scalars()
        )
        equity_curve = list(
            session.execute(
                select(PaperTradingEquityCurveRecord)
                .where(PaperTradingEquityCurveRecord.session_id == record.session_id)
                .order_by(PaperTradingEquityCurveRecord.point_index.asc(), PaperTradingEquityCurveRecord.id.asc())
            ).scalars()
        )

        legacy = deepcopy(record.session_state or {})
        return {
            "sessionId": record.session_id,
            "account": {
                "account_id": account_record.account_id,
                "initial_cash": float(account_record.initial_cash),
                "cash": float(account_record.cash),
                "market_value": float(account_record.market_value),
                "total_equity": float(account_record.total_equity),
                "pnl": float(account_record.pnl),
                "return_pct": float(account_record.return_pct),
            },
            "positions": [
                {
                    "symbol": item.symbol,
                    "quantity": int(item.quantity),
                    "avg_cost": float(item.avg_cost),
                    "last_price": float(item.last_price),
                    "market_value": float(item.market_value),
                    "unrealized_pnl": float(item.unrealized_pnl),
                }
                for item in positions
            ],
            "orders": [
                {
                    "order_id": item.order_id,
                    "symbol": item.symbol,
                    "side": item.side,
                    "order_type": item.order_type,
                    "quantity": int(item.quantity),
                    "status": item.status,
                    "price": float(item.price),
                    "created_at": self._datetime_to_iso(item.event_time),
                }
                for item in orders
            ],
            "trades": [
                {
                    "trade_id": item.trade_id,
                    "order_id": item.order_id,
                    "symbol": item.symbol,
                    "side": item.side,
                    "price": float(item.price),
                    "quantity": int(item.quantity),
                    "fee": float(item.fee),
                    "executed_at": self._datetime_to_iso(item.event_time),
                }
                for item in trades
            ],
            "equity_curve": [
                {
                    "timestamp": self._datetime_to_iso(item.event_time),
                    "equity": float(item.equity),
                }
                for item in equity_curve
            ],
            "status": record.status,
            "createdAt": legacy.get("createdAt") or self._datetime_to_iso(record.created_at),
            "updatedAt": legacy.get("updatedAt") or self._datetime_to_iso(record.updated_at),
        }

    def _upsert_account(self, session, session_id, account_id, account):
        record = session.execute(
            select(PaperTradingAccountRecord).where(PaperTradingAccountRecord.session_id == session_id)
        ).scalar_one_or_none()
        if record is None:
            record = PaperTradingAccountRecord(session_id=session_id, account_id=account_id)
            session.add(record)

        record.account_id = account_id
        record.initial_cash = float(account.get("initial_cash", 0.0) or 0.0)
        record.cash = float(account.get("cash", 0.0) or 0.0)
        record.market_value = float(account.get("market_value", 0.0) or 0.0)
        record.total_equity = float(account.get("total_equity", 0.0) or 0.0)
        record.pnl = float(account.get("pnl", 0.0) or 0.0)
        record.return_pct = float(account.get("return_pct", 0.0) or 0.0)

    def _replace_positions(self, session, session_id, positions):
        session.execute(delete(PaperTradingPositionRecord).where(PaperTradingPositionRecord.session_id == session_id))
        for item in positions or []:
            session.add(
                PaperTradingPositionRecord(
                    session_id=session_id,
                    symbol=str(item.get("symbol") or "").strip().upper(),
                    quantity=int(item.get("quantity", 0) or 0),
                    avg_cost=float(item.get("avg_cost", 0.0) or 0.0),
                    last_price=float(item.get("last_price", 0.0) or 0.0),
                    market_value=float(item.get("market_value", 0.0) or 0.0),
                    unrealized_pnl=float(item.get("unrealized_pnl", 0.0) or 0.0),
                )
            )

    def _replace_orders(self, session, session_id, orders):
        session.execute(delete(PaperTradingOrderRecord).where(PaperTradingOrderRecord.session_id == session_id))
        for item in orders or []:
            session.add(
                PaperTradingOrderRecord(
                    order_id=str(item.get("order_id") or "").strip(),
                    session_id=session_id,
                    symbol=str(item.get("symbol") or "").strip().upper(),
                    side=str(item.get("side") or "").strip().upper(),
                    order_type=str(item.get("order_type") or "MARKET").strip().upper(),
                    quantity=int(item.get("quantity", 0) or 0),
                    status=str(item.get("status") or "FILLED").strip().upper(),
                    price=float(item.get("price", 0.0) or 0.0),
                    event_time=self._parse_iso_datetime(item.get("created_at")),
                )
            )

    def _replace_trades(self, session, session_id, trades):
        session.execute(delete(PaperTradingTradeRecord).where(PaperTradingTradeRecord.session_id == session_id))
        for item in trades or []:
            session.add(
                PaperTradingTradeRecord(
                    trade_id=str(item.get("trade_id") or "").strip(),
                    order_id=str(item.get("order_id") or "").strip(),
                    session_id=session_id,
                    symbol=str(item.get("symbol") or "").strip().upper(),
                    side=str(item.get("side") or "").strip().upper(),
                    price=float(item.get("price", 0.0) or 0.0),
                    quantity=int(item.get("quantity", 0) or 0),
                    fee=float(item.get("fee", 0.0) or 0.0),
                    event_time=self._parse_iso_datetime(item.get("executed_at")),
                )
            )

    def _replace_equity_curve(self, session, session_id, equity_curve):
        session.execute(delete(PaperTradingEquityCurveRecord).where(PaperTradingEquityCurveRecord.session_id == session_id))
        for index, item in enumerate(equity_curve or []):
            session.add(
                PaperTradingEquityCurveRecord(
                    session_id=session_id,
                    point_index=index,
                    event_time=self._parse_iso_datetime(item.get("timestamp")),
                    equity=float(item.get("equity", 0.0) or 0.0),
                )
            )

    def _parse_iso_datetime(self, value):
        text = str(value or "").strip()
        if not text:
            return datetime.now(timezone.utc)
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        parsed = datetime.fromisoformat(text)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed

    def _datetime_to_iso(self, value):
        if isinstance(value, datetime):
            if value.tzinfo is None:
                value = value.replace(tzinfo=timezone.utc)
            return value.isoformat()
        return str(value or "")
