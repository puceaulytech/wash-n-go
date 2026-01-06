FROM python:3.11-slim

WORKDIR /app

RUN pip install --no-cache-dir paho-mqtt

COPY bridge.py /app/

RUN mkdir -p /app/config

ENV CONFIG_PATH=/app/config/config.json

CMD ["python", "bridge.py"]