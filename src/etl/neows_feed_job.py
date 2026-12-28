from datetime import datetime, timezone
import logging
from uuid import uuid4

from src.etl.extract.neows_extractor import NeowsExtractor, iter_date_windows
from src.etl.load.raw_load_neows import load_neows_feed_to_raw

logger = logging.getLogger(__name__)


def run_neows_feed_incremental(
    client,
    engine,
    start_date,
    end_date,
    max_days=7,
    batch_size=1000,
):
    """
    Последовательно прогоняет инкрементальную загрузку /feed по окнам дат.
    """
    batch_id = f"neows_feed_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{uuid4().hex[:8]}"
    extractor = NeowsExtractor(client)
    windows = list(iter_date_windows(start_date, end_date, max_days=max_days))
    total_loaded = 0

    logger.info(
        "Старт загрузки feed: %s..%s, окон: %d, batch_id=%s",
        start_date,
        end_date,
        len(windows),
        batch_id,
    )

    for idx, (win_start, win_end) in enumerate(windows, start=1):
        try:
            records = extractor.extract_feed(win_start, win_end)
            loaded_count = load_neows_feed_to_raw(
                records=records,
                engine=engine,
                batch_id=batch_id,
                win_start=win_start,
                win_end=win_end,
                batch_size=batch_size,
            )
            total_loaded += loaded_count

            logger.info(
                "Окно %d/%d (%s..%s): загружено %d строк (итого: %d, batch_id=%s)",
                idx,
                len(windows),
                win_start,
                win_end,
                loaded_count,
                total_loaded,
                batch_id,
            )
        except Exception:
            logger.exception(
                "Ошибка на окне %d/%d (%s..%s), batch_id=%s, уже загружено: %d",
                idx,
                len(windows),
                win_start,
                win_end,
                batch_id,
                total_loaded,
            )
            raise

    logger.info(
        "Завершена загрузка feed %s..%s: всего %d строк (batch_id=%s)",
        start_date,
        end_date,
        total_loaded,
        batch_id,
    )
    return total_loaded
