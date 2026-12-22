FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m app && mkdir storage && chown app storage
COPY --chown=app:app . .
USER app
ENV PYTHONUNBUFFERED=1 ENV=staging
CMD ["sh","-c","exec uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
