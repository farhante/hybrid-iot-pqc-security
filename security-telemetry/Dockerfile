FROM python:3.12-alpine
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && adduser -D -u 10004 collector && mkdir -p /data && chown -R 10004:10004 /data
COPY collector.py .
USER 10004
CMD ["python", "-u", "collector.py"]
