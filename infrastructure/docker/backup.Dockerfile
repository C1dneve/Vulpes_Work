FROM postgres:16-alpine
COPY infrastructure/backup/backup.sh /usr/local/bin/vulpes-backup
RUN chmod 0755 /usr/local/bin/vulpes-backup
ENTRYPOINT ["/usr/local/bin/vulpes-backup"]
