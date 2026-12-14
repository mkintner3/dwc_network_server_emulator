"""Container healthcheck: the main listeners accept connections and the
NAS/conntest server answers HTTP."""

import socket
import sys

TCP_PORTS = [29900, 29901, 28910, 29920, 8000, 9002, 9003]


def main():
    for port in TCP_PORTS:
        socket.create_connection(("127.0.0.1", port), 5).close()

    s = socket.create_connection(("127.0.0.1", 9000), 5)
    s.sendall("GET / HTTP/1.0\r\nHost: conntest.nintendowifi.net\r\n\r\n")
    reply = ""
    while True:  # read to EOF so the server never writes to a closed socket
        chunk = s.recv(1024)
        if not chunk:
            break
        reply += chunk
    s.close()
    if " 200 " not in reply.split("\r\n", 1)[0]:
        raise Exception("conntest replied: %r" % reply[:80])


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("unhealthy: %s" % e)
        sys.exit(1)
