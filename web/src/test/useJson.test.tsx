import { renderHook, waitFor } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { useJson } from "../data/useJson";

it("never shows the old file while the new one loads", async () => {
  vi.stubGlobal("fetch", (url: string) =>
    url.endsWith("a.json") ? Promise.resolve(new Response('"a"')) : new Promise(() => {}),
  );
  const { result, rerender } = renderHook(({ file }) => useJson<string>(file), { initialProps: { file: "a.json" } });
  await waitFor(() => expect(result.current).toEqual({ status: "ready", data: "a" }));
  rerender({ file: "b.json" });
  expect(result.current).toEqual({ status: "loading" });
});

it("treats an error response as a failure, even with a JSON body", async () => {
  vi.stubGlobal("fetch", () => Promise.resolve(new Response("{}", { status: 500 })));
  const { result } = renderHook(() => useJson<object>("a.json"));
  await waitFor(() => expect(result.current).toEqual({ status: "failed" }));
});
