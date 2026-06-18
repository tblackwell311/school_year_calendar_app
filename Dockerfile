FROM python:3.11-slim

WORKDIR /app

# System deps for pdfplumber (pdfminer needs no extra libs; keep image small).
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn

COPY . .

ENV PORT=8000 \
    HOST=0.0.0.0 \
    DATA_DIR=/data
VOLUME ["/data"]
EXPOSE 8000

# gunicorn serves the feed; the weekly scheduler runs inside the app process.
# Use a single worker so the in-process scheduler isn't duplicated.
CMD ["sh", "-c", "gunicorn -w 1 -b ${HOST}:${PORT} 'app.web:create_app()'"]
