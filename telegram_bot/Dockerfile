FROM python:3.12-slim
RUN pip install --no-cache-dir "psycopg[binary]==3.2.*"
ENV TZ=Asia/Almaty PYTHONUNBUFFERED=1
WORKDIR /app
COPY bot.py deadlines.json /app/
VOLUME /data
CMD ["python", "/app/bot.py"]
