FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends default-jdk-headless curl && rm -rf /var/lib/apt/lists/*

ENV JAVA_HOME=/usr/lib/jvm/default-java
ENV PATH=$JAVA_HOME/bin:$PATH

RUN pip install --no-cache-dir pyspark==3.5.3 delta-spark==3.2.0

WORKDIR /app
COPY stream_bronze.py .

CMD ["python", "stream_bronze.py"]
