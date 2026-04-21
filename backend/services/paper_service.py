"""In-memory paper trading service for local single-machine demo mode."""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, time, timezone
import math
from threading import Event, Lock, Thread
from uuid import uuid4
from zoneinfo import ZoneInfo


def _utc_now_iso():
    return datetime.now(timezone.utc).isoformat()


class PaperService:
    """Manage a single active paper-trading session plus account state."""

    def __init__(self, repository=None, market_service=None):
        self._lock = Lock()
        self._repository = repository
        self._market_service = market_service
        self._session = None
        self._auto_refresh_thread = None
        self._auto_refresh_stop_event = None
        self._auto_refresh = {
            "running": False,
            "intervalSec": 60,
            "tradingHoursOnly": True,
            "timezone": "Asia/Shanghai",
            "markets": ["CN"],
            "lastRunAt": None,
            "lastSuccessAt": None,
            "lastError": None,
            "lastResult": None,
        }
        if self._repository is not None:
            self._session = self._repository.get_latest_session()

    def start_session(self, payload=None):
        """Create or replace the current paper-trading session."""
        payload = payload or {}
        initial_cash = float(payload.get("initial_cash", payload.get("initialCash", 1_000_000)))
        if not math.isfinite(initial_cash) or initial_cash <= 0:
            raise ValueError("initialCash must be a positive number.")
        session_id = payload.get("session_id") or payload.get("sessionId") or f"paper_{uuid4().hex[:10]}"
        account_id = payload.get("account_id") or payload.get("accountId") or "paper_default"

        session = {
            "sessionId": session_id,
            "account": {
                "account_id": account_id,
                "initial_cash": initial_cash,
                "cash": initial_cash,
                "market_value": 0.0,
                "total_equity": initial_cash,
                "pnl": 0.0,
                "return_pct": 0.0,
            },
            "positions": [],
            "orders": [],
            "trades": [],
            "equity_curve": [
                {
                    "timestamp": _utc_now_iso(),
                    "equity": initial_cash,
                }
            ],
            "status": "running",
            "createdAt": _utc_now_iso(),
            "updatedAt": _utc_now_iso(),
        }

        with self._lock:
            self._session = session
            self._persist_session_locked()

        return deepcopy(session)

    def stop_session(self):
        """Pause the active paper-trading session."""
        with self._lock:
            session = self._require_session()
            if session.get("status") == "stopped":
                raise ValueError("Paper trading session is already stopped.")
            session["status"] = "stopped"
            session["updatedAt"] = _utc_now_iso()
            self._persist_session_locked()
            return deepcopy(session)

    def reset_account(self, payload=None):
        """Reset the active account while preserving the same session id when possible."""
        payload = payload or {}
        with self._lock:
            existing = deepcopy(self._session) if self._session else None

        reset_payload = {
            "sessionId": existing["sessionId"] if existing else payload.get("sessionId"),
            "accountId": existing["account"]["account_id"] if existing else payload.get("accountId"),
            "initialCash": payload.get(
                "initialCash",
                existing["account"]["initial_cash"] if existing else 1_000_000,
            ),
        }
        return self.start_session(reset_payload)

    def get_account(self):
        """Return the current paper account snapshot."""
        with self._lock:
            session = self._require_session()
            return deepcopy(session["account"])

    def get_positions(self):
        """Return current paper positions."""
        with self._lock:
            session = self._require_session()
            return deepcopy(session["positions"])

    def get_orders(self):
        """Return submitted paper orders."""
        with self._lock:
            session = self._require_session()
            return deepcopy(session["orders"])

    def get_trades(self):
        """Return simulated fills."""
        with self._lock:
            session = self._require_session()
            return deepcopy(session["trades"])

    def get_session(self, session_id=None):
        """Return the active session or validate a requested session id."""
        with self._lock:
            session = self._require_session()
            if session_id and session["sessionId"] != session_id:
                if self._repository is not None:
                    persisted = self._repository.get_session(session_id)
                    if persisted:
                        return persisted
                raise ValueError(f"Paper session '{session_id}' not found.")
            return deepcopy(session)

    def submit_order(self, payload):
        """Create an order and immediately match it as a simplified market fill."""
        if not isinstance(payload, dict):
            raise ValueError("Order payload must be a JSON object.")

        symbol = str(payload.get("symbol", "")).strip().upper()
        side = str(payload.get("side", "")).strip().upper()
        quantity = int(payload.get("quantity", 0))
        price = float(payload.get("price", payload.get("last_price", payload.get("lastPrice", 0)) or 0))
        fee = float(payload.get("fee", 5))

        if not symbol:
            raise ValueError("symbol is required")
        if side not in {"BUY", "SELL"}:
            raise ValueError("side must be BUY or SELL")
        if quantity <= 0:
            raise ValueError("quantity must be a positive integer")
        if price <= 0:
            raise ValueError("price must be a positive number")
        if not math.isfinite(fee) or fee < 0:
            raise ValueError("fee must be a non-negative number")

        with self._lock:
            session = self._require_running_session()
            order_id = f"ord_{uuid4().hex[:10]}"
            trade_id = f"trd_{uuid4().hex[:10]}"
            account = session["account"]

            gross_amount = quantity * price
            total_cost = gross_amount + fee

            if side == "BUY" and account["cash"] < total_cost:
                raise ValueError("Insufficient cash for BUY order.")

            position = next((item for item in session["positions"] if item["symbol"] == symbol), None)
            if side == "SELL":
                current_qty = position["quantity"] if position else 0
                if current_qty < quantity:
                    raise ValueError("Cannot sell more than current position quantity.")

            order = {
                "order_id": order_id,
                "symbol": symbol,
                "side": side,
                "order_type": "MARKET",
                "quantity": quantity,
                "status": "FILLED",
                "price": price,
                "created_at": _utc_now_iso(),
            }

            trade = {
                "trade_id": trade_id,
                "order_id": order_id,
                "symbol": symbol,
                "side": side,
                "price": price,
                "quantity": quantity,
                "fee": fee,
                "executed_at": _utc_now_iso(),
            }

            if side == "BUY":
                account["cash"] -= total_cost
                if position is None:
                    position = {
                        "symbol": symbol,
                        "quantity": 0,
                        "avg_cost": 0.0,
                        "last_price": price,
                        "market_value": 0.0,
                        "unrealized_pnl": 0.0,
                    }
                    session["positions"].append(position)
                new_quantity = position["quantity"] + quantity
                weighted_cost = position["avg_cost"] * position["quantity"] + gross_amount + fee
                position["quantity"] = new_quantity
                position["avg_cost"] = weighted_cost / new_quantity
            else:
                proceeds = gross_amount - fee
                account["cash"] += proceeds
                position["quantity"] -= quantity
                position["last_price"] = price
                if position["quantity"] == 0:
                    session["positions"] = [
                        item for item in session["positions"] if item["symbol"] != symbol
                    ]

            self._refresh_positions_locked(session)
            session["orders"].insert(0, order)
            session["trades"].insert(0, trade)
            session["updatedAt"] = _utc_now_iso()
            session["equity_curve"].append(
                {"timestamp": _utc_now_iso(), "equity": session["account"]["total_equity"]}
            )
            self._persist_session_locked()

            return {
                "sessionId": session["sessionId"],
                "order": deepcopy(order),
                "trade": deepcopy(trade),
                "account": deepcopy(session["account"]),
                "positions": deepcopy(session["positions"]),
            }

    def run_strategy(self, payload):
        """Convert a strategy signal into a simplified market order."""
        if not isinstance(payload, dict):
            raise ValueError("Paper run payload must be a JSON object.")

        with self._lock:
            session = self._require_running_session()

        signal = payload.get("signal")
        symbol = str(payload.get("symbol", "AAPL")).strip().upper()
        side = str(signal or payload.get("side", "")).strip().upper()
        if side == "HOLD":
            return {
                "sessionId": session["sessionId"],
                "accepted": True,
                "message": "Signal is HOLD; no order submitted.",
            }

        order_payload = {
            "symbol": symbol,
            "side": side or "BUY",
            "quantity": payload.get("quantity", 100),
            "price": payload.get("price", payload.get("lastPrice", 100.0)),
            "fee": payload.get("fee", 5),
        }
        result = self.submit_order(order_payload)
        result["accepted"] = True
        return result

    def mark_to_market(self, payload=None):
        """Refresh current positions with latest market prices and recompute account equity."""
        payload = payload or {}
        if self._market_service is None:
            raise ValueError("Market service is unavailable for mark-to-market updates.")

        requested_symbols = self._normalize_symbol_list(payload.get("symbols") or payload.get("symbol"))
        period = str(payload.get("period", "day")).strip().lower() or "day"
        adjust = str(payload.get("adjust", "none")).strip().lower() or "none"
        append_equity_point = bool(payload.get("appendEquityPoint", True))

        with self._lock:
            session = self._require_session()
            positions = session.get("positions", [])
            if not positions:
                return {
                    "sessionId": session["sessionId"],
                    "updated": [],
                    "skipped": [],
                    "errors": [],
                    "account": deepcopy(session["account"]),
                    "positions": [],
                    "message": "No open positions to mark to market.",
                }

            target_positions = []
            for position in positions:
                symbol = str(position.get("symbol") or "").strip().upper()
                if requested_symbols and symbol not in requested_symbols:
                    continue
                target_positions.append(position)

            if not target_positions:
                raise ValueError("No matching positions found for the requested symbols.")

        updated = []
        skipped = []
        errors = []

        for position in target_positions:
            symbol = str(position.get("symbol") or "").strip().upper()
            try:
                market_response = self._market_service.get_market_data(
                    symbol=symbol,
                    limit=1,
                    period=period,
                    adjust=adjust,
                )
                latest_row = (market_response.get("data") or [])[-1]
                latest_price = float(latest_row.get("close"))
                trade_date = latest_row.get("trade_date")
            except Exception as exc:
                errors.append({"symbol": symbol, "error": str(exc)})
                continue

            with self._lock:
                session = self._require_session()
                current_position = next(
                    (item for item in session.get("positions", []) if str(item.get("symbol") or "").strip().upper() == symbol),
                    None,
                )
                if current_position is None:
                    skipped.append({"symbol": symbol, "reason": "position_closed_before_refresh"})
                    continue

                previous_price = float(current_position.get("last_price") or 0.0)
                current_position["last_price"] = latest_price
                self._refresh_positions_locked(session)
                session["updatedAt"] = _utc_now_iso()
                if append_equity_point:
                    session["equity_curve"].append(
                        {
                            "timestamp": _utc_now_iso(),
                            "equity": session["account"]["total_equity"],
                        }
                    )
                self._persist_session_locked()
                updated.append(
                    {
                        "symbol": symbol,
                        "previousPrice": previous_price,
                        "latestPrice": latest_price,
                        "tradeDate": trade_date,
                    }
                )

        with self._lock:
            session = self._require_session()
            account_snapshot = deepcopy(session["account"])
            positions_snapshot = deepcopy(session["positions"])

        return {
            "sessionId": session["sessionId"],
            "updated": updated,
            "skipped": skipped,
            "errors": errors,
            "account": account_snapshot,
            "positions": positions_snapshot,
        }

    def start_auto_refresh(self, payload=None):
        """Start a background mark-to-market loop for the active paper session."""
        payload = payload or {}
        interval_sec = max(5, int(payload.get("intervalSec", self._auto_refresh.get("intervalSec", 60)) or 60))
        trading_hours_only = bool(payload.get("tradingHoursOnly", True))
        timezone_name = str(payload.get("timezone") or "Asia/Shanghai").strip() or "Asia/Shanghai"
        markets = self._normalize_market_list(payload.get("markets") or payload.get("market") or ["CN"])

        with self._lock:
            if self._market_service is None:
                raise ValueError("Market service is unavailable for auto refresh.")
            self._require_session()
            self._stop_auto_refresh_locked(join=True)
            self._auto_refresh.update(
                {
                    "running": True,
                    "intervalSec": interval_sec,
                    "tradingHoursOnly": trading_hours_only,
                    "timezone": timezone_name,
                    "markets": markets,
                    "lastError": None,
                }
            )
            self._auto_refresh_stop_event = Event()
            self._auto_refresh_thread = Thread(
                target=self._auto_refresh_loop,
                name="paper-auto-refresh",
                daemon=True,
            )
            self._auto_refresh_thread.start()
            return deepcopy(self._auto_refresh)

    def stop_auto_refresh(self):
        """Stop the background mark-to-market loop."""
        with self._lock:
            self._stop_auto_refresh_locked(join=True)
            return deepcopy(self._auto_refresh)

    def get_auto_refresh_status(self):
        """Return the current auto-refresh runtime status."""
        with self._lock:
            return deepcopy(self._auto_refresh)

    def _require_session(self):
        if not self._session:
            if self._repository is not None:
                self._session = self._repository.get_latest_session()
        if not self._session:
            raise ValueError("Paper trading session has not been started.")
        return self._session

    def _require_running_session(self):
        session = self._require_session()
        if session.get("status") != "running":
            raise ValueError("Paper trading session is stopped. Start or reset the session before trading.")
        return session

    def _persist_session_locked(self):
        if self._repository is None or self._session is None:
            return
        self._session = self._repository.save_session(self._session)

    def healthcheck(self):
        """Return current in-memory paper-trading status."""
        with self._lock:
            session = deepcopy(self._session) if self._session else None

        return {
            "enabled": True,
            "persistenceEnabled": self._repository is not None,
            "hasSession": bool(session),
            "status": session.get("status") if session else "idle",
            "sessionId": session.get("sessionId") if session else None,
            "positionCount": len(session.get("positions", [])) if session else 0,
            "orderCount": len(session.get("orders", [])) if session else 0,
            "autoRefresh": deepcopy(self._auto_refresh),
        }

    def _auto_refresh_loop(self):
        while True:
            stop_event = self._auto_refresh_stop_event
            if stop_event is None:
                return
            if stop_event.wait(timeout=self._auto_refresh.get("intervalSec", 60)):
                return
            self._run_auto_refresh_cycle()

    def _run_auto_refresh_cycle(self):
        with self._lock:
            self._auto_refresh["lastRunAt"] = _utc_now_iso()
            should_run = self._should_run_auto_refresh_locked()
        if not should_run:
            with self._lock:
                self._auto_refresh["lastResult"] = {
                    "updated": [],
                    "skipped": [],
                    "errors": [],
                    "reason": "outside_trading_hours",
                }
            return

        try:
            result = self.mark_to_market({"appendEquityPoint": True})
        except Exception as exc:
            with self._lock:
                self._auto_refresh["lastError"] = str(exc)
                self._auto_refresh["lastResult"] = None
            return

        with self._lock:
            self._auto_refresh["lastSuccessAt"] = _utc_now_iso()
            self._auto_refresh["lastError"] = None
            self._auto_refresh["lastResult"] = {
                "updatedCount": len(result.get("updated", [])),
                "errorCount": len(result.get("errors", [])),
                "skippedCount": len(result.get("skipped", [])),
            }

    def _should_run_auto_refresh_locked(self):
        if not self._auto_refresh.get("running"):
            return False
        if not self._session or not self._session.get("positions"):
            return False
        if not self._auto_refresh.get("tradingHoursOnly", True):
            return True

        timezone_name = self._auto_refresh.get("timezone") or "Asia/Shanghai"
        markets = self._auto_refresh.get("markets") or ["CN"]
        now_local = datetime.now(ZoneInfo(timezone_name))
        if now_local.weekday() >= 5:
            return False

        if "CN" in markets and self._is_cn_trading_time(now_local.time()):
            return True
        return False

    def _stop_auto_refresh_locked(self, join):
        stop_event = self._auto_refresh_stop_event
        thread = self._auto_refresh_thread
        self._auto_refresh["running"] = False
        if stop_event is not None:
            stop_event.set()
        self._auto_refresh_stop_event = None
        self._auto_refresh_thread = None
        if join and thread is not None and thread.is_alive():
            thread.join(timeout=2)

    def _normalize_symbol_list(self, raw_value):
        if raw_value is None:
            return []
        values = raw_value if isinstance(raw_value, (list, tuple, set)) else [raw_value]
        normalized = []
        seen = set()
        for item in values:
            text = str(item or "").strip().upper()
            if not text or text in seen:
                continue
            seen.add(text)
            normalized.append(text)
        return normalized

    def _normalize_market_list(self, raw_value):
        values = raw_value if isinstance(raw_value, (list, tuple, set)) else [raw_value]
        normalized = []
        seen = set()
        for item in values:
            text = str(item or "").strip().upper()
            if not text or text in seen:
                continue
            seen.add(text)
            normalized.append(text)
        return normalized or ["CN"]

    def _is_cn_trading_time(self, now_time):
        morning_open = time(9, 30)
        morning_close = time(11, 30)
        afternoon_open = time(13, 0)
        afternoon_close = time(15, 0)
        return (
            morning_open <= now_time <= morning_close
            or afternoon_open <= now_time <= afternoon_close
        )

    def _refresh_positions_locked(self, session):
        market_value = 0.0
        for position in session["positions"]:
            position["last_price"] = float(position.get("last_price") or position.get("avg_cost") or 0.0)
            position["market_value"] = round(position["quantity"] * position["last_price"], 4)
            position["unrealized_pnl"] = round(
                (position["last_price"] - position["avg_cost"]) * position["quantity"],
                4,
            )
            market_value += position["market_value"]

        account = session["account"]
        account["market_value"] = round(market_value, 4)
        account["total_equity"] = round(account["cash"] + market_value, 4)
        account["pnl"] = round(account["total_equity"] - account["initial_cash"], 4)
        account["return_pct"] = round(
            (account["pnl"] / account["initial_cash"]) * 100 if account["initial_cash"] else 0.0,
            4,
        )
