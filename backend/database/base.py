
from __future__ import annotations
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from core.settings import load_runtime_config
from database.sql_pool import build_db_config, is_database_configured

"""
数据库总入口
"""

class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""

def build_database_url():
    """配置数据库连接：
    如果配置了psql数据库连接，则使用配置的连接，否则使用sqlite内存数据库
    """
    if is_database_configured():
        config = build_db_config()
        return (
            f"postgresql+psycopg2://{config['user']}:{config['password']}"
            f"@{config['host']}:{config['port']}/{config['dbname']}"
        )

    sqlite_path = Path(__file__).resolve().parents[1] / "artifacts" / "dev.sqlite3"
    sqlite_path.parent.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{sqlite_path.as_posix()}"


def create_db_engine(echo=False):
    """连接数据库，配置断线自动检测"""
    return create_engine(build_database_url(), echo=echo, future=True, pool_pre_ping=True)


def create_session_factory(engine=None):
    """打开session，配置数据库连接池"""
    if engine is None:
        runtime_config = load_runtime_config()
        engine = create_db_engine(echo=runtime_config.sqlalchemy_echo)
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
