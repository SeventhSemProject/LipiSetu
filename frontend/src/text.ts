import type { Method, Token } from "./api";

export interface Piece {
  text: string;
  match: boolean;
}

/** Words of a query to mark in passages: as typed, plus their Devanagari spellings. */
export function searchTerms(tokens: Token[]): string[] {
  const terms = tokens
    .filter((token) => token.tag !== "other")
    .flatMap((token) => [token.text, ...token.candidates]);
  // One- and two-letter words such as को and छ would mark half the passage.
  return [...new Set(terms.map((term) => term.toLowerCase()))].filter((term) => term.length > 2);
}

/**
 * Split text so that matching words can be marked. A word also matches with an ending
 * attached: नेपालको matches नेपाल. This only marks exact spellings; ranking is done in the API.
 */
export function markMatches(text: string, terms: string[]): Piece[] {
  const pieces: Piece[] = [];
  for (const part of text.split(/([\p{L}\p{M}\p{N}\u200c\u200d]+)/u)) {
    if (!part) continue;
    const word = part.toLowerCase();
    const match = terms.some((term) => word.startsWith(term));
    const last = pieces.at(-1);
    if (last && last.match === match) last.text += part;
    else pieces.push({ text: part, match });
  }
  return pieces;
}

export type AnswerPart = string | { cite: number };

/** Split "… [1] …" into text and citation numbers. */
export function splitAnswer(answer: string): AnswerPart[] {
  return answer
    .split(/(\[\d+\])/)
    .filter(Boolean)
    .map((part) => {
      const number = /^\[(\d+)\]$/.exec(part);
      return number ? { cite: Number(number[1]) } : part;
    });
}

export type Page = "search" | "compare" | "about";

export interface Place {
  page: Page;
  query: string;
  method: Method;
}

const PAGES: Page[] = ["search", "compare", "about"];
export const METHODS: Method[] = ["bm25", "dense", "A", "B", "C"];

/** The address after #, so that a search can be shared and the back button works. */
export function readPlace(hash: string): Place {
  const [path = "", search = ""] = hash.replace(/^#\/?/, "").split("?");
  const params = new URLSearchParams(search);
  return {
    page: PAGES.find((page) => page === path) ?? "search",
    query: params.get("q")?.trim().slice(0, 512) ?? "",
    method: METHODS.find((method) => method === params.get("method")) ?? "C",
  };
}

export function writePlace({ page, query, method }: Place): string {
  const params = new URLSearchParams();
  if (query) params.set("q", query);
  if (method !== "C") params.set("method", method);
  return `#/${page}${params.size ? `?${params}` : ""}`;
}
