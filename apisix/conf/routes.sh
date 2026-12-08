#!/bin/sh

set -eu

: "${APISIX_ADMIN_KEY:?Set APISIX_ADMIN_KEY to the key configured in APISIX}"
ADMIN_API_URL="${APISIX_ADMIN_URL:-http://127.0.0.1:9180/apisix/admin}"
ADMIN_API_URL="${ADMIN_API_URL%/}"

create_route() {
    route_id=$1
    uri=$2
    backend=$3
    count=$4

    printf 'Creating route: %s\n' "$route_id"

    curl --fail-with-body --silent --show-error \
        --request PUT "$ADMIN_API_URL/routes/$route_id" \
        --header "X-API-KEY: $APISIX_ADMIN_KEY" \
        --header "Content-Type: application/json" \
        --data-binary @- <<JSON
{
  "uri": "$uri",
  "plugins": {
    "limit-count": {
      "count": $count,
      "time_window": 60,
      "rejected_code": 429,
      "key_type": "var",
      "key": "http_x_real_ip",
      "policy": "local"
    }
  },
  "upstream": {
    "type": "roundrobin",
    "nodes": {
      "$backend": 1
    }
  }
}
JSON

    printf '\n'
}

create_route signup /signup backend1:5000 5
create_route login /login backend2:5000 5
create_route logout /logout backend2:5000 5
create_route dashboard /dashboard backend2:5000 5

printf 'APISIX routes configured.\n'
