import logging
from sqlalchemy import text

from datetime import datetime, timezone
from uuid import uuid4


from src.etl.load.raw_load_neows import load_neows_lookup_to_raw

logger = logging.getLogger(__name__)
def get_unique_asteroid_ids_from_feed(engine, start_date, end_date):
    """Возвращаем непустые уникальные asteroid_id из raw.neows_feed за диапазон дат"""
    query = text("""
        SELECT DISTINCT asteroid ->> 'id' AS asteroid_id
        FROM raw.neows_feed
        WHERE feed_date BETWEEN :start_date AND :end_date   
          AND NULLIF(TRIM(asteroid ->> 'id'), '') IS NOT NULL
    """)
    with engine.connect() as conn:
        result = conn.execute(
            query, {"start_date": start_date, "end_date": end_date}
        )
        return [row.asteroid_id for row in result]

def get_existing_lookup_ids(engine, asteroid_ids):
    """Возвращаем множество asteroid_id, которые уже есть в raw.neows_lookup"""
    if not asteroid_ids:
        return set()
    query = text("""
        SELECT asteroid_id
        FROM raw.neows_lookup
        WHERE asteroid_id = ANY(:asteroid_ids)
    """)
    with engine.connect() as conn:
        rows = conn.execute(query, {"asteroid_ids": list(asteroid_ids)})
        return {str(row.asteroid_id) for row in rows}


def run_neows_lookup_incremental(client, engine, start_date, end_date, max_ids_per_run=None):
    """Загружаем в raw.neows_lookup детали по новым id из feed; возвращаем число загруженных строк"""
    batch_id = (
        f"neows_lookup_"
        f"{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_"
        f"{uuid4().hex[:8]}"
    )

    asteroid_ids = get_unique_asteroid_ids_from_feed(engine, start_date, end_date, )

    if not asteroid_ids:
        logger.warning("Не найдено asteroid_id для загрузки Lookup")
        return 0

    existing_ids = get_existing_lookup_ids(engine, asteroid_ids)
    pending_ids = [aid for aid in asteroid_ids if str(aid) not in existing_ids]

    if max_ids_per_run is not None:
        if max_ids_per_run < 0:
            raise ValueError("max_ids_per_run должен быть >= 0")
        pending_ids = pending_ids[:max_ids_per_run]

    if not pending_ids:
        logger.info(
            "Нет новых asteroid_id для Lookup (всего в feed=%d, уже в raw=%d)",
            len(asteroid_ids),
            len(existing_ids),
        )
        return 0

    logger.info("Получено %d уникальных asteroid_id для Lookup", len(asteroid_ids))

    records = []

    for asteroid_id in pending_ids:
        try:
            data = client.get_lookup(asteroid_id)
            data["asteroid_id"] = str(asteroid_id)
            records.append(data)
        except Exception:
            #пока что у нас единичные сбои не роняют батч
            logger.exception("Не удалось получить lookup для asteroid_id=%s", asteroid_id, )
    if not records:
        logger.warning("Не удалось получить ни одной записи Lookup")
        return 0
    loaded_count = load_neows_lookup_to_raw(
        records=records,
        engine=engine,
        batch_id=batch_id
    )
    logger.info("Загрузка Lookup завершена. Загружено записей: %d", loaded_count, )
    return loaded_count
