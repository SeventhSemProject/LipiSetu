import { useContext } from "react";
import type { Analysis, Tag } from "../api";
import { LanguageContext, SCRIPT_NAMES, TAG_NAMES, useLabels } from "../labels";

const COLOURS: Record<Tag, string> = {
  dev: "border-dev text-dev",
  rom: "border-rom text-rom",
  eng: "border-eng text-eng",
  num: "border-slate-400 text-soft",
  other: "border-slate-300 text-soft",
};

/** Each typed word with its script, and under it the Devanagari spellings that are searched. */
export function QueryReading({ analysis }: { analysis: Analysis }) {
  const language = useContext(LanguageContext);
  const labels = useLabels();
  return (
    <section aria-label={labels.howRead} className="mt-6">
      <h2 className="font-semibold">
        {labels.howRead}:{" "}
        <span className="font-normal">{SCRIPT_NAMES[analysis.detected_script][language]}</span>
      </h2>
      <ul className="mt-2 flex flex-wrap gap-x-5 gap-y-3">
        {analysis.tokens
          .filter((token) => token.tag !== "other")
          .map((token, i) => (
            <li key={i} className={`border-t-3 pt-1 ${COLOURS[token.tag]}`}>
              <div className="text-xs">{TAG_NAMES[token.tag][language]}</div>
              <div className="text-lg text-ink">{token.text}</div>
              {token.candidates.length > 0 && (
                <div className="text-dev">
                  <span className="sr-only">{labels.spelledAs}: </span>
                  <span className="text-lg">{token.candidates[0]}</span>
                  {token.candidates.length > 1 && (
                    <span className="block text-sm text-soft">
                      {token.candidates.slice(1).join(", ")}
                    </span>
                  )}
                </div>
              )}
            </li>
          ))}
      </ul>
      {!analysis.transliterator_ok && <p className="mt-2 text-sm">{labels.noModel}</p>}
    </section>
  );
}
