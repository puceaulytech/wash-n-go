FROM python:3.9-slim

WORKDIR /app

# Install dependencies
RUN pip install --no-cache-dir paho-mqtt

# Copy service files
COPY nfc_service.py .
COPY config.json .

# Run the service
CMD ["python", "nfc_service.py"]
