#!/bin/sh
set -eu
umask 077
export API_HOST=127.0.0.1 API_PORT=8000
mkdir -p "${DATA_DIR:-/app/data}" "${UPLOAD_DIR:-/app/uploads}"
if [ "${AUTO_MIGRATE:-1}" = "1" ]; then
    zhangzui db-upgrade
fi
exec "$@"
