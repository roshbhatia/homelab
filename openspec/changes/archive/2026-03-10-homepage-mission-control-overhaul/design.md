## Context

The homelab management experience is split between a "cool" homepage and a "useful" dashboard. We want to merge them into a single, high-fidelity "Mission Control" interface that provides both aesthetic satisfaction and deep functional utility (terminal access, real-time metrics).

## Goals / Non-Goals

**Goals:**
- Merge dashboard monitoring into the homepage.
- Deploy a real metrics backend (Prometheus).
- Enhance the terminal with interactive command injection.
- Create a unified, high-density HUD layout.

**Non-Goals:**
- We are not building a custom metrics aggregator; we are using Prometheus.
- We are not changing the core authentication/access model (Tailscale).

## Decisions

1. **Prometheus as Data Source**: Use `kube-prometheus-stack` for cluster-wide visibility. The homepage will query the Prometheus API directly or via a proxy.
2. **Contextual Command API**: The `Terminal` component will expose an imperative handle. The `ServiceDirectory` will pass service names to this handle to trigger `kubectl` commands.
3. **High-Density HUD Hierarchy**: The HUD will occupy the top 30% of the screen, with the Terminal taking the bottom 70%.
4. **Interactive `ttyd`**: Update `ttyd` configuration to enable write access (`-W`) and provide a bash/zsh shell by default.

## Risks / Trade-offs

- **Risk**: Prometheus resource usage on a small cluster.
  - **Mitigation**: Use a trimmed-down `kube-prometheus-stack` configuration with shorter retention periods.
- **Risk**: Command injection security.
  - **Mitigation**: Commands are hardcoded templates (e.g., `kubectl logs [name]`) where only the service name is injected from a known-good list.
