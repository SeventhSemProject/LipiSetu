import { type DependencyList, useEffect, useState } from "react";

export type Load<T> =
  | { state: "loading" }
  | { state: "failed" }
  | { state: "ready"; value: T };

/** Load data when the inputs change. An older request is cancelled, so it cannot win. */
export function useLoad<T>(load: (signal: AbortSignal) => Promise<T>, inputs: DependencyList) {
  const [result, setResult] = useState<Load<T>>({ state: "loading" });
  useEffect(() => {
    const controller = new AbortController();
    setResult({ state: "loading" });
    load(controller.signal).then(
      (value) => !controller.signal.aborted && setResult({ state: "ready", value }),
      () => !controller.signal.aborted && setResult({ state: "failed" }),
    );
    return () => controller.abort();
  }, inputs);
  return result;
}
