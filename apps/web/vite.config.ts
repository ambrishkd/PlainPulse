import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

const rootPkg = JSON.parse(
    readFileSync(resolve(import.meta.dirname, "../../package.json"), "utf-8"),
) as { version: string };

export default defineConfig({
    plugins: [react(), tailwindcss()],
    define: {
        __APP_VERSION__: JSON.stringify(rootPkg.version),
    },
    server: {
        port: 5173,
        proxy: {
            "/api": "http://localhost:8000",
            "/healthz": "http://localhost:8000",
        },
    },
    test: {
        environment: "happy-dom",
    },
});
