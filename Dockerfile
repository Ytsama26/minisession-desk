FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOST=0.0.0.0 PORT=10000 DATA_PATH=/var/data/minisession/data.json
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home appuser && mkdir -p /var/data/minisession && chown appuser:appuser /var/data/minisession
COPY --chown=appuser:appuser . .
USER appuser
EXPOSE 10000
CMD ["python", "serve.py"]
