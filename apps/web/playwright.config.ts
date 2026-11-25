import { defineConfig } from "@playwright/test";

// Requiere el stack en ejecución (API + web + datos demo). Ver docs/runbooks/LOCAL_DEVELOPMENT.md.
export default defineConfig({
  testDir: "./e2e",
  timeout: 30_000,
  retries: 0,
  use: { baseURL: process.env.E2E_BASE_URL ?? "http://localhost:3000" },
});
