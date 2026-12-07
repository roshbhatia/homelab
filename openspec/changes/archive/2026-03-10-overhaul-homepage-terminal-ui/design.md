## Context

The homelab homepage (__HOMELAB_SITE_SITE_HOST_2__ Machine Report) currently serves as a central hub for service links. It uses a custom-drawn ASCII planet and simple connectivity checks. We are upgrading this to match the rest of the ecosystem's new "Alien" aesthetic.

## Goals / Non-Goals

**Goals:**
- Replicate all existing functionality (service links, connectivity checks, ASCII planet) in a React application.
- Leverage `@homelab/ui-components` for all UI elements.
- Implement an immersive "black and white" terminal theme.
- Add decorative terminal elements (Radar, DataStream) to fill the screen space.

**Non-Goals:**
- We are not changing the underlying data (services list).
- We are not adding new complex backend integrations at this stage.

## Decisions

1. **Vite + React**: Chosen for speed and consistency with other apps in the repo.
2. **Local Package Linking**: Using `file:` dependencies in `package.json` to reference `ui-components` and `design-tokens`.
3. **Black and White Theme**: Specifically requested by the user, overriding the standard amber/green default while keeping the terminal effects.
4. **Boot Sequence**: Using the `TerminalBoot` component to provide an "authentic" hardware startup feel.

## Risks / Trade-offs

- **Risk**: Connectivity checks might be blocked by CORS depending on how services are configured.
  - **Mitigation**: Using `no-cors` mode in `fetch` as the original implementation did.
- **Risk**: ASCII art scaling on mobile.
  - **Mitigation**: Using responsive `pre` tags and smaller font sizes for mobile viewports.
