FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 SQLITE_PATH=/data/db.sqlite3 HOME=/tmp

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN DJANGO_SECRET_KEY=build-only python manage.py collectstatic --noinput \
 && chmod +x entrypoint.sh \
 && useradd --no-create-home app \
 && mkdir /data && chown app /data
USER app
VOLUME /data
EXPOSE 8000
ENTRYPOINT ["./entrypoint.sh"]
