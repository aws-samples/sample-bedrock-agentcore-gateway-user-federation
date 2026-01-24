# Bedrock AgentCore Runtime Dockerfile
# Use ARM64-compatible base image
FROM --platform=linux/arm64 public.ecr.aws/docker/library/python:3.11-slim

# Set working directory
WORKDIR /app

# Install dependencies first (for caching)
COPY pyproject.toml ./
RUN pip install --no-cache-dir pip setuptools wheel && \
    pip install --no-cache-dir .

# Copy source code
COPY src/ ./src/

# Set Python path
ENV PYTHONPATH=/app/src

# Expose port for AgentCore Runtime
EXPOSE 8080

# Entry point with OpenTelemetry auto-instrumentation (ADOT)
CMD ["opentelemetry-instrument", "python", "src/main.py"]
