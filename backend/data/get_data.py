"""Eastmoney fetcher plus local market-data read/write service."""

from __future__ import annotations

from datetime import date, datetime, timedelta
import json
from urllib import error, parse, request

from database.repositories import MarketDataRepository


class MarketDataError(RuntimeError):
    """Raised when market data cannot be fetched or parsed."""


class EastmoneyFetcher:
    """Fetch historical kline data from Eastmoney."""

    _KLINE_URL = "https://push2his.eastmoney.com/api/qt/stock/kline/get"
    _HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        )
    }
    _PERIOD_MAP = {
        "day": "101",
        "daily": "101",
        "d": "101",
        "week": "102",
        "weekly": "102",
        "w": "102",
        "month": "103",
        "monthly": "103",
        "m": "103",
    }
    _ADJUST_MAP = {
        "none": "0",
        "raw": "0",
        "0": "0",
        "qfq": "1",
        "forward": "1",
        "pre": "1",
        "1": "1",
        "hfq": "2",
        "backward": "2",
        "post": "2",
        "2": "2",
    }
    _ADJUST_LABEL_MAP = {
        "0": "none",
        "1": "qfq",
        "2": "hfq",
    }

    def fetch_stock_data(self, symbol, start_date=None, end_date=None, limit=200, period="day", adjust="none"):
        """Return normalized historical rows plus source metadata."""
        normalized_symbol, secid, market = self._normalize_symbol(symbol)
        limit = max(1, min(int(limit), 5000))
        klt = self._normalize_period(period)
        fqt = self._normalize_adjust(adjust)
        beg, end = self._resolve_date_range(start_date=start_date, end_date=end_date, limit=limit)

        params = {
            "fields1": "f1,f2,f3,f4,f5,f6",
            "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61",
            "ut": "fa5fd1943c7b386f172d6893dbfba10b",
            "klt": klt,
            "fqt": fqt,
            "beg": beg,
            "end": end,
            "secid": secid,
            "rtntype": "6",
        }

        response_data = self._fetch_json(self._KLINE_URL, params=params)
        payload = response_data.get("data") if isinstance(response_data, dict) else None
        if not isinstance(payload, dict):
            raise MarketDataError("Eastmoney returned an empty payload.")

        raw_klines = payload.get("klines")
        if not isinstance(raw_klines, list):
            raise MarketDataError(f"No historical data returned for symbol '{normalized_symbol}'.")

        rows = [self._parse_kline_row(normalized_symbol, item) for item in raw_klines]
        rows.sort(key=lambda row: row["trade_date"])

        if limit:
            rows = rows[-limit:]

        return rows, {
            "symbol": normalized_symbol,
            "name": payload.get("name") or normalized_symbol,
            "market": market,
            "period": self._period_label(klt),
            "adjust": self._ADJUST_LABEL_MAP[fqt],
            "secid": secid,
        }

    def healthcheck(self):
        """Return provider connectivity for the market data backend."""
        status = {
            "configured": True,
            "connected": False,
            "provider": "eastmoney",
            "mode": "external_http",
        }

        try:
            _, meta = self.fetch_stock_data(symbol="000001.SZ", limit=1)
            status["connected"] = True
            status["symbolProbe"] = meta["symbol"]
        except Exception as exc:
            status["error"] = str(exc)

        return status

    def _fetch_json(self, base_url, params):
        query = parse.urlencode(params)
        req = request.Request(url=f"{base_url}?{query}", headers=self._HEADERS, method="GET")

        try:
            with request.urlopen(req, timeout=20) as resp:
                payload = resp.read().decode("utf-8")
        except error.HTTPError as exc:
            raise MarketDataError(f"Eastmoney request failed with HTTP {exc.code}.") from exc
        except error.URLError as exc:
            raise MarketDataError(f"Eastmoney request failed: {exc.reason}") from exc
        except TimeoutError as exc:
            raise MarketDataError("Eastmoney request timed out.") from exc

        try:
            parsed = json.loads(payload)
        except json.JSONDecodeError as exc:
            raise MarketDataError("Eastmoney returned non-JSON data.") from exc

        if parsed.get("rc") not in (0, None):
            raise MarketDataError(parsed.get("message") or "Eastmoney returned an error response.")

        return parsed

    def _normalize_symbol(self, symbol):
        raw = str(symbol or "").strip().upper()
        if not raw:
            raise ValueError("symbol is required")

        compact = raw.replace(" ", "")
        market = None
        code = None

        if "." in compact:
            left, right = compact.split(".", 1)
            if left in {"SH", "SZ", "BJ"} and right.isdigit():
                market = left
                code = right
            elif right in {"SH", "SZ", "BJ"} and left.isdigit():
                market = right
                code = left
        elif compact[:2] in {"SH", "SZ", "BJ"} and compact[2:].isdigit():
            market = compact[:2]
            code = compact[2:]
        elif compact.isdigit():
            code = compact

        if not code:
            raise ValueError(
                "symbol format is invalid. Use forms like 600519, 000001.SZ, or SH600519."
            )

        if market is None:
            market = self._infer_market(code)

        secid_market = "1" if market == "SH" else "0"
        return f"{code}.{market}", f"{secid_market}.{code}", market

    def _infer_market(self, code):
        if len(code) != 6:
            raise ValueError("symbol must be a 6-digit stock code when market is omitted.")

        if code.startswith(("5", "6", "9")):
            return "SH"
        if code.startswith(("0", "1", "2", "3")):
            return "SZ"
        if code.startswith(("4", "8")):
            return "BJ"
        raise ValueError("Unable to infer market from symbol. Please use forms like 600519.SH.")

    def _normalize_period(self, period):
        raw = str(period or "day").strip().lower()
        klt = self._PERIOD_MAP.get(raw)
        if not klt:
            raise ValueError("period must be one of: day, week, month")
        return klt

    def _normalize_adjust(self, adjust):
        raw = str(adjust or "none").strip().lower()
        fqt = self._ADJUST_MAP.get(raw)
        if not fqt:
            raise ValueError("adjust must be one of: none, qfq, hfq")
        return fqt

    def _resolve_date_range(self, start_date=None, end_date=None, limit=200):
        end = self._normalize_date(end_date) if end_date else date.today()
        if start_date:
            start = self._normalize_date(start_date)
        else:
            lookback_days = max(365, min(limit * 3, 3650))
            start = end - timedelta(days=lookback_days)

        if start > end:
            raise ValueError("start_date cannot be later than end_date")

        return start.strftime("%Y%m%d"), end.strftime("%Y%m%d")

    def normalize_date(self, value):
        """Expose date parsing for callers that need DB queries."""
        return self._normalize_date(value)

    def _normalize_date(self, value):
        text = str(value or "").strip()
        if not text:
            raise ValueError("date cannot be empty")

        normalized = text.replace("-", "").replace("/", "")
        if len(normalized) != 8 or not normalized.isdigit():
            raise ValueError("date must use YYYY-MM-DD or YYYYMMDD format")

        try:
            return datetime.strptime(normalized, "%Y%m%d").date()
        except ValueError as exc:
            raise ValueError(f"invalid date: {value}") from exc

    def _parse_kline_row(self, symbol, raw_line):
        parts = str(raw_line).split(",")
        if len(parts) < 11:
            raise MarketDataError("Eastmoney kline row format is invalid.")

        return {
            "trade_date": parts[0],
            "symbol": symbol,
            "open": self._to_number(parts[1]),
            "close": self._to_number(parts[2]),
            "high": self._to_number(parts[3]),
            "low": self._to_number(parts[4]),
            "volume": self._to_number(parts[5]),
            "amount": self._to_number(parts[6]),
            "amplitude": self._to_number(parts[7]),
            "change_pct": self._to_number(parts[8]),
            "change": self._to_number(parts[9]),
            "turnover_rate": self._to_number(parts[10]),
        }

    def _to_number(self, value):
        text = str(value).strip()
        if text in {"", "-", "--", "None", "null"}:
            return None

        number = float(text)
        return int(number) if number.is_integer() else number

    def _period_label(self, klt):
        for key, value in self._PERIOD_MAP.items():
            if value == klt and key in {"day", "week", "month"}:
                return key
        return "day"


