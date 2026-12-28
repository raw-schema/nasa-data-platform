from datetime import datetime, timezone, date
import json
import logging
from sqlalchemy import text
logger = logging.getLogger(__name__)
def load_neows_lookup_to_raw(records, engine, batch_id, batch_size=1000):
    if not records:
        logger.warning("Нет записей для загрузки в raw.neows_lookup")
        return 0
    loaded_at = datetime.now(timezone.utc)

    rows_to_insert = []
    asteroid_ids = []
    seen_ids = set()

    for item in records:
        if not isinstance(item, dict):
            raise TypeError("Запись lookup должна быть словарем")
        raw_aid = item.get("asteroid_id")
        aid = str(raw_aid).strip() if raw_aid is not None else ""
        if not aid:
            raise ValueError("Запись lookup не содержит корректного asteroid_id")

        if aid in seen_ids:
            continue
        seen_ids.add(aid)
        asteroid_ids.append(aid)

        rows_to_insert.append({
            "asteroid_id": aid,
            "absolute_magnitude_h": item.get("absolute_magnitude_h"),
            "close_approach_data": json.dumps(
                item.get("close_approach_data") or [],
                ensure_ascii=False
            ),
            'loaded_at': loaded_at,
            'batch_id': batch_id
        })

    delete_sql = text("""DELETE FROM raw.neows_lookup WHERE asteroid_id = ANY(:asteroid_ids)""")

    insert_sql = text("""
        INSERT INTO raw.neows_lookup(
        asteroid_id,
        absolute_magnitude_h,
        close_approach_data,
        loaded_at,
        batch_id) VALUES (:asteroid_id, :absolute_magnitude_h, CAST(:close_approach_data as JSONB), :loaded_at, :batch_id)
    """)
    with engine.begin() as conn:
        conn.execute(delete_sql, {"asteroid_ids": asteroid_ids})
        for start in range(0, len(rows_to_insert), batch_size):
            chunk = rows_to_insert[start:start+batch_size]
            conn.execute(insert_sql, chunk)

    logger.info(
        "Записано %d строк в raw.neows_lookup (уникальных asteroid_id=%d, batch_id=%s)",
        len(rows_to_insert),
        len(asteroid_ids),
        batch_id,
    )
    return len(rows_to_insert)

def _to_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        return date.fromisoformat(value)
    raise TypeError(f"Ожидалась дата или строка YYYY-MM-DD, получено: {type(value)}")


def load_neows_feed_to_raw(records, engine, batch_id, win_start, win_end, batch_size=1000):
    if not records:
        logger.warning("Нет записей для загрузки в raw.neows_feed")
        return 0
    #время одной загрузки для всех записей
    loaded_at = datetime.now(timezone.utc)
    start_d = _to_date(win_start)
    end_d = _to_date(win_end)
    rows_to_insert = []
    for item in records:

        if not isinstance(item, dict):
            raise TypeError("Запись feed должна быть словарем")
        if not item.get("feed_date") or item.get("asteroid") is None:
            raise ValueError("Запись feed не содержит обязательных полей feed_date или asteroid")

        rows_to_insert.append({
            "feed_date": item["feed_date"],
            "asteroid": json.dumps(
                item["asteroid"],
                ensure_ascii=False
            ),
            "loaded_at": loaded_at,
            "batch_id": batch_id
        })
    delete_sql = text("""
        DELETE FROM raw.neows_feed
        WHERE feed_date BETWEEN :win_start AND :win_end
    """)
    insert_sql = text("""
        INSERT INTO raw.neows_feed(
            feed_date,
            asteroid,
            loaded_at,
            batch_id
        ) VALUES (:feed_date, CAST(:asteroid as JSONB), :loaded_at, :batch_id)
    """)

    with engine.begin() as conn:
        conn.execute(delete_sql, {"win_start": start_d, "win_end": end_d})
        for i in range(0, len(rows_to_insert), batch_size):
            chunk = rows_to_insert[i:i + batch_size]
            conn.execute(insert_sql, chunk)
    logger.info(
        "Загружено %d записей в raw.neows_feed (batch_id=%s)", len(rows_to_insert), batch_id)
    return len(rows_to_insert)
