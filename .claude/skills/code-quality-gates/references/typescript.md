# TypeScript quality setup (use if /architect picks TS/Next.js)

Pin exact versions (`npm i -E`) and commit `package-lock.json`: typescript, eslint, typescript-eslint, eslint-plugin-security, prettier, vitest, @vitest/coverage-v8, fast-check, dependency-cruiser, knip, zod.

## tsconfig essentials
```json
{ "compilerOptions": {
  "strict": true, "noUncheckedIndexedAccess": true, "exactOptionalPropertyTypes": true,
  "noImplicitOverride": true, "noFallthroughCasesInSwitch": true, "noUnusedLocals": true,
  "noUnusedParameters": true, "useUnknownInCatchVariables": true, "verbatimModuleSyntax": true } }
```

## eslint.config.mjs (flat config)
- `tseslint.configs.strictTypeChecked` + `stylisticTypeChecked`, plus `security.configs.recommended`.
- Rules: `complexity: ["error", 10]`, `max-params: ["error", 4]`, `max-lines-per-function: ["error", 50]`, `max-depth: ["error", 3]`, `no-console: "error"` (use the logger), `@typescript-eslint/no-explicit-any: "error"`, `@typescript-eslint/switch-exhaustiveness-check: "error"`.

## dependency-cruiser (layer contract)
- `src/domain` may not import from `src/application|ports|adapters|app` or from any node_module except a tiny allow-list (e.g. `decimal.js`, `zod`).
- `src/application` may not import `src/adapters` or `next`/`react`.
- Forbid circular dependencies and orphans.

## vitest coverage thresholds
`coverage: { provider: "v8", thresholds: { lines: 85, branches: 80, functions: 85, "src/domain/**": { lines: 95, branches: 90 } } }`

## check script (package.json)
`"check": "prettier --check . && eslint . --max-warnings 0 && tsc --noEmit && depcruise src && knip && vitest run --coverage && npm audit --omit=dev --audit-level=high"`

## Idioms
- Zod at every boundary (model output, request bodies, env). `z.infer` types inward.
- Discriminated unions for results and errors; exhaustive `switch` with a `never` check.
- Server-only modules (`import "server-only"`) for anything touching the API key.
