## 1. Setup & Environment

- [x] 1.1 Install `xterm` and `@xterm/addon-fit` in `apps/homepage`.
- [x] 1.2 Update `index.css` to return to the Amber/Green phosphor theme.
- [x] 1.3 Remove unused `Radar` and `DataStream` from `App.tsx`.

## 2. Layout Overhaul

- [x] 2.1 Restructure `App.tsx` into a high-density "HUD" top and a "Terminal" body.
- [x] 2.2 Scale down and reposition the `Orbital View` (Planet Art) to the top right.
- [x] 2.3 Position the `Service Directory` list directly under the `__HOMELAB_SITE_SITE_HOST_2__` title.
- [x] 2.4 Remove the `TerminalBoot` sequence logic.

## 3. Xterm.js Integration

- [x] 3.1 Create a `Terminal` component wrapping `xterm.js`.
- [x] 3.2 Implement `ttyd` sidecar in the `apps/homepage/k8s/deployment.yaml`.
- [x] 3.3 Connect the frontend terminal to the `ttyd` WebSocket.
- [x] 3.4 Style the `xterm.js` instance with the design system tokens.

## 4. Final Polish & Verification

- [x] 4.1 Re-verify ROSS-CORP branding and legal text in the footer.
- [x] 4.2 Test the terminal responsiveness using the `addon-fit`.
- [x] 4.3 Verify the build and automated deployment pipeline.
