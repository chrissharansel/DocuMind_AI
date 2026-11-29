FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HOME=/var/lib/copilot \
    COPILOT_HOME=/var/lib/copilot/.copilot

WORKDIR /opt/copilot-runtime

# Install the same Python SDK version used by the API so its bundled runtime
# resolver downloads the protocol-compatible standalone runtime automatically.
ARG COPILOT_SDK_VERSION=2.0.4
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir "microsoft-copilot-sdk==${COPILOT_SDK_VERSION}" \
    && python -m copilot download-runtime \
    && RUNTIME_BIN="$(find /var/lib/copilot/.cache /root/.cache -type f -name copilot-runtime 2>/dev/null | head -n 1)" \
    && test -n "$RUNTIME_BIN" \
    && ln -s "$RUNTIME_BIN" /usr/local/bin/copilot-runtime \
    && chmod +x /usr/local/bin/copilot-runtime

COPY start.sh /usr/local/bin/start-copilot-runtime
RUN chmod +x /usr/local/bin/start-copilot-runtime \
    && mkdir -p /var/lib/copilot/.copilot

EXPOSE 4321
ENTRYPOINT ["/usr/local/bin/start-copilot-runtime"]
