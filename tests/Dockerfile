# Docker image that contains the Selenium test cases and everything they need
FROM python:3.11-slim

# Chromium browser + matching ChromeDriver from Debian packages
RUN apt-get update && \
    apt-get install -y --no-install-recommends chromium chromium-driver && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /tests

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY test_app.py .

# Folder where the JUnit XML report is written (mounted from Jenkins workspace)
RUN mkdir -p /tests/reports && chmod 777 /tests/reports

# Run tests and save results in JUnit XML format
CMD ["pytest", "test_app.py", "-v", "--junitxml=reports/report.xml"]
