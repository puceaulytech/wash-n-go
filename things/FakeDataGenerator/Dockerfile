# Use Python 3.11 slim image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install dependencies
RUN pip install --no-cache-dir paho-mqtt

# Copy the application
COPY fake_data.py /app/

# Create a directory for configuration
RUN mkdir -p /app/config

# Set environment variable for config path
ENV CONFIG_PATH=/app/config/config.json

# Run the application
CMD ["sh", "-c", "python fake_data.py"]
