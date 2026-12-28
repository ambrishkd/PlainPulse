import { resolve } from "node:path";
import { defineConfig } from "vitest/config";

export default defineConfig({
    build: {
        outDir: resolve(import.meta.dirname, "../../apps/web/public"),
        emptyOutDir: false,
        minify: "oxc",
        lib: {
            entry: resolve(import.meta.dirname, "src/index.ts"),
            name: "PlainPulse",
            formats: ["iife"],
            fileName: () => "pulse.js",
        },
    },
    test: {
        environment: "happy-dom",
    },
});
