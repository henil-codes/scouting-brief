import { existsSync, readFileSync } from "node:fs";
import { vi } from "vitest";

/** fixtures/synthetic/, or web/public/data/ under `npm run test:real`. Set in vite.config.ts. */
const folder = process.env.DATA_FOLDER ?? "";

export const readData = <T>(file: string): T => JSON.parse(readFileSync(`${folder}/${file}`, "utf-8")) as T;

/** Answers the app's requests from the folder, and with a 404 for `missing` files. */
export function serveData(missing: readonly string[] = []) {
  vi.stubGlobal("fetch", (url: string) => {
    const file = url.replace(/^\/data\//, "");
    const found = !missing.includes(file) && existsSync(`${folder}/${file}`);
    return Promise.resolve(new Response(found ? readFileSync(`${folder}/${file}`, "utf-8") : null, { status: found ? 200 : 404 }));
  });
}
