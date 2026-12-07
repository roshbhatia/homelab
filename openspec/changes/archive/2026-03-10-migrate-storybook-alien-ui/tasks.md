## 1. Setup & Ladle Removal

- [x] 1.1 Remove `@ladle/react` dependency and `ladle` scripts from `apps/lib/ui-components/package.json`.
- [x] 1.2 Delete `.ladle` configuration directory and any Ladle-specific artifacts.
- [x] 1.3 Install Storybook dependencies (`storybook`, `@storybook/react-vite`, `@storybook/addon-essentials`, `@storybook/addon-interactions`).
- [x] 1.4 Initialize `.storybook/main.ts` and `.storybook/preview.tsx`.
- [x] 1.5 Update `package.json` scripts to include `storybook` and `build-storybook`.

## 2. The Terminal Environment (Storybook Configuration)

- [x] 2.1 Update `apps/lib/design-tokens/src/colors.ts` with true black/amber/green MU-TH-UR 6000 high-contrast hex codes.
- [x] 2.2 Update `apps/lib/design-tokens/src/globals.css` (or equivalent) to enforce `IoskeleyMono`, `rounded-none`, and `uppercase` globally.
- [x] 2.3 Create `apps/lib/ui-components/.storybook/terminal-theme.css` containing the CRT scanlines, vignette, and phosphor glow CSS.
- [x] 2.4 Inject `terminal-theme.css` into `.storybook/preview.tsx`.
- [x] 2.5 Build a custom Storybook Decorator in `.storybook/preview.tsx` that wraps all stories in the CRT visual container.

## 3. Component Architecture & Story Scaffolding

- [x] 3.1 Refactor the `src/stories/` folder structure into `Archives`, `Hardware`, `Terminals`, and `Ship_Systems`.
- [x] 3.2 Write a script or methodically scaffold a `*.stories.tsx` file for each component located in `src/components/ui/`.
- [x] 3.3 Verify all stories load successfully in the Storybook UI without throwing reference errors.

## 4. Component Re-Skinning (The Weyland-Yutani Aesthetic)

- [x] 4.1 Update `Button` to support the `terminal` variant (transparent background, thick solid border, inverted hover).
- [x] 4.2 Update `Card` to remove drop shadows and add high-contrast borders and block headers.
- [x] 4.3 Update `Badge` and `Progress` to use blocky, segmented designs (`[■■■□]`).
- [x] 4.4 Update `Table` to use terminal green colors, explicit structural borders, and uppercase tracking.
- [x] 4.5 Update `Input` fields to simulate a command prompt cursor input.

## 5. Verification & Documentation

- [x] 5.1 Write MDX documentation for the Typography and Color Palette spec within Storybook.
- [x] 5.2 Test the component library build process to ensure Vite exports the components and types correctly.
- [x] 5.3 Build the static Storybook site and confirm the global decorators compile and render correctly.
