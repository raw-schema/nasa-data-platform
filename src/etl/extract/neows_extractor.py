from datetime import timedelta, date, datetime

def _clean_links(asteroid):

    if not isinstance(asteroid, dict):
        return asteroid

    cleaned = dict(asteroid)

    links = cleaned.get("links")

    if isinstance(links, dict):
        cleaned_links = {}
        for key, url in links.items():
            if isinstance(url, str) and "api_key" in url:
                url = url.split("?api_key=", 1)[0].split("&api_key=", 1)[0]
            cleaned_links[key] = url
        cleaned["links"] = cleaned_links
    return cleaned


class NeowsExtractor:

    def __init__(self, client):
        self.client = client

    def extract_feed(self, start_date, end_date):
        data = self.client.get_feed(start_date, end_date)
        if not isinstance(data, dict):
            raise ValueError("Ожидался словарь в ответе NeoWs feed")
        neo_by_date = data.get("near_earth_objects")
        if not neo_by_date:
            return []
        records = []
        for feed_date, asteroids in neo_by_date.items():
            for asteroid in asteroids or []:
                records.append({"feed_date": feed_date, "asteroid": _clean_links(asteroid)})

        return records

    def extract_lookup(self, asteroid_id):
        data = self.client.get_lookup(asteroid_id)
        record = {
            "asteroid_id": asteroid_id,
            **data
        }
        return [record]
def _parse_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        return date.fromisoformat(value)
    raise TypeError(f"Ожидалась дата или строка YYYY-MM-DD, получено: {type(value)}")


def iter_date_windows(start_date, end_date, max_days=7):
    if max_days < 1:
        raise ValueError("max_days должен быть >= 1")

    start_d = _parse_date(start_date)
    end_d = _parse_date(end_date)

    if start_d > end_d:
        return
    win_start = start_d
    while win_start <= end_d:
        win_end = min(win_start + timedelta(days=max_days - 1), end_d)
        yield win_start, win_end
        win_start = win_end + timedelta(days=1)
