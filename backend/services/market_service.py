"""Market data service built on top of Eastmoney and PostgreSQL persistence."""

from data.get_data import StockDataService


class MarketService:
    """Fetch market data, persist it, and return normalized responses."""

    def __init__(self, stock_data_service: StockDataService):
        self._stock_data_service = stock_data_service

    def healthcheck(self):
        """Expose current provider metadata for health endpoints."""
        return self._stock_data_service.healthcheck()

    def get_market_data(self, symbol, start_date=None, end_date=None, limit=200, period="day", adjust="none"):
        """Fetch upstream rows, store them locally, then return DB-backed results."""
        rows, meta, saved_rows = self._stock_data_service.get_stock_data(
            symbol=symbol,
            start_date=start_date,
            end_date=end_date,
            limit=limit,
            period=period,
            adjust=adjust,
        )
        return {
            "symbol": meta["symbol"],
            "name": meta["name"],
            "count": len(rows),
            "source": "database",
            "upstream": "eastmoney",
            "period": meta["period"],
            "adjust": meta["adjust"],
            "secid": meta["secid"],
            "savedRows": saved_rows,
            "data": rows,
        }
