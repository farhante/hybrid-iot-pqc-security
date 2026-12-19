FROM python:3.12-alpine
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && adduser -D -u 10002 mms && mkdir -p /data && chown -R 10002:10002 /data
COPY subscriber.py .
USER 10002
CMD ["python", "-u", "subscriber.py"]
