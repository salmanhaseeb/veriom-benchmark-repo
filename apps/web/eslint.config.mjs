// Flat config (ESLint 9+). Replaces `.eslintrc.json`: ESLint 9 no longer loads
// the eslintrc format by default, and `next lint` was removed in Next.js 16, so
// linting now invokes `eslint` directly. The preset is unchanged — this is the
// same `next/core-web-vitals` rule set the previous config extended.
import nextCoreWebVitals from "eslint-config-next/core-web-vitals";

const config = [
  {
    ignores: [".next/**", "node_modules/**", "next-env.d.ts", "playwright-report/**", "test-results/**"],
  },
  ...nextCoreWebVitals,
  {
    rules: {
      // `react-hooks/set-state-in-effect` is new in eslint-plugin-react-hooks v7,
      // which ships with eslint-config-next 16. It flags pre-existing, working
      // code in src/lib/auth-context.tsx. Silencing it keeps this dependency
      // upgrade behaviour-preserving; adopting the rule would require an
      // application refactor that is out of scope for FIX-001.
      "react-hooks/set-state-in-effect": "off",
    },
  },
];

export default config;
