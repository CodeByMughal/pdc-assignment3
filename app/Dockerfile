# Docker image for the Notes web application
FROM python:3.11-slim

# All app files live in /app inside the container
WORKDIR /app

# Install dependencies first (this layer is cached when only code changes)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application code
COPY . .

# The app listens on port 5000
EXPOSE 5000

# Start the app (it waits for MySQL, creates the table, then serves)
CMD ["python", "app.py"]
