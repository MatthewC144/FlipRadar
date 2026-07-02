import { copyFileSync } from "node:fs";
import { resolve } from "node:path";
import { defineConfig } from "vite";

export default defineConfig(({ mode }) => {
  const e2eMode = mode === "e2e";
  const fixtureMode = e2eMode || mode === "test";
  const outDir = e2eMode ? "dist-e2e" : "dist";

  return {
    define: {
      __FLIPRADAR_E2E_PROXY_URL__: JSON.stringify(
        e2eMode ? "http://127.0.0.1:8877/runtime-message" : null,
      ),
      __FLIPRADAR_EXECUTION_MODE__: JSON.stringify(
        fixtureMode ? "fixture" : "live",
      ),
    },
    plugins: e2eMode
      ? [
          {
            name: "flipradar-e2e-manifest",
            closeBundle() {
              copyFileSync(
                resolve(__dirname, "e2e/manifest.json"),
                resolve(__dirname, outDir, "manifest.json"),
              );
            },
          },
        ]
      : [],
    build: {
      outDir,
      emptyOutDir: true,
      rollupOptions: {
        input: {
          "content-script": resolve(__dirname, "src/content.ts"),
          "service-worker": resolve(__dirname, "src/service-worker.ts"),
        },
        output: {
          entryFileNames: "[name].js",
          chunkFileNames: "shared-[hash].js",
          format: "es",
        },
      },
    },
  };
});
