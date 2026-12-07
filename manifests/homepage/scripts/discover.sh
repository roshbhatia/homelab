#!/bin/sh
set -eu

TS_DOMAIN="${TS_DOMAIN:-__HOMELAB_SITE_TAILNET_DOMAIN_2__}"
OUT=/tmp/services.json

kubectl get ingress -A -o json > /tmp/ing.json
kubectl get httproutes.gateway.networking.k8s.io -A -o json > /tmp/hr.json \
  2> /dev/null || echo '{"items":[]}' > /tmp/hr.json
kubectl get svc -A -l homelab.io/expose=true -o json > /tmp/svc.json

jq -n \
  --slurpfile ing /tmp/ing.json \
  --slurpfile hr /tmp/hr.json \
  --slurpfile svc /tmp/svc.json \
  --slurpfile desc /etc/discovery/descriptions.json \
  --arg ts "$TS_DOMAIN" '
  def qualify($h): if ($h | test("\\.")) then $h else ($h + "." + $ts) end;
  def key($h): $h | split(".")[0];

  ( $desc[0] ) as $d
  | [ $ing[0].items[]
      | ( .metadata.annotations["homelab.io/description"] // null ) as $note
      | select(.spec.ingressClassName == "tailscale")
      | .spec.rules[]? | select(.host != null)
      | qualify(.host) as $h
      | { name: key($h), ts: ("https://" + $h), note: $note } ]
  + [ $hr[0].items[]
      | ( .metadata.annotations["homelab.io/description"] // null ) as $note
      | .spec.hostnames[]?
      | { name: key(.), lan: ("https://" + .), note: $note } ]
  + [ $svc[0].items[]
      | { name: .metadata.name,
          note: ( .metadata.annotations["homelab.io/description"] // null ),
          internal: ( "http://" + .metadata.name + "."
                      + .metadata.namespace + ".svc.cluster.local:"
                      + ( .spec.ports[0].port | tostring ) ) } ]
  | group_by(.name)
  | map( add
         | . + { label: ( .name | ascii_upcase | gsub("-"; " ") ),
                 desc: ( .note // $d[.name] // "SERVICE" ) }
         | del(.note) )
  | sort_by(.name)
  | { services: . }
  ' > "$OUT"

count=$(jq '.services | length' "$OUT")
echo "[homepage-discovery] discovered $count services"
jq -r '.services[] | "  - \(.name)\t ts=\(.ts // "-")\t lan=\(.lan // "-")"' "$OUT"

kubectl -n homepage create configmap homepage-services \
  --from-file=services.json="$OUT" \
  --dry-run=client -o yaml | kubectl apply -f -
