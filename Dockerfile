FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/* \
    && git config --system --add safe.directory '*'

COPY pyproject.toml README.md LICENSE ./
COPY relnote/ relnote/

RUN pip install --no-cache-dir .

LABEL org.opencontainers.image.title="relnote" \
      org.opencontainers.image.description="Turn a git range into clean GitHub release notes." \
      org.opencontainers.image.source="https://github.com/loki-inu/relnote" \
      org.opencontainers.image.url="https://loki-inu.github.io/relnote/" \
      org.opencontainers.image.licenses="MIT"

WORKDIR /repo
ENTRYPOINT ["relnote"]
CMD ["--help"]
