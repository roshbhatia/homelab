#!/bin/sh
set -eu

LAN_DOMAIN="${LAN_DOMAIN:-__HOMELAB_SITE_SITE_DOMAIN_1__}"
GATEWAY_NAME="${GATEWAY_NAME:-lan}"
GATEWAY_NS="${GATEWAY_NS:-gateway}"
OWNED="homelab.io/managed-by=lan-expose"

kubectl get svc -A -l homelab.io/expose=true -o json > /tmp/svc.json

want=""
n=0
while read -r line; do
  [ -n "$line" ] || continue
  ns="${line%%|*}"; rest="${line#*|}"
  name="${rest%%|*}"; rest="${rest#*|}"
  port="${rest%%|*}"; host="${rest#*|}"

  want="$want $ns/$name-lan-auto"
  n=$((n + 1))

  kubectl apply -f - <<ROUTE
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: $name-lan-auto
  namespace: $ns
  labels:
    homelab.io/managed-by: lan-expose
spec:
  parentRefs:
    - name: $GATEWAY_NAME
      namespace: $GATEWAY_NS
      sectionName: https
  hostnames:
    - $host
  rules:
    - backendRefs:
        - name: $name
          port: $port
ROUTE
  echo "[lan-expose] $ns/$name -> https://$host (port $port)"
done <<EOF
$(jq -r --arg d "$LAN_DOMAIN" '
    .items[]
    | .metadata.namespace + "|" + .metadata.name + "|"
      + ( ( .metadata.annotations["homelab.io/port"]
            // ( .spec.ports[0].port | tostring ) ) )
      + "|" + ( .metadata.annotations["homelab.io/lan-host"]
                // ( .metadata.name + "." + $d ) )
  ' /tmp/svc.json)
EOF

kubectl get httproutes.gateway.networking.k8s.io -A -l "$OWNED" \
  -o jsonpath='{range .items[*]}{.metadata.namespace}/{.metadata.name}{"\n"}{end}' \
  | while read -r existing; do
    [ -n "$existing" ] || continue
    case " $want " in
      *" $existing "*) continue ;;
    esac
    echo "[lan-expose] pruning $existing"
    kubectl -n "${existing%%/*}" delete httproute "${existing#*/}"
  done

echo "[lan-expose] reconciled $n service(s)"

kubectl get ingress -A -o json > /tmp/ingresses.json
kubectl get service -A -o json > /tmp/services.json
kubectl get httproute -A -o json > /tmp/routes.json
jq -n --arg gateway "$GATEWAY_NAME" --arg namespace "$GATEWAY_NS" \
  --arg domain "$LAN_DOMAIN" --arg tailnet "${TAILNET_DOMAIN:-__HOMELAB_SITE_TAILNET_DOMAIN_2__}" \
  --slurpfile ingresses /tmp/ingresses.json --slurpfile services /tmp/services.json \
  --slurpfile routes /tmp/routes.json -f /etc/lan-expose/ingress-routes.jq > /tmp/desired.json

if jq -e '.items | length > 0' /tmp/desired.json >/dev/null; then
  kubectl apply -f /tmp/desired.json
fi

jq -r --slurpfile desired /tmp/desired.json '
  def key: .metadata.namespace + "/" + .metadata.name;
  ($desired[0].items | map(key)) as $keep
  | .items[] | select(.metadata.labels["homelab.io/managed-by"] == "lan-ingress")
  | key | select(IN($keep[]) | not)
' /tmp/routes.json > /tmp/obsolete-routes
while IFS=/ read -r ns name; do
  kubectl -n "$ns" delete httproute "$name" --ignore-not-found
done < /tmp/obsolete-routes
