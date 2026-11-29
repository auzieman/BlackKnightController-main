FROM alpine@sha256:d56c381f961d307a21b3ca004cf1e3910f106644aefb1f43e654c8a56c4fd395
RUN apk add --no-cache py3-pyftpdlib=2.2.0-r1 && mkdir -p /data/downloads /data/uploads /run/ftp
COPY server.py /app/server.py
USER 10001:10001
EXPOSE 2121 30000-30009
CMD ["python3", "-u", "/app/server.py"]
