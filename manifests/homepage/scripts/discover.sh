#!/bin/sh
set -eu

TS_DOMAIN="${TS_DOMAIN:-__HOMELAB_SITE_TAILNET_DOMAIN_2__}"
OUT=/tmp/services.json

kubectl get ingress -A -o json > /tmp/ing.json
kubectl get httproutes.gateway.networking.k8s.io -A -o json > /tmp/hr.json \
  2> /dev/null || echo '{"items":[]}' > /tmp/hr.json
kubectl get svc -A -l homelab.io/expose=true -o json > /tmp/svc.json
kubectl get endpointslices.discovery.k8s.io -A -o json > /tmp/slices.json

jq -n \
  --slurpfile ing /tmp/ing.json \
  --slurpfile hr /tmp/hr.json \
  --slurpfile svc /tmp/svc.json \
  --slurpfile slices /tmp/slices.json \
  --slurpfile desc /etc/discovery/descriptions.json \
  --arg ts "$TS_DOMAIN" '
  def qualify($h): if ($h | test("\\.")) then $h else ($h + "." + $ts) end;
  def key($h): $h | split(".")[0];
  def backend_key($namespace; $name): $namespace + "/" + $name;

  (reduce $slices[0].items[] as $slice ({};
    ($slice.metadata.labels["kubernetes.io/service-name"] // "") as $service
    | backend_key($slice.metadata.namespace; $service) as $backend
    | .[$backend] = (.[$backend] or any($slice.endpoints[]?; .conditions.ready != false))
  )) as $ready
  | def health($backends):
      if ($backends | length) == 0 then "unknown"
      elif all($backends[]; $ready[.] == true) then "ready"
      else "unready" end;

  $desc[0] as $d
  | [ $ing[0].items[]
      | ( .metadata.annotations["homelab.io/description"] // null ) as $note
      | select(.spec.ingressClassName == "tailscale")
      | .metadata.namespace as $ns
      | .spec.rules[]? | select(.host != null)
      | qualify(.host) as $h
      | [.http.paths[]?.backend.service.name | strings | backend_key($ns; .)] as $backends
      | { name: key($h), ts: ("https://" + $h), note: $note, tsHealth: health($backends) } ]
  + [ $hr[0].items[]
      | ( .metadata.annotations["homelab.io/description"] // null ) as $note
      | .metadata.namespace as $ns
      | [ .spec.rules[]?.backendRefs[]?
          | select((.group // "") == "" and (.kind // "Service") == "Service" and .weight != 0)
          | backend_key((.namespace // $ns); .name) ] as $backends
      | .spec.hostnames[]?
      | { name: key(.), lan: ("https://" + .), note: $note, lanHealth: health($backends) } ]
  + [ $svc[0].items[]
      | { name: .metadata.name,
          internalHealth: health([backend_key(.metadata.namespace; .metadata.name)]),
          note: ( .metadata.annotations["homelab.io/description"] // null ),
          internal: ( "http://" + .metadata.name + "."
                      + .metadata.namespace + ".svc.cluster.local:"
                      + ( .spec.ports[0].port | tostring ) ) } ]
  + [{ name: "k9s", ts: ("https://__HOMELAB_SITE_SITE_HOST_3__." + $ts + "/"), note: "KUBERNETES TERMINAL" }]
  | group_by(.name)
  | map( add
         | . + { label: ( .name | ascii_upcase | gsub("-"; " ") ),
                 desc: ( .note // $d[.name] // "SERVICE" ),
                 health: (.tsHealth // .lanHealth // .internalHealth // "unknown") }
         | del(.note, .tsHealth, .lanHealth, .internalHealth) )
  | sort_by(.name)
  | { services: ., generatedAt: (now | todateiso8601) }
  ' > "$OUT"

count=$(jq '.services | length' "$OUT")
echo "[homepage-discovery] discovered $count services"
jq -r '.services[] | "  - \(.name)\t ts=\(.ts // "-")\t lan=\(.lan // "-")"' "$OUT"

kubectl -n homepage create configmap homepage-services \
  --from-file=services.json="$OUT" \
  --dry-run=client -o yaml | kubectl apply -f -
