# Airflow + un Python séparé pour notre projet (les versions ne se mélangent pas)
FROM apache/airflow:3.4.1
RUN python -m venv /home/airflow/venv_ciff
COPY requirements.txt /tmp/requirements.txt
RUN /home/airflow/venv_ciff/bin/pip install --no-cache-dir -r /tmp/requirements.txt
