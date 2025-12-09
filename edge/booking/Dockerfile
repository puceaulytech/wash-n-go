FROM python:3.11-slim

WORKDIR /app

RUN pip install --no-cache-dir paho-mqtt

COPY booking_subscriber.py /app/

RUN mkdir -p /app/config /app/data

ENV CONFIG_PATH=/app/config/config.json

CMD ["python", "booking_subscriber.py"]
