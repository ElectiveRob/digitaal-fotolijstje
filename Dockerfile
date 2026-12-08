# Debian-slim i.p.v. Alpine: daarvoor bestaan kant-en-klare wheels voor ARM (Raspberry Pi)
FROM python:3.15-slim
WORKDIR /app
# Beveiligingsupdates van Debian meenemen
RUN apt-get update && apt-get upgrade -y --no-install-recommends && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
# Na installatie pip/setuptools verwijderen: niet nodig om te draaien, en ze bevatten
# zelf (meegeleverde) pakketten met bekende kwetsbaarheden
RUN pip install --no-cache-dir -r requirements.txt \
    && pip uninstall -y pip setuptools wheel
COPY app/ /app/
# Bestanden leesbaar maken voor de niet-root gebruiker, ongeacht de rechten op de host
RUN chmod -R a+rX /app && useradd --system --no-create-home fotolijstje \
    && mkdir /cache && chown fotolijstje /cache
ENV PHOTO_DIR=/photos CACHE_DIR=/cache PHOTO_COUNT=20 SLIDE_SECONDS=15 MINUTES_PER_PHOTO=3 PORT=8080 \
    PYTHONUNBUFFERED=1
USER fotolijstje
VOLUME /cache
EXPOSE 8080
HEALTHCHECK --interval=60s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health')" || exit 1
CMD ["sh", "-c", "exec uvicorn main:app --host 0.0.0.0 --port ${PORT} --no-access-log"]
