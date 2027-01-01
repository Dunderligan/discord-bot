FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DATABASE_PATH=/data/dunderligan.db

WORKDIR /usr/local/app

# Install the application dependencies
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Run as an unprivileged user, with /data intended for the persistent volume
RUN groupadd --system app \
    && useradd --system --gid app --no-create-home --uid 10001 app \
    && mkdir -p /data /usr/local/app/logs \
    && chown -R app:app /data /usr/local/app

# Copy in the source code
COPY --chown=app:app src ./src

USER app
VOLUME ["/data"]

CMD ["python3", "-u", "src/main.py"]
