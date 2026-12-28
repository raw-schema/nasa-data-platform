"""ВОЗЬМЕМ 2 ТАБЛИЦЫ
PSCOMPPARS - сводная таблица параметров планетных систем (одна строка на планету).

TOI - объекты интереса миссии TESS (кандидаты, статусы/диспозиции вроде tfopwg_disp, регулярно обновляется)."""
class ExoplanetExtractor:

    def __init__(self, client):
        self.client = client

    def extract_pscomppars(self):
        query = """SELECT * FROM pscomppars """
        return self.client.execute_query(query)

    def extract_toi(self):
        query = """SELECT * FROM toi"""
        return self.client.execute_query(query)



