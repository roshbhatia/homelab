# Apps

Multi-application architecture with shared design system and component library.

## Structure

```
apps/
├── lib/
│   ├── design-tokens/      # Design system: colors, typography, spacing
│   └── ui-components/      # Reusable React components (Button, Card, etc.)
├── dashboard/              # Main dashboard application
└── README.md              # This file
```

## Adding a New App

1. Create a new directory under `apps/`:
   ```bash
   mkdir -p apps/my-app/src
   ```

2. Create `package.json` with shared dependencies:
   ```json
   {
     "name": "my-app",
     "private": true,
     "dependencies": {
       "react": "^19.2.0",
       "react-dom": "^19.2.0",
       "@homelab/design-tokens": "file:../lib/design-tokens",
       "@homelab/ui-components": "file:../lib/ui-components"
     }
   }
   ```

3. Create Vite config with path aliases:
   ```javascript
   // vite.config.ts
   import path from 'path';
   export default {
     resolve: {
       alias: {
         '@/lib': path.resolve(__dirname, '../lib'),
       },
     },
   };
   ```

4. Create `tsconfig.json` with paths:
   ```json
   {
     "compilerOptions": {
       "paths": {
         "@/lib/*": ["../lib/*"]
       }
     }
   }
   ```

5. Import design tokens in your CSS:
   ```css
   @import '@homelab/design-tokens/css';
   @import '@homelab/design-tokens/fonts';
   ```

6. Use components:
   ```tsx
   import { Button, Card } from '@homelab/ui-components';
   ```

## Design System

The `apps/lib/design-tokens` package exports:
- **Colors**: Black-metal palette with status indicators
- **Typography**: IoskeleyMono monospace font system
- **Spacing**: 8px base unit scale

See [`apps/lib/design-tokens/README.md`](./lib/design-tokens/README.md) for details.

## UI Components

The `apps/lib/ui-components` package exports:
- Button
- Card
- Badge
- Table
- Panel
- Modal

See [`apps/lib/ui-components/README.md`](./lib/ui-components/README.md) for usage.

## Developing

### Build design tokens and components
```bash
cd apps/lib/design-tokens
npm run build

cd apps/lib/ui-components
npm run build
```

### Run a specific app
```bash
cd apps/dashboard
npm install
npm run dev
```

### Build for production
```bash
cd apps/dashboard
npm run build
```

## Workspace Configuration

If using npm workspaces or pnpm, configure the root `package.json`:

```json
{
  "workspaces": [
    "apps/lib/design-tokens",
    "apps/lib/ui-components",
    "apps/dashboard"
  ]
}
```

This deduplicates dependencies and allows local package imports.
