from datetime import datetime
from airflow import DAG # позволяет объявить рабочий процесс и настроить его параметры
from airflow.operators.bash import BashOperator

with DAG(
    dag_id="nasa_smoke_check",
    start_date=datetime(2026, 1, 1),
    schedule=None,# это параметр раписание запуска
    catchup=False,#отвечает за создание пропущенных запусков за предыдущие периоды (выключен был airflow несколько дней то за пропущенные периоды может запустить)
    tags=["nasa", "smoke"], #тэги для группировка и поиска дага в интерфейсе
) as dag:
    check_project = BashOperator(
        task_id="check_project_mount",
        bash_command="ls -la /app && dbt --version",
    )
#контекстный менеджер позволяетт объявить даг и автоматически связывать создаваемые внутри него задачи с этим дагом
#поэтому не приходится писать отдельно для каждой задачи dag = dag
#проверяем что проект действительно смонтирован по этому в контейнер аирфлов и доступен по этому пути
# && значит выполнить команду только если первая прошла успешно