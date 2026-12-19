FROM python:3.12-alpine

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt \
    && addgroup -S meter && adduser -S -G meter -u 10001 meter
COPY --chown=meter:meter simulator.py ./simulator.py
USER 10001:10001
CMD ["python", "simulator.py"]
