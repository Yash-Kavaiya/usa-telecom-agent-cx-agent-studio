# Use an official Python runtime as a parent image
FROM python:3.11-slim


# Set the working directory to /app
WORKDIR /app

# Install git and wget (required for pip install and downloading CES lib)
RUN apt-get update && apt-get install -y git wget && rm -rf /var/lib/apt/lists/*

# Install CES Client Library (Pre-requisite) - Cached Layer
RUN URL="https://storage.googleapis.com/gassets-api-ai/" && \
    URL="${URL}ces-client-libraries/v1beta/ces-v1beta-py.tar" && \
    wget $URL && \
    pip install ces-v1beta-py.tar --quiet && \
    rm ces-v1beta-py.tar

# Copy the CLI wheel downloaded by GitHub Actions into the container
COPY cxas_scrapi-*.whl /dist/

# Copy requirements first to leverage Docker cache
COPY requirements.txt .

# Install dependencies and local CLI wheel
RUN pip install --no-cache-dir -r requirements.txt &&     pip install /dist/cxas_scrapi-*.whl

# Copy the agent code into the container
COPY . .

# Set the entrypoint to cxas-scrapi
ENTRYPOINT ["cxas"]
