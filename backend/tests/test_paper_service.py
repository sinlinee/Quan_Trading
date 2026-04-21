from __future__ import annotations

import sys
from pathlib import Path
import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from database.base import Base
from database.models import (
    PaperTradingAccountRecord,
    PaperTradingEquityCurveRecord,
    PaperTradingOrderRecord,
    PaperTradingPositionRecord,
    PaperTradingTradeRecord,
)
from database.repositories import PaperTradingRepository
from services.paper_service import PaperService


class FakeMarketService:
    def __init__(self, price_map):
        self._price_map = price_map
        self.calls = []

    def get_market_data(self, symbol, start_date=None, end_date=None, limit=200, period="day", adjust="none"):
        self.calls.append(
            {
                "symbol": symbol,
                "limit": limit,
                "period": period,
                "adjust": adjust,
            }
        )
        price = self._price_map[symbol]
        return {
            "symbol": symbol,
            "data": [
                {
                    "trade_date": "2026-04-21",
                    "close": price,
                }
            ],
        }


class PaperServiceTests(unittest.TestCase):
    def test_stop_blocks_new_orders_and_reset_resumes_trading(self):
        service = PaperService()
        service.start_session({"initialCash": 10000})
        service.submit_order({"symbol": "AAPL", "side": "BUY", "quantity": 1, "price": 10, "fee": 1})

        stopped = service.stop_session()
        self.assertEqual(stopped["status"], "stopped")

        with self.assertRaisesRegex(ValueError, "stopped"):
            service.submit_order({"symbol": "AAPL", "side": "BUY", "quantity": 1, "price": 10})

        reset = service.reset_account({"initialCash": 5000})
        self.assertEqual(reset["status"], "running")

        result = service.submit_order({"symbol": "TSLA", "side": "BUY", "quantity": 2, "price": 20, "fee": 1})
        self.assertEqual(result["positions"][0]["symbol"], "TSLA")

    def test_start_session_validates_initial_cash_and_stop_is_not_idempotent(self):
        service = PaperService()

        with self.assertRaisesRegex(ValueError, "initialCash"):
            service.start_session({"initialCash": 0})

        service.start_session({"initialCash": 1000})
        service.stop_session()

        with self.assertRaisesRegex(ValueError, "already stopped"):
            service.stop_session()

    def test_healthcheck_reports_session_shape(self):
        service = PaperService()
        idle = service.healthcheck()
        self.assertEqual(idle["status"], "idle")
        self.assertFalse(idle["hasSession"])
        self.assertFalse(idle["persistenceEnabled"])

        service.start_session({"initialCash": 1000})
        running = service.healthcheck()
        self.assertEqual(running["status"], "running")
        self.assertTrue(running["hasSession"])

    def test_mark_to_market_updates_position_prices_and_account_equity(self):
        market_service = FakeMarketService({"AAPL": 15.0})
        service = PaperService(market_service=market_service)
        service.start_session({"initialCash": 1000})
        service.submit_order({"symbol": "AAPL", "side": "BUY", "quantity": 10, "price": 10, "fee": 0})

        result = service.mark_to_market()

        self.assertEqual(result["updated"][0]["symbol"], "AAPL")
        self.assertEqual(result["updated"][0]["latestPrice"], 15.0)
        self.assertEqual(result["positions"][0]["last_price"], 15.0)
        self.assertEqual(result["account"]["market_value"], 150.0)
        self.assertEqual(result["account"]["total_equity"], 1050.0)

    def test_auto_refresh_cycle_updates_status_and_calls_market_service(self):
        market_service = FakeMarketService({"AAPL": 12.0})
        service = PaperService(market_service=market_service)
        service.start_session({"initialCash": 1000})
        service.submit_order({"symbol": "AAPL", "side": "BUY", "quantity": 5, "price": 10, "fee": 0})
        service.start_auto_refresh({"intervalSec": 5, "tradingHoursOnly": False})

        service._run_auto_refresh_cycle()
        status = service.get_auto_refresh_status()
        service.stop_auto_refresh()

        self.assertTrue(status["running"])
        self.assertIsNotNone(status["lastRunAt"])
        self.assertIsNotNone(status["lastSuccessAt"])
        self.assertEqual(status["lastResult"]["updatedCount"], 1)
        self.assertEqual(market_service.calls[-1]["symbol"], "AAPL")

    def test_repository_restores_persisted_session_across_service_instances(self):
        engine = create_engine("sqlite:///:memory:", future=True)
        Base.metadata.create_all(engine)
        session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
        repository = PaperTradingRepository(session_factory)

        service_a = PaperService(repository=repository)
        service_a.start_session({"initialCash": 10000, "sessionId": "paper_persisted"})
        service_a.submit_order({"symbol": "AAPL", "side": "BUY", "quantity": 2, "price": 10, "fee": 1})
        service_a.stop_session()

        with session_factory() as db_session:
            self.assertEqual(db_session.query(PaperTradingAccountRecord).count(), 1)
            self.assertEqual(db_session.query(PaperTradingPositionRecord).count(), 1)
            self.assertEqual(db_session.query(PaperTradingOrderRecord).count(), 1)
            self.assertEqual(db_session.query(PaperTradingTradeRecord).count(), 1)
            self.assertEqual(db_session.query(PaperTradingEquityCurveRecord).count(), 2)

        service_b = PaperService(repository=repository)
        restored = service_b.get_session("paper_persisted")
        health = service_b.healthcheck()

        self.assertEqual(restored["sessionId"], "paper_persisted")
        self.assertEqual(restored["status"], "stopped")
        self.assertEqual(len(restored["orders"]), 1)
        self.assertEqual(restored["positions"][0]["symbol"], "AAPL")
        self.assertTrue(health["persistenceEnabled"])


if __name__ == "__main__":
    unittest.main()
