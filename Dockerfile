FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY app/__init__.py app/main.py app/
COPY app/static/index.html app/static/styles.css app/static/app.js app/static/
COPY theatre_ai/*.py theatre_ai/
COPY data/virtual_theater/virtual_theater_data.csv data/virtual_theater/

EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
