# Debian-slim i.p.v. Alpine: daarvoor bestaan kant-en-klare wheels voor ARM (Raspberry Pi)
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ /app/
# Bestanden leesbaar maken voor de niet-root gebruiker, ongeacht de rechten op de host
RUN chmod -R a+rX /app && useradd --system --no-create-home fotolijstje \
    && mkdir /cache && chown fotolijstje /cache
ENV PHOTO_DIR=/photos CACHE_DIR=/cache PHOTO_COUNT=20 SLIDE_SECONDS=15 REFRESH_MINUTES=60 PORT=8080 \
    PYTHONUNBUFFERED=1
USER fotolijstje
VOLUME /cache
EXPOSE 8080
HEALTHCHECK --interval=60s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health')" || exit 1
CMD ["sh", "-c", "exec uvicorn main:app --host 0.0.0.0 --port ${PORT} --no-access-log"]
