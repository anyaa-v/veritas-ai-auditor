FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 VERITAS_PUBLIC=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
WORKDIR /srv
RUN pip install --no-cache-dir gunicorn==23.0.0 numpy==2.0.2 pandas==2.3.3
COPY app.py engine.py index.html ./
COPY web/ web/
COPY data/orders.csv data/visits.csv data/
COPY results/metrics.json results/
COPY expansion/runs/metrics.json expansion/runs/
COPY v2/runs/metrics.json v2/runs/E009.jsonl v2/runs/
COPY v2/fixtures/rides1.csv v2/fixtures/
USER 65534:65534
CMD ["sh","-c","exec gunicorn --bind 0.0.0.0:${PORT:-8080} --workers 2 --worker-class sync --timeout 30 --graceful-timeout 10 --max-requests 150 --max-requests-jitter 25 --limit-request-fields 48 --limit-request-field_size 4096 app:application"]
