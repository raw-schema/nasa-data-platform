import logging
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine, URL
logger = logging.getLogger(__name__)

def get_engine(*, host, port, database, username, password):
    connection_url = URL.create(
        drivername="postgresql+psycopg2",
        username=username,
        password=password,
        host=host,
        port=port,
        database=database,
    )

    engine = create_engine(connection_url, pool_pre_ping=True,)

    logger.info("Создано подключение к PostgreSQL (%s:%s/%s)", host, port, database)

    return engine