FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 SQLITE_PATH=/data/db.sqlite3

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN chmod +x entrypoint.sh \
 && useradd --no-create-home app \
 && mkdir /data && chown app /data
USER app
VOLUME /data
EXPOSE 8000
ENTRYPOINT ["./entrypoint.sh"]
