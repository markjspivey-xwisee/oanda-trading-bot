FROM python:3.11-slim

WORKDIR /app

# Install dependencies (cloud-compatible, uses requests instead of oandapyV20)
COPY requirements-cloud.txt .
RUN pip install --no-cache-dir -r requirements-cloud.txt

# Copy application code
COPY *.py ./
COPY strategies/ ./strategies/

# Create logs directory
RUN mkdir -p logs

# Set environment variables
ENV PYTHONUNBUFFERED=1

# Run the cloud-compatible trading bot
CMD ["python", "cloud_bot.py"]
