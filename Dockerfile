FROM n8nio/n8n:latest

USER root

# Debian packages (PAS apk)
RUN apk add --no-cache \
    python3 py3-virtualenv py3-pip \
    pandoc \
    libreoffice \
    ttf-dejavu fontconfig \
    inotify-tools \
    curl file dos2unix

# Venv Python + libs
RUN python3 -m venv /opt/venv && \
    /opt/venv/bin/pip install --no-cache-dir --upgrade pip && \
    /opt/venv/bin/pip install --no-cache-dir docxtpl

# DOCX -> HTML tool
RUN npm install -g mammoth

# work tree
RUN mkdir -p /data/output/tmp /data/cvs /data/templates /data/scripts /data/logs \
 && chown -R node:node /data

ENV PATH="/opt/venv/bin:${PATH}"

COPY data/scripts/watch_cvs.sh /scripts/watch_cvs.sh
COPY data/scripts/entrypoint.sh /entrypoint.sh

RUN dos2unix /scripts/watch_cvs.sh /entrypoint.sh && \
    chmod +x /scripts/watch_cvs.sh /entrypoint.sh

ENTRYPOINT ["/bin/sh", "/entrypoint.sh"]

USER node
