FROM python:3.14.10-alpine3.25
WORKDIR /app
COPY requirements.txt .
RUN apk add --no-cache freetype qhull libstdc++ \
    && apk add --no-cache --virtual .build-deps build-base freetype-dev qhull-dev pkgconf \
    && pip install --no-cache-dir --no-deps \
        --config-settings=setup-args=-Dsystem-freetype=true \
        --config-settings=setup-args=-Dsystem-qhull=true "$(grep '^matplotlib==' requirements.txt)" \
    && pip install --no-cache-dir -r requirements.txt \
    && apk del .build-deps
COPY . .
CMD ["python", "-m", "weather"]
