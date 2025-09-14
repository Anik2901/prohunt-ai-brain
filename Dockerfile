# Multi-stage build for ProHunt AI Brain
FROM python:3.11-slim as builder

# Install build dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements first for better caching
COPY backend/requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --user -r requirements.txt

# Production stage
FROM python:3.11-slim

# Install runtime dependencies
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN useradd -m -u 1000 prohunt && \
    mkdir -p /app/logs /app/data && \
    chown -R prohunt:prohunt /app

# Copy Python packages from builder
COPY --from=builder --chown=prohunt:prohunt /root/.local /home/prohunt/.local

# Set working directory
WORKDIR /app

# Copy application code
COPY --chown=prohunt:prohunt backend/ ./backend/

# Switch to non-root user
USER prohunt

# Add local bin to PATH
ENV PATH=/home/prohunt/.local/bin:$PATH

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Expose port
EXPOSE 8000

# Run the application
CMD ["python", "-m", "uvicorn", "backend.api.enhanced_main:app", "--host", "0.0.0.0", "--port", "8000"]