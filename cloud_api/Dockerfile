FROM python:3.12-slim

WORKDIR /app

COPY cloud_api/requirements.txt /app/cloud_api/requirements.txt
RUN pip install --no-cache-dir -r /app/cloud_api/requirements.txt

COPY cloud_api /app/cloud_api
COPY backend /app/backend
COPY agent/tools/license.py /app/agent/tools/license.py

ENV ENV=production
EXPOSE 8001

CMD ["sh", "-c", "uvicorn cloud_api.main:app --host 0.0.0.0 --port ${PORT:-8001}"]
