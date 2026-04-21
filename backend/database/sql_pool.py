"""作用：封装 PostgreSQL 连接配置、游标上下文和健康检查方法。"""

import os
from contextlib import contextmanager

import psycopg2
from psycopg2.extras import RealDictCursor


def _get_env(name, default=None, required=False):
    """读取环境变量，并在必填缺失时抛出异常。"""
    value = os.getenv(name, default)
    if required and not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def is_database_configured():
    """判断 PostgreSQL 关键环境变量是否已配置。"""
    required_keys = ("POSTGRES_DB", "POSTGRES_USER", "POSTGRES_PASSWORD")
    return all(os.getenv(key) for key in required_keys)


def build_db_config():
    """构建 psycopg2 连接配置。"""
    return {
        "host": _get_env("POSTGRES_HOST", "127.0.0.1"),
        "port": int(_get_env("POSTGRES_PORT", "5432")),
        "dbname": _get_env("POSTGRES_DB", required=True),
        "user": _get_env("POSTGRES_USER", required=True),
        "password": _get_env("POSTGRES_PASSWORD", required=True),
    }


def get_connection():
    """创建并返回 PostgreSQL 连接。"""
    return psycopg2.connect(**build_db_config())


@contextmanager
def get_dict_cursor(commit=False):
    """提供基于 RealDictCursor 的数据库游标上下文。"""
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(cursor_factory=RealDictCursor)
        yield cursor
        if commit:
            connection.commit()
    except Exception:
        if connection is not None:
            connection.rollback()
        raise
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()


def test_connection():
    """执行最小查询，验证数据库连接可用性。"""
    with get_dict_cursor() as cursor:
        cursor.execute("SELECT current_database() AS database_name, version() AS version")
        return cursor.fetchone()
