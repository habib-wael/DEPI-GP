#!/usr/bin/env bash
set -euo pipefail
mode=$1
ip=$2
name=depi-public-https
conf=/etc/depi-public-https/nginx.conf
cert_name="depi-traffic-$ip"
test "$(id -u)" -eq 0
[[ $ip =~ ^([0-9]{1,3}\.){3}[0-9]{1,3}$ ]]
token=$(curl -fsS --max-time 5 -X PUT -H 'X-aws-ec2-metadata-token-ttl-seconds: 60' http://169.254.169.254/latest/api/token)
actual=$(curl -fsS --max-time 5 -H "X-aws-ec2-metadata-token: $token" http://169.254.169.254/latest/meta-data/public-ipv4)
[[ $actual == "$ip" ]]
test "$(docker inspect -f '{{index .Config.Labels "com.docker.compose.project"}}' depi-traffic-nginx-1)" = depi-traffic
image=$(docker inspect -f '{{.Image}}' depi-traffic-nginx-1)
curl -fsS --max-time 8 http://127.0.0.1:8081/api/traffic/summary | python3 -c 'import json,sys; assert json.load(sys.stdin)["total_roads"] == 5'
if docker container inspect "$name" >/dev/null 2>&1; then
    test "$(docker inspect -f '{{index .Config.Labels "depi.purpose"}}' "$name")" = public-dashboard
    existing=true
else
    existing=false
fi
test -z "$(ss -Hln 'sport = :80')"
if ! "$existing"; then test -z "$(ss -Hln 'sport = :443')"; fi
if [[ $mode == check ]]; then exit 0; fi
test "$mode" = enable
if ! test -x /snap/bin/certbot; then snap install --classic certbot; fi
certdir="/etc/letsencrypt/live/$cert_name"
if ! test -f "$certdir/fullchain.pem"; then
    /snap/bin/certbot certonly --standalone --preferred-profile shortlived --ip-address "$ip" --cert-name "$cert_name" --register-unsafely-without-email
fi
openssl x509 -in "$certdir/fullchain.pem" -noout -checkip "$ip" | grep -Fq 'does match'
openssl x509 -in "$certdir/fullchain.pem" -noout -checkend 3600
install -d -m 755 /etc/depi-public-https
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
cat > "$tmp" <<'NGINX'
events {}
http {
    limit_req_zone $binary_remote_addr zone=dashboard:1m rate=10r/s;
    server {
        listen 443 ssl;
        server_name _;
        ssl_certificate /tls/fullchain.pem;
        ssl_certificate_key /tls/privkey.pem;
        ssl_protocols TLSv1.2 TLSv1.3;
        limit_req_status 429;
        location ~ ^/(?:$|index\.html$|style\.css$|script\.js$|vendor/chart\.umd\.min\.js$|api/traffic(?:/(?:summary|alerts|alert-history|peak-hours))?$) {
            limit_except GET { deny all; }
            limit_req zone=dashboard burst=30 nodelay;
            proxy_set_header Host localhost;
            proxy_pass http://127.0.0.1:8081;
        }
        location / { return 404; }
    }
}
NGINX
if test -e "$conf"; then cmp -s "$tmp" "$conf"; else install -m 644 "$tmp" "$conf"; fi
# The live PEMs are relative symlinks into the matching archive directory.
mounts=(-v "$conf:/etc/nginx/nginx.conf:ro"
        -v "$certdir:/tls:ro"
        -v "/etc/letsencrypt/archive/$cert_name:/archive/$cert_name:ro")
docker run --rm --network none "${mounts[@]}" --entrypoint nginx "$image" -t
if "$existing"; then
    docker start "$name" >/dev/null
    docker exec "$name" nginx -s reload
else
    docker run --detach --network host --restart unless-stopped --label depi.purpose=public-dashboard \
        --name "$name" "${mounts[@]}" --entrypoint nginx "$image" -g 'daemon off;'
fi
hook=/etc/letsencrypt/renewal-hooks/deploy/depi-dashboard-reload
install -d -m 755 "$(dirname "$hook")"
printf '#!/bin/sh\n[ "$RENEWED_LINEAGE" = "%s" ] || exit 0\nexec /usr/bin/docker exec %s nginx -s reload\n' "$certdir" "$name" > "$tmp"
if test -e "$hook"; then cmp -s "$tmp" "$hook"; else install -m 755 "$tmp" "$hook"; fi
systemctl is-active --quiet snap.certbot.renew.timer
curl --fail --silent --show-error --retry 4 --retry-connrefused --connect-to "$ip:443:127.0.0.1:443" "https://$ip/api/traffic/summary" >/dev/null
