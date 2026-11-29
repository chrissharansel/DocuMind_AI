FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HOME=/opt/copilot

WORKDIR /opt/copilot-runtime
ARG COPILOT_SDK_VERSION=2.0.4
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates libstdc++6 libgcc-s1 \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir "microsoft-copilot-sdk==${COPILOT_SDK_VERSION}" \
    && python -m copilot download-runtime --in-process

COPY server.py ./server.py
EXPOSE 10000
CMD ["python", "server.py"]
