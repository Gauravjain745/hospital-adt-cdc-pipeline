FROM python:3.11-slim

RUN pip install --no-cache-dir streamlit plotly duckdb psycopg2-binary

WORKDIR /app
COPY app.py .

CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501"]
