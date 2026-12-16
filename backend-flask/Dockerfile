FROM python:3.12.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY backend-flask/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend-flask/ .
COPY common/ ./common/
COPY test_support/ ./test_support/
CMD ["flask", "--app", "wsgi:app", "run", "--host=0.0.0.0", "--port=8001", "--reload"]
