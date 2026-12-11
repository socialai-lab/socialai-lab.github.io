FROM python:3.11-slim
WORKDIR /app
RUN useradd -m -u 1000 lab && mkdir -p /app/data && chown -R lab:lab /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=lab:lab . .
USER lab
ENV LAB_DB=/app/data/sociallab.sqlite3 PYTHONUNBUFFERED=1
EXPOSE 7860
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "7860", "--workers", "1"]
