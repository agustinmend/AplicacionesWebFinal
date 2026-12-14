FROM python:3.12.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY backend-django/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend-django/ .
COPY shared_auth/ ./shared_auth/
COPY test_support/ ./test_support/
CMD ["sh", "-c", "python manage.py ensure_schema && python manage.py migrate --noinput && exec python manage.py runserver 0.0.0.0:8000 --noreload"]
