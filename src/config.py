#собраться в одном месте и передаться аргументом
# TODO: Перенести загрузку .env из клиентского модуля
# на уровень точки входа приложения или конфигурационного модуля.
# NeoWsClient должен только получать NASA_API_KEY из окружения.
import os

def get_nasa_api_key():
    key = (os.getenv("NASA_API_KEY") or "").strip()
    if not key:
        raise ValueError("Не задан NASA_API_KEY")
    return key
