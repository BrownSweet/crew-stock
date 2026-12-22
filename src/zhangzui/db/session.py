from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


def make_engine(settings):
    return create_engine(
        settings.database_url,
        pool_pre_ping=True,
        pool_recycle=1800,
        hide_parameters=True,
    )


def make_sessions(engine):
    return sessionmaker(engine, expire_on_commit=False)
