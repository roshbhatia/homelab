def route($name; $ns; $listener; $hosts; $rules):
  {
    apiVersion: "gateway.networking.k8s.io/v1",
    kind: "HTTPRoute",
    metadata: {
      name: $name, namespace: $ns,
      labels: {"homelab.io/managed-by": "lan-ingress"}
    },
    spec: {
      parentRefs: [{name: $gateway, namespace: $namespace, sectionName: $listener}],
      hostnames: $hosts,
      rules: $rules
    }
  };

def existing_hosts($listener):
  $routes[0].items[]
  | select(.metadata.labels["homelab.io/managed-by"] != "lan-ingress")
  | .metadata.namespace as $ns
  | select(any(.spec.parentRefs[]?;
      .name == $gateway and (.namespace // $ns) == $namespace
      and (.sectionName // $listener) == $listener
      and (.kind // "Gateway") == "Gateway"))
  | .spec.hostnames[]?;

def backend_rule($ns; $service_ports):
  .backend.service as $backend
  | select($backend.name != null)
  | (if .pathType == "Exact" then "Exact"
    elif .pathType == "Prefix" or (.pathType == "ImplementationSpecific" and .path == "/") then "PathPrefix"
    else empty end) as $type
  | (.path // "/") as $path
  | ($backend.port.number // $service_ports[$ns][$backend.name][$backend.port.name // ""]) as $port
  | select($port != null)
  | {
      matches: [{path: {type: $type, value: $path}}],
      backendRefs: [{name: $backend.name, port: $port}]
    };

def ingress_routes($existing; $service_ports):
  [$ingresses[0].items[]
    | select(.spec.ingressClassName == "tailscale" and .metadata.annotations["homelab.io/expose"] != "false")
    | .metadata.namespace as $ns
    | .spec.rules[]?
    | select((.host // "") | endswith("." + $tailnet))
    | (.host | rtrimstr("." + $tailnet)) as $stem
    | select($stem | test("^[a-z0-9]([a-z0-9-]*[a-z0-9])?$"))
    | ($stem + "." + $domain) as $host
    | select(($host | IN($existing[])) | not)
    | .http.paths as $paths
    | [$paths[]? | backend_rule($ns; $service_ports)] as $rules
    | select(($rules | length) > 0 and ($rules | length) == ($paths | length))
    | {stem: $stem, host: $host, ns: $ns, rules: $rules}]
  | group_by(.host)[]
  | unique
  | select(length == 1) | .[0]
  | route(.stem + ".lan-ingress"; .ns; "https"; [.host]; .rules);

def alias_routes($hosts; $existing):
  $hosts[]
  | . as $host
  | select(endswith("." + $domain))
  | rtrimstr("." + $domain) as $stem
  | select($stem | test("^[a-z0-9]([a-z0-9-]*[a-z0-9])?$"))
  | [($stem + ".local"), ($stem + ".__HOMELAB_SITE_SITE_HOST_3__.local")]
  | map(select(IN($existing[]) | not))
  | select(length > 0)
  | route($stem + ".lan-alias"; $namespace; "http"; .; [{
      filters: [{type: "RequestRedirect", requestRedirect: {scheme: "https", hostname: $host, statusCode: 302}}]
    }]);

(reduce $services[0].items[] as $service ({};
  reduce ($service.spec.ports[]? | select(.name != null)) as $port (.;
    .[$service.metadata.namespace][$service.metadata.name][$port.name] = $port.port))) as $service_ports
| [existing_hosts("https")] as $https_hosts
| [existing_hosts("http")] as $http_hosts
| [ingress_routes($https_hosts; $service_ports)] as $https_routes
| (($https_hosts + [$https_routes[].spec.hostnames[]]) | unique) as $lan_hosts
| {apiVersion: "v1", kind: "List", items: ($https_routes + [alias_routes($lan_hosts; $http_hosts)])}
