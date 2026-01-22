# Project Atlas

Project Atlas is an internal documentation portal for the Automation monorepo.

## Run (dev server)

1. Install dependencies:

```bash
npm install
```

2. Start the dev server:

```bash
npm run dev
```

3. Open the UI:

- `http://localhost:3005/`

Notes:

- The dev server prefers port `3005`, falls back to `3006`, and if both are in use it will pick a random available port (check the terminal output).
- The dev server binds to all interfaces, so from another device you can use `http://<your-lan-ip>:<port>/`.

## Run (preview built assets)

1. Build:

```bash
npm run build
```

2. Serve the build:

```bash
npm run preview
```

3. Open:

- `http://localhost:3005/` (or whatever port Vite prints)

## Support Service (optional)

The home page shows `Support ...` and `Live Stats ...` based on the Support Service backend:

- Health: `GET ${VITE_SUPPORT_SERVICE_BASE_URL}/health`
- Live stats: `GET ${VITE_SUPPORT_SERVICE_BASE_URL}/support/stats/live`

Configuration:

- Default is loaded from `project-atlas.env` (override via environment variable if needed):

```bash
VITE_SUPPORT_SERVICE_BASE_URL=http://localhost:8020
```

If the variable is missing you will see `Support Unconfigured` / `Live Stats Unconfigured`.
If it is set but the backend is down you will see `Offline`.

## Why are there two Admin Panels?

The sidebar and home cards are driven by `src/data/projectTree.ts`. It intentionally defines both:

- `admin-panel` (legacy)
- `admin-panel-new` (replacement)

---

## Template Notes (React + TypeScript + Vite)

This template provides a minimal setup to get React working in Vite with HMR and some ESLint rules.

Currently, two official plugins are available:

- [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react) uses [Babel](https://babeljs.io/) (or [oxc](https://oxc.rs) when used in [rolldown-vite](https://vite.dev/guide/rolldown)) for Fast Refresh
- [@vitejs/plugin-react-swc](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react-swc) uses [SWC](https://swc.rs/) for Fast Refresh

## React Compiler

The React Compiler is not enabled on this template because of its impact on dev & build performances. To add it, see [this documentation](https://react.dev/learn/react-compiler/installation).

## Expanding the ESLint configuration

If you are developing a production application, we recommend updating the configuration to enable type-aware lint rules:

```js
export default defineConfig([
  globalIgnores(['dist']),
  {
    files: ['**/*.{ts,tsx}'],
    extends: [
      // Other configs...

      // Remove tseslint.configs.recommended and replace with this
      tseslint.configs.recommendedTypeChecked,
      // Alternatively, use this for stricter rules
      tseslint.configs.strictTypeChecked,
      // Optionally, add this for stylistic rules
      tseslint.configs.stylisticTypeChecked,

      // Other configs...
    ],
    languageOptions: {
      parserOptions: {
        project: ['./tsconfig.node.json', './tsconfig.app.json'],
        tsconfigRootDir: import.meta.dirname,
      },
      // other options...
    },
  },
])
```

You can also install [eslint-plugin-react-x](https://github.com/Rel1cx/eslint-react/tree/main/packages/plugins/eslint-plugin-react-x) and [eslint-plugin-react-dom](https://github.com/Rel1cx/eslint-react/tree/main/packages/plugins/eslint-plugin-react-dom) for React-specific lint rules:

```js
// eslint.config.js
import reactX from 'eslint-plugin-react-x'
import reactDom from 'eslint-plugin-react-dom'

export default defineConfig([
  globalIgnores(['dist']),
  {
    files: ['**/*.{ts,tsx}'],
    extends: [
      // Other configs...
      // Enable lint rules for React
      reactX.configs['recommended-typescript'],
      // Enable lint rules for React DOM
      reactDom.configs.recommended,
    ],
    languageOptions: {
      parserOptions: {
        project: ['./tsconfig.node.json', './tsconfig.app.json'],
        tsconfigRootDir: import.meta.dirname,
      },
      // other options...
    },
  },
])
```
