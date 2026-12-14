# Optional DNS server (compose profile "dns"): answers Nintendo WFC and
# GameSpy hostnames with HOST_IP and forwards everything else upstream.
FROM alpine:3.21

RUN apk add --no-cache dnsmasq

COPY entrypoint.sh /entrypoint.sh
RUN chmod 755 /entrypoint.sh

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD nslookup conntest.nintendowifi.net 127.0.0.1 >/dev/null || exit 1

ENTRYPOINT ["/entrypoint.sh"]
