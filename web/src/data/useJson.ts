import { useEffect, useState } from "react";

export type Loaded<T> =
  | { readonly status: "loading" }
  | { readonly status: "failed" }
  | { readonly status: "ready"; readonly data: T };

/** Loads one of the app's JSON files, such as "teams/s1.json". Null loads nothing. */
export function useJson<T>(file: string | null): Loaded<T> {
  const [result, setResult] = useState<{ file: string; loaded: Loaded<T> } | null>(null);

  useEffect(() => {
    if (file === null) return;
    const abort = new AbortController();
    fetch(`${import.meta.env.BASE_URL}data/${file}`, { signal: abort.signal })
      .then((response) => {
        if (!response.ok) throw new Error(`${file}: ${response.status}`);
        return response.json() as Promise<T>;
      })
      .then((data) => {
        if (!abort.signal.aborted) setResult({ file, loaded: { status: "ready", data } });
      })
      .catch(() => {
        if (!abort.signal.aborted) setResult({ file, loaded: { status: "failed" } });
      });
    return () => abort.abort();
  }, [file]);

  // Until the new file is here, the old one must not show under the new name.
  return result?.file === file ? result.loaded : { status: "loading" };
}
