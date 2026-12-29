# Stage 1: Compile the C++17 traffic simulation engine on Debian Bookworm
FROM python:3.12-slim-bookworm AS cpp-builder

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /build
COPY cpp_engine/include ./cpp_engine/include
COPY cpp_engine/src ./cpp_engine/src

RUN mkdir -p /build/cpp_engine/build \
    && g++ -std=c++17 -O2 -Wall -Wextra \
        -Icpp_engine/include \
        cpp_engine/src/*.cpp \
        -o cpp_engine/build/traffic_sim


# Stage 2: Production runtime image (FastAPI + math_engine + frontend + C++ binary)
FROM python:3.12-slim-bookworm AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=10000 \
    TRAFFIC_SIM_EXE=/app/cpp_engine/build/traffic_sim \
    TRAFFIC_DB_PATH=/app/data/traffic.db

WORKDIR /app

# Install Python dependencies first for better Docker layer caching
COPY requirements.txt ./
RUN pip install --upgrade pip \
    && pip install -r requirements.txt

# Copy compiled Linux C++17 simulation binary
COPY --from=cpp-builder /build/cpp_engine/build/traffic_sim /app/cpp_engine/build/traffic_sim
RUN chmod +x /app/cpp_engine/build/traffic_sim

# Copy application code, frontend static assets, and initial SQLite database directory
COPY backend ./backend
COPY math_engine ./math_engine
COPY frontend ./frontend
COPY data ./data

# Ensure data directory exists even if empty at build time
RUN mkdir -p /app/data

EXPOSE 10000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import os, urllib.request; port = os.environ.get('PORT', '10000'); urllib.request.urlopen(f'http://127.0.0.1:{port}/api/health', timeout=4)"

# Single Uvicorn worker is required because the C++ subprocess bridge and in-memory
# TelemetryRecorder live inside the FastAPI process.
CMD ["sh", "-c", "uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-10000}"]
