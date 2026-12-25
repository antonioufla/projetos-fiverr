FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
# Vazio = Pixel da Meta desligado. Defina META_PIXEL_ID no ambiente do container.
ENV META_PIXEL_ID=""
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
# ROOT_PATH e definido no deploy quando o projeto fica em /nome
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips='*' --root-path \"${ROOT_PATH:-}\""]
