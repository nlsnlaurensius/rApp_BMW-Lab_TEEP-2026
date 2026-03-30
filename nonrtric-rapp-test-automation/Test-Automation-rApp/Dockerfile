# Use the official Python slim image as the base image
FROM python:3.9-slim

# Set the working directory inside the container
WORKDIR /app

# Update package list and install curl
RUN apt-get update && apt-get install -y curl

# Install required Python packages
RUN pip install --no-cache-dir flask requests
RUN pip install --no-cache-dir pandas requests ncclient influxdb influxdb-client kafka-python

# Copy all source code into the container
COPY src/ .

# Expose port 8080 for the Flask application
EXPOSE 8080

# Run the application in unbuffered mode to enable real-time log output
CMD ["python", "-u", "main1.py"]
