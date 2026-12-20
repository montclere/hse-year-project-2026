import os

from sqlalchemy import Engine, create_engine


def open_database() -> Engine:
    return create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True, hide_parameters=True)