class StockDataService:
    """Local market-data service: fetch, persist, and query."""

    def __init__(self, repository: MarketDataRepository):
        self._repository = repository
        self._fetcher = EastmoneyFetcher()

    def sync_stock_data(self, symbol, start_date=None, end_date=None, limit=200, period="day", adjust="none"):
        """Fetch from Eastmoney and upsert into the local database."""
        rows, meta = self._fetcher.fetch_stock_data(
            symbol=symbol,
            start_date=start_date,
            end_date=end_date,
            limit=limit,
            period=period,
            adjust=adjust,
        )
        saved_rows = self._repository.upsert_price_rows(rows=rows, meta=meta)
        return rows, meta, saved_rows

    def get_stock_data(self, symbol, start_date=None, end_date=None, limit=200, period="day", adjust="none"):
        """Sync the requested slice into DB, then read the final response from DB."""
        _, meta, saved_rows = self.sync_stock_data(
            symbol=symbol,
            start_date=start_date,
            end_date=end_date,
            limit=limit,
            period=period,
            adjust=adjust,
        )
        parsed_start = self._fetcher.normalize_date(start_date) if start_date else None
        parsed_end = self._fetcher.normalize_date(end_date) if end_date else None
        rows = self._repository.get_price_rows(
            symbol=meta["symbol"],
            start_date=parsed_start,
            end_date=parsed_end,
            limit=max(1, min(int(limit), 5000)),
            period=meta["period"],
            adjust=meta["adjust"],
        )
        return rows, meta, saved_rows

    def healthcheck(self):
        """Return upstream provider connectivity for health endpoints."""
        return self._fetcher.healthcheck()
