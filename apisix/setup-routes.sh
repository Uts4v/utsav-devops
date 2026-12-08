
#!/bin/bash

ADMIN_KEY="46870a77ee8e27955101f9f0f372ae63b00947b02c04d6b827bc381d7790a5c4"

create_route() {
    ID=$1
    URI=$2
    BACKEND=$3
    COUNT=$4

    echo "Creating route: $ID"

    curl -i -X PUT \
      "http://localhost:9180/apisix/admin/routes/$ID" \
      -H "X-API-KEY: $ADMIN_KEY" \
      -H "Content-Type: application/json" \
      -d "{
        \"uri\": \"$URI\",
        \"plugins\": {
          \"limit-count\": {
            \"count\": $COUNT,
            \"time_window\": 60,
            \"rejected_code\": 429,
            \"key_type\": \"var\",
            \"key\": \"http_x_real_ip\",
            \"policy\": \"local\"
          }
        },
        \"upstream\": {
          \"type\": \"roundrobin\",
          \"nodes\": {
            \"$BACKEND\": 1
          }
        }
      }"
}

create_route signup /signup backend1:5000 5
create_route login /login backend2:5000 5
create_route logout /logout backend2:5000 20
create_route dashboard /dashboard backend2:5000 60

echo "APISIX routes configured!"
