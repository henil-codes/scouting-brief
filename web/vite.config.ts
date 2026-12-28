import { cpSync, existsSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import type { Plugin } from "vite";
import { defineConfig } from "vitest/config";

const at = (path: string) => fileURLToPath(new URL(path, import.meta.url));

/** Only `--mode real` ever touches the match data. Everything else uses the made-up files. */
export const dataFolder = (mode: string) => at(mode === "real" ? "./public/data" : "../fixtures/synthetic");

/** Serves the chosen folder at /data/, and copies its JSON files into the build. */
function appData(folder: string, outDir: string): Plugin {
  return {
    name: "app-data",
    configureServer(server) {
      server.middlewares.use("/data", (req, res) => {
        // No dots allowed before ".json", so a request cannot leave the folder.
        const file = /^\/([\w-]+(?:\/[\w-]+)?\.json)(?:\?|$)/.exec(req.url ?? "")?.[1];
        if (!file || !existsSync(`${folder}/${file}`)) {
          res.statusCode = 404;
          res.end();
          return;
        }
        res.setHeader("Content-Type", "application/json");
        res.setHeader("Cache-Control", "no-store");
        res.end(readFileSync(`${folder}/${file}`));
      });
    },
    writeBundle() {
      if (!existsSync(`${folder}/index.json`)) this.error("No app data. Run `python -m pipeline.export` first.");
      cpSync(folder, `${outDir}/data`, { recursive: true, filter: (path) => !path.endsWith(".md") });
    },
  };
}

export default defineConfig(({ mode }) => {
  const outDir = at(mode === "real" ? "./dist/real" : "./dist/synthetic");
  return {
    plugins: [react(), tailwindcss(), appData(dataFolder(mode), outDir)],
    // Off, because Vite would copy public/data/ (match data) into every build.
    publicDir: false,
    build: { outDir, emptyOutDir: true },
    test: {
      environment: "jsdom",
      setupFiles: "./src/test/setup.ts",
      env: { DATA_FOLDER: dataFolder(mode) },
    },
  };
});
