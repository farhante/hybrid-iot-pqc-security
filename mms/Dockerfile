FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --system --uid 10002 --create-home mms && mkdir -p /data && chown -R 10002:10002 /data
COPY subscriber.py validation.py ./
USER 10002
CMD ["python", "-u", "subscriber.py"]
