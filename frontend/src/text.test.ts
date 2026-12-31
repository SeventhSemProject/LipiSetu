import { expect, test } from "vitest";
import { markMatches, readPlace, searchTerms, splitAnswer, writePlace } from "./text";

test("search terms include spellings and leave out very short words", () => {
  const terms = searchTerms([
    { text: "Nepal", tag: "rom", candidates: ["नेपाल", "नेपाल्"] },
    { text: "ko", tag: "rom", candidates: ["को"] },
    { text: "???", tag: "other", candidates: [] },
  ]);
  expect(terms).toEqual(["nepal", "नेपाल", "नेपाल्"]);
});

test("a word matches with an ending attached, and the text is unchanged", () => {
  const text = "यो नेपालको राजधानी हो।";
  const pieces = markMatches(text, ["नेपाल"]);
  expect(pieces.filter((piece) => piece.match)).toEqual([{ text: "नेपालको", match: true }]);
  expect(pieces.map((piece) => piece.text).join("")).toBe(text);
});

test("citations are split from the answer", () => {
  expect(splitAnswer("काठमाडौँ हो। [1][2]")).toEqual(["काठमाडौँ हो। ", { cite: 1 }, { cite: 2 }]);
});

test("an address survives a round trip, and a bad one is safe", () => {
  const place = { page: "compare", query: "सगरमाथा & height?", method: "A" } as const;
  expect(readPlace(writePlace(place))).toEqual(place);
  expect(readPlace("#/nowhere?method=best")).toEqual({ page: "search", query: "", method: "C" });
});
