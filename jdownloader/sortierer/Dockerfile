# Sortierer mit Virenscanner: Python + ClamAV (offizielles ClamAV-Image gibt es nicht für ARM64)
FROM python:3.13-alpine
RUN apk add --no-cache clamav-scanner clamav-libunrar freshclam \
 && printf 'DatabaseDirectory /clamdb\nDatabaseMirror database.clamav.net\nChecks 4\nForeground no\nLogTime yes\n' > /etc/clamav/freshclam.conf
COPY start.sh /start.sh
CMD ["sh", "/start.sh"]
