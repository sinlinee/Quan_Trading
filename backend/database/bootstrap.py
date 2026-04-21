"""Database bootstrap helpers."""

from __future__ import annotations
from database.base import Base
from database import models  # noqa: F401

"""
如果数据库不存在，自动创建数据库。
"""

def init_database(engine):
    Base.metadata.create_all(engine)
