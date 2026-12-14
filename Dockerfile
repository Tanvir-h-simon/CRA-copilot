# ---- cra-copilot API image ----
# Small official Python image (same version as .python-version)
FROM python:3.12-slim

# Install uv (the same tool you use on your laptop)
RUN pip install --no-cache-dir uv

WORKDIR /app

# UV_COMPILE_BYTECODE: faster start, UV_LINK_MODE: works inside Docker layers,
# PYTHONUNBUFFERED: logs show up immediately
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1

# 1. Install the dependencies first. This layer is cached and only rebuilt
#    when pyproject.toml or uv.lock change, so code changes build fast.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

# 2. Then copy the code. The app only reads its files, so root can own them
#    (changing the owner of every file with chown -R made the build very slow).
COPY . .

# Use the virtual environment uv created
ENV PATH="/app/.venv/bin:$PATH"

# Run as a normal user, not root
RUN useradd --create-home appuser
USER appuser

EXPOSE 8000

# On start: bring the database schema up to date, then start the API.
# PORT is set by Render; locally it falls back to 8000.
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
