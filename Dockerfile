# Recette de l'image du projet : une boîte qui contient Python, les bibliothèques et le code
FROM python:3.13-slim
WORKDIR /projet
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["python", "run_pipeline.py"]
