FROM python:3.12-alpine
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && adduser -D -u 10006 siem && mkdir -p /data && chown -R 10006:10006 /data
COPY adapter.py .
USER 10006
CMD ["python", "-u", "adapter.py"]
