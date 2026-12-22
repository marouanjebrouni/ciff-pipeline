"""Le DAG du projet : quelles étapes lancer, dans quel ordre, et quand."""
from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

PYTHON = "/home/airflow/venv_ciff/bin/python"


def etape(nom, commande):
    """Une tâche Airflow = une commande lancée dans le dossier du projet."""
    return BashOperator(task_id=nom, bash_command=f"cd /opt/projet && {PYTHON} {commande}")


with DAG(
    dag_id="pipeline_ciff",
    description="Des fichiers des parties prenantes au tableau de bord",
    schedule="0 6 1 * *",                      # le 1er de chaque mois à 6 h
    start_date=datetime(2026, 1, 1),
    catchup=False,                             # ne rejoue pas les mois passés
    max_active_runs=1,                         # jamais deux exécutions en même temps
    default_args={"retries": 2, "retry_delay": timedelta(minutes=2)},
):
    bronze = etape("bronze", "run_pipeline.py 1")
    qualite = etape("controle_qualite", "run_pipeline.py 2")
    silver = etape("silver", "run_pipeline.py 3")
    gold = etape("gold", "run_pipeline.py 4")
    indicateurs = etape("indicateurs", "run_pipeline.py 5")
    analyses = etape("analyses", "run_pipeline.py 6")
    graphiques = etape("graphiques", "run_pipeline.py 7")
    site = etape("site", "run_pipeline.py 8")
    tests = etape("tests", "-m pytest -q")

    bronze >> qualite >> silver >> gold >> indicateurs
    indicateurs >> [analyses, site]
    analyses >> [graphiques, tests]
