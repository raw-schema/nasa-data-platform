import logging
from datetime import date, datetime
from .base_client import BaseAPIClient

logger = logging.getLogger(__name__)

def _to_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return datetime.strptime(value, "%Y-%m-%d").date()
        except ValueError as error:
            raise ValueError("Даты должны иметь формат YYYY-MM-DD") from error
    raise ValueError("Даты должны иметь формат YYYY-MM-DD")


class NeoWsClient(BaseAPIClient):
    """
    Клиент для взаимодействия с NASA Near Earth Object Web Service.
    """
    BASE_URL = "https://api.nasa.gov/neo/rest/v1"

    def __init__(self, api_key):

        super().__init__()

        if not isinstance(api_key, str) or not api_key.strip():
            raise ValueError("Не передан api_key")
        self.api_key = api_key.strip()


    def get_feed(self, start_date, end_date):
        """
        Получает астероиды, сближающиеся с Землёй
        в заданном диапазоне дат.
        """
        start_d = _to_date(start_date)
        end_d = _to_date(end_date)

        if end_d < start_d:
            raise ValueError(
                "Конечная дата не может быть раньше начальной"
            )

        start_str = start_d.isoformat()
        end_str = end_d.isoformat()

        url = f"{self.BASE_URL}/feed"

        params = {
            "start_date": start_str,
            "end_date": end_str,
            "api_key": self.api_key,
        }

        data = self._make_request(url, params)

        if not isinstance(data, dict):
            raise ValueError(
                "Ожидался JSON-объект от NeoWs API"
            )

        return data

    def get_lookup(self, asteroid_id):
        """
        Получает подробную информацию об астероиде
        по его идентификатору NASA JPL SPK-ID.
        """

        if not str(asteroid_id).strip():
            raise ValueError("Необходимо указать asteroid_id")

        url = f"{self.BASE_URL}/neo/{asteroid_id}"

        params = {
            "api_key": self.api_key
        }

        data = self._make_request(url, params)

        if not isinstance(data, dict):
            raise ValueError(
                "Ожидался JSON-объект от NeoWs API"
            )

        return data

    def get_browse(self, page=0):
        """
        Получает страницу общего набора данных об астероидах.
        """

        if not isinstance(page, int) or isinstance(page, bool) or page < 0:
            raise ValueError(
                "Номер страницы должен быть целым числом >= 0"
            )

        url = f"{self.BASE_URL}/neo/browse"

        params = {
            "api_key": self.api_key,
            "page": page
        }

        data = self._make_request(url, params)

        if not isinstance(data, dict):
            raise ValueError(
                "Ожидался JSON-объект от NeoWs API"
            )

        return data