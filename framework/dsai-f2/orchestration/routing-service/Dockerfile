FROM python:3.10-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY /app .

# Expose port
EXPOSE 8005

# Run the service
CMD ["python","main.py"]