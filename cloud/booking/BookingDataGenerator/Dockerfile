FROM python:3.11-slim

WORKDIR /app

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the booking generator script
COPY booking_generator.py .

# Set environment variable for config path
ENV CONFIG_PATH=/app/config/config.json

# Run the booking generator
CMD ["python", "-u", "booking_generator.py"]
