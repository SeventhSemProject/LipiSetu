import { useContext } from "react";
import { analyze, type Method, search, type SearchResponse, type Timed } from "../api";
import { LanguageContext, METHOD_NAMES, METHOD_NOTES, useLabels } from "../labels";
import { PassageCard } from "../parts/PassageCard";
import { QueryReading } from "../parts/QueryReading";
import { SearchBox } from "../parts/SearchBox";
import { type Place, searchTerms } from "../text";
import { type Load, useLoad } from "../useLoad";

const SHOWN = 5;

function Column(props: {
  method: Method;
  found: Load<Timed<SearchResponse>>;
  other: Load<Timed<SearchResponse>>;
  terms: string[];
}) {
  const { method, found, other, terms } = props;
  const labels = useLabels();
  const language = useContext(LanguageContext);
  const otherPids =
    other.state === "ready"
      ? new Set(other.value.body.results.slice(0, SHOWN).map((result) => result.pid))
      : null;
  return (
    <section>
      <h2 className="text-lg font-semibold">{METHOD_NAMES[method]}</h2>
      <p className="text-sm text-soft">{METHOD_NOTES[method][language]}</p>
      {found.state === "loading" && <p>{labels.searching}</p>}
      {found.state === "failed" && <p role="alert">{labels.failed}</p>}
      {found.state === "ready" && (
        <>
          {found.value.methodUsed !== method && (
            <p className="text-sm">
              {labels.fallback(METHOD_NAMES[method], METHOD_NAMES[found.value.methodUsed])}
            </p>
          )}
          {found.value.body.results.length === 0 && (
            <p className="mt-2 rounded-lg border border-line p-4">{labels.nothing}</p>
          )}
          <ol className="mt-2 grid gap-3">
            {found.value.body.results.slice(0, SHOWN).map((result) => (
              <PassageCard
                key={result.pid}
                result={result}
                terms={terms}
                note={
                  otherPids && (otherPids.has(result.pid) ? labels.inBoth : labels.onlyHere)
                }
              />
            ))}
          </ol>
        </>
      )}
    </section>
  );
}

function Columns({ query }: { query: string }) {
  const reading = useLoad((signal) => analyze(query, signal), [query]);
  const typed = useLoad((signal) => search(query, "bm25", signal), [query]);
  const fused = useLoad((signal) => search(query, "C", signal), [query]);
  const terms = reading.state === "ready" ? searchTerms(reading.value.tokens) : [];
  return (
    <>
      {reading.state === "ready" && <QueryReading analysis={reading.value} />}
      <div className="mt-6 grid gap-8 md:grid-cols-2 md:gap-6">
        <Column method="bm25" found={typed} other={fused} terms={terms} />
        <Column method="C" found={fused} other={typed} terms={terms} />
      </div>
    </>
  );
}

export function Compare(props: { place: Place; go: (change: Partial<Place>) => void }) {
  const labels = useLabels();
  return (
    <>
      <h1 className="mb-4 text-2xl font-bold">{labels.compareIntro}</h1>
      <SearchBox query={props.place.query} onSearch={(query) => props.go({ query })} />
      {props.place.query && <Columns query={props.place.query} />}
    </>
  );
}
