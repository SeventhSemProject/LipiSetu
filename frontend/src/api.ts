// The API. Types follow contracts/*.schema.json and backend/models.py.

export type Method = "bm25" | "dense" | "A" | "B" | "C";
export type Script = "devanagari" | "romanized" | "english" | "mixed" | "unknown";
export type Tag = "dev" | "rom" | "eng" | "num" | "other";

export interface Result {
  pid: string;
  title: string;
  snippet: string;
  score: number;
  rank: number;
}

export interface SearchResponse {
  detected_script: Script;
  normalized_query: string;
  transliterations: string[];
  results: Result[];
}

export interface AskResponse {
  answer: string;
  answer_romanized: string;
  answer_type: "generated" | "extractive";
  citations: string[];
  results: Result[];
}

export interface Token {
  text: string;
  tag: Tag;
  candidates: string[];
}

export interface Analysis {
  detected_script: Script;
  tokens: Token[];
  transliterator_ok: boolean;
}

export interface Passage {
  pid: string;
  title: string;
  text: string;
  url: string;
}

export interface Health {
  mock: boolean;
  methods: Method[];
  passages: number;
}

export interface ResultTable {
  name: string;
  columns: string[];
  rows: string[][];
}

/** A search or answer, with the method that really ran and how long it took. */
export interface Timed<T> {
  body: T;
  methodUsed: Method;
  totalMs: number | null;
}

async function request(path: string, body?: unknown, signal?: AbortSignal): Promise<Response> {
  const response = await fetch(`/api${path}`, {
    method: body === undefined ? "GET" : "POST",
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
    signal,
  });
  if (!response.ok) throw new Error(`${path} returned ${response.status}`);
  return response;
}

const json = async <T>(path: string, body?: unknown, signal?: AbortSignal): Promise<T> =>
  (await request(path, body, signal)).json() as Promise<T>;

async function timed<T>(
  path: string,
  body: { query: string; k: number; method: Method },
  signal: AbortSignal,
): Promise<Timed<T>> {
  const response = await request(path, body, signal);
  const total = /total;dur=([\d.]+)/.exec(response.headers.get("Server-Timing") ?? "");
  return {
    body: (await response.json()) as T,
    methodUsed: (response.headers.get("X-Method-Used") as Method | null) ?? body.method,
    totalMs: total ? Number(total[1]) : null,
  };
}

export const search = (query: string, method: Method, signal: AbortSignal) =>
  timed<SearchResponse>("/search", { query, method, k: 10 }, signal);
export const ask = (query: string, method: Method, signal: AbortSignal) =>
  timed<AskResponse>("/ask", { query, method, k: 5 }, signal);
export const analyze = (query: string, signal: AbortSignal) =>
  json<Analysis>("/analyze", { query }, signal);
export const health = (signal: AbortSignal) => json<Health>("/health", undefined, signal);
export const passage = (pid: string, signal: AbortSignal) =>
  json<Passage>(`/passage/${encodeURIComponent(pid)}`, undefined, signal);
export const resultTables = (signal: AbortSignal) =>
  json<ResultTable[]>("/results", undefined, signal);
