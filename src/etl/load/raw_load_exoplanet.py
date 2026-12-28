from datetime import datetime, timezone
import json
import logging
from sqlalchemy import text
logger = logging.getLogger(__name__)

DATASET_TO_TABLE = {
    "pscomppars": "raw.exoplanet_pscomppars",
    "toi": "raw.exoplanet_toi",
}
REQUIRED_DATASETS = {'pscomppars', "toi"}

def validate_records(records, dataset, min_rows):

    if not isinstance(records, list):
        raise TypeError(f"{dataset} records должен быть списком")

    if not records:
        raise ValueError(f"{dataset}: получен пустой набор данных")

    if len(records) < min_rows:
        raise ValueError(
            f"{dataset}: получено {len(records)} записей,"
            f"минимум - {min_rows} "
        )

    for index, record in enumerate(records):
        if not isinstance(record, dict):
            raise TypeError(
                f"{dataset}: запись с индексом {index} должна быть словарем"
            )
        try:
            json.dumps(record, ensure_ascii=False, allow_nan=False)
        except (TypeError, ValueError) as error:
            raise ValueError(
                f"{dataset}: запись с индексом {index} не сериализуется в jSON"
            ) from error

def prepare_records(records, batch_id, loaded_at):
    """Подгаталиваем данные для пакетной вставик в PostgreSQL"""
    return [
        {
            "batch_id": batch_id,
            "data": json.dumps(record, ensure_ascii=False,allow_nan=False),
            "loaded_at": loaded_at
        } for record in records
    ]

def load_full_dataset(datasets, engine, batch_id, min_rows=None, batch_size=1000):
    """Проверяем оба датасета до транзакции и перезаписываем обе RAW-таблицы в рамках одной транзакции
    (при ошибке откатываются обе)"""

    if not isinstance(datasets, dict):
        raise TypeError("dataset должен быть словарем.")

    if set(datasets.keys()) != REQUIRED_DATASETS:
        raise ValueError("Необходимо передать оба датасета")

    if not isinstance(batch_id, str) or not batch_id.strip():
        raise ValueError("batch_id должен быть непустой строкой.")

    if (
            not isinstance(batch_size, int)
            or isinstance(batch_size, bool)
            or batch_size <= 0
    ):
        raise ValueError("batch_size должен быть положительным целым числом.")

    #это потом посмотреть
    if min_rows is None:
        min_rows = {}

    if not isinstance(min_rows, dict):
        raise TypeError("min_rows должен быть словарём.")

    unknown_datasets = set(min_rows) - REQUIRED_DATASETS
    if unknown_datasets:
        raise ValueError(f"Неизвестные датасеты в min_rows: {unknown_datasets}.")
    #


    loaded_at = datetime.now(timezone.utc)
    prepared_datasets = {}
    for dataset, records in datasets.items():
        threshold = min_rows.get(dataset, 1)
        if (
                not isinstance(threshold, int)
                or isinstance(threshold, bool)
                or threshold < 1
        ):
            raise ValueError(f"{dataset}: min_rows должен быть положительным целым числом.")

        validate_records(records, dataset, threshold)
        prepared_datasets[dataset] = prepare_records(
            records, batch_id, loaded_at
        )
    loaded_counts = {}
    with engine.begin() as conn:
        for table_name in DATASET_TO_TABLE.values():
            conn.execute(text(f"TRUNCATE TABLE {table_name}"))
        for dataset, table_name in DATASET_TO_TABLE.items():
            insert_sql = text(f"""
            INSERT INTO {table_name} (batch_id, data, loaded_at)
            VALUES (:batch_id, CAST(:data AS JSONB), :loaded_at)
""")
            rows = prepared_datasets[dataset]
            for start in range(0, len(rows), batch_size):
                batch = rows[start: start + batch_size]
                conn.execute(insert_sql, batch)
            actual_count = conn.execute(
                text(f"SELECT COUNT(*) FROM {table_name}")
            ).scalar_one()

            expected_count = len(rows)
            if actual_count != expected_count:
                raise RuntimeError(
                    f"{dataset}: ожидалось {expected_count} записей,"
                    f"загружено: {actual_count}"
                )
            loaded_counts[dataset] = actual_count
    for dataset, count in loaded_counts.items():
        logger.info(
            "%s: загружено %d записей в %s (batch_id=%s)",
            dataset,
            count,
            DATASET_TO_TABLE[dataset],
            batch_id,
        )
    return loaded_counts




