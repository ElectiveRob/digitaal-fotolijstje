FROM python:3.12-alpine
WORKDIR /app
COPY app/ /app/
# Bestanden leesbaar maken voor de niet-root gebruiker, ongeacht de rechten op de host
RUN chmod -R a+rX /app
ENV PHOTO_DIR=/photos PHOTO_COUNT=20 SLIDE_SECONDS=15 REFRESH_MINUTES=60 PORT=8080 \
    PYTHONUNBUFFERED=1
RUN adduser -D -H fotolijstje
USER fotolijstje
EXPOSE 8080
HEALTHCHECK --interval=60s --timeout=5s CMD wget -qO- http://127.0.0.1:8080/health || exit 1
CMD ["python", "server.py"]
