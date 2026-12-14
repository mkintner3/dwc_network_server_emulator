# DWC network server emulator (Python 2.7).
#
# Python 2.7 and Debian buster are end-of-life. The image is pinned by
# digest so the build stays reproducible, and nothing is installed with
# apt (buster's apt repositories are gone from the main Debian mirrors),
# so no sources.list rewriting is needed. Python packages come from PyPI
# with exact versions (requirements.txt).
FROM python:2.7.18-slim-buster@sha256:6c1ffdff499e29ea663e6e67c9b6b9a3b401d554d2c9f061f9a45344e3992363

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_PYTHON_VERSION_WARNING=1 \
    PIP_NO_CACHE_DIR=1 \
    DWC_DATA_DIR=/opt/dwc/data

WORKDIR /opt/dwc

COPY requirements.txt .
RUN pip install pip==20.3.4 setuptools==44.1.1 wheel==0.37.1 \
 && pip install -r requirements.txt

COPY . .

RUN useradd --system --home-dir /opt/dwc --shell /usr/sbin/nologin dwc \
 && mkdir -p data logs \
 && chown dwc:dwc data logs

USER dwc

# 28910 server browser, 29900 GPCM, 29901 GPSP, 29920 gamestats (TCP)
# 27900 QR, 27901 NATNEG (UDP)
# 8000 sake/storage, 9000 NAS/conntest, 9002 gamestats HTTP, 9003 DLS1
# (HTTP, normally reached through the proxy on port 80)
# 9009 admin page, 9998 register page
EXPOSE 28910 29900 29901 29920 27900/udp 27901/udp \
       8000 9000 9002 9003 9009 9998

HEALTHCHECK --interval=30s --timeout=10s --start-period=20s --retries=3 \
    CMD ["python", "docker/healthcheck.py"]

CMD ["python", "master_server.py"]
