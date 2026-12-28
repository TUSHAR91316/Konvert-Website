FROM python:3.15-slim

# CI passes the week number, so cached packages still get weekly security updates
ARG OS_WEEK=

# LibreOffice without its windows, Java and databases, which conversions never
# use; the fonts it would bring, so documents keep their look; and Tesseract,
# which reads scanned pages
RUN apt-get update && apt-get install -y --no-install-recommends \
  libreoffice-writer-nogui \
  libreoffice-calc-nogui \
  libreoffice-impress-nogui \
  libreoffice-draw-nogui \
  libreoffice-math-nogui \
  tesseract-ocr \
  tesseract-ocr-eng \
  fonts-crosextra-caladea \
  fonts-crosextra-carlito \
  fonts-dejavu \
  fonts-droid-fallback \
  fonts-liberation \
  fonts-liberation-sans-narrow \
  fonts-linuxlibertine \
  fonts-noto-core \
  fonts-noto-mono \
  fonts-noto-ui-core \
  fonts-opensymbol \
  fonts-sil-gentium \
  fonts-sil-gentium-basic \
  fonts-urw-base35 \
  && apt-get clean && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python deps
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app

# Run as an unprivileged user
RUN useradd --create-home --uid 1000 konvert && chown -R konvert /app
USER konvert

# Expose port (Cloud Run sets PORT env var, defaults to 8080 usually)
EXPOSE 8080

# Use shell form to expand variables
CMD sh -c "uvicorn main:app --host 0.0.0.0 --port \${PORT:-8080} --no-server-header"
