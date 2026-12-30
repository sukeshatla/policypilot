FROM python:3.12-slim
WORKDIR /app
RUN useradd --system --uid 1001 app
COPY agent/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY agent/app ./app
COPY data ./data
ENV DATA_DIR=/app/data
USER app
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
