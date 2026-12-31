import { useContext, useState } from "react";
import { analyze, ask, type Method, search } from "../api";
import { LanguageContext, METHOD_NAMES, METHOD_NOTES, useLabels } from "../labels";
import { AnswerView } from "../parts/AnswerView";
import { PassageCard } from "../parts/PassageCard";
import { QueryReading } from "../parts/QueryReading";
import { SearchBox } from "../parts/SearchBox";
import { METHODS, type Place, searchTerms } from "../text";
import { useLoad } from "../useLoad";

type Go = (change: Partial<Place>) => void;

function MethodPicker({ place, go, loaded }: { place: Place; go: Go; loaded: Method[] }) {
  const labels = useLabels();
  const language = useContext(LanguageContext);
  return (
    <fieldset className="mt-5">
      <legend className="mb-1 text-soft">{labels.method}</legend>
      <div className="flex flex-wrap gap-2">
        {METHODS.map((method) => (
          <label
            key={method}
            className="rounded-lg border border-line bg-white px-3 py-1.5 has-checked:border-dev has-checked:ring-1 has-checked:ring-dev has-focus-visible:outline-3 has-focus-visible:outline-amber-500 has-disabled:bg-transparent has-disabled:text-soft"
          >
            <input
              type="radio"
              name="method"
              className="sr-only"
              checked={place.method === method}
              disabled={!loaded.includes(method)}
              onChange={() => go({ method })}
            />
            <span className="font-semibold">{METHOD_NAMES[method]}</span>
            <span className="block text-xs text-soft">
              {loaded.includes(method) ? METHOD_NOTES[method][language] : labels.notReady}
            </span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}

function Found({ query, method }: { query: string; method: Place["method"] }) {
  const labels = useLabels();
  const [attempt, setAttempt] = useState(0);
  const inputs = [query, method, attempt];
  const reading = useLoad((signal) => analyze(query, signal), [query, attempt]);
  const found = useLoad((signal) => search(query, method, signal), inputs);
  const answer = useLoad((signal) => ask(query, method, signal), inputs);
  const terms = reading.state === "ready" ? searchTerms(reading.value.tokens) : [];

  const showPassage = (pid: string) => {
    const card = document.getElementById(`passage-${pid}`);
    card?.scrollIntoView({ block: "center" });
    card?.focus({ preventScroll: true });
  };

  if (found.state === "failed") {
    return (
      <div role="alert" className="mt-8">
        <p>{labels.failed}</p>
        <button
          type="button"
          onClick={() => setAttempt(attempt + 1)}
          className="mt-2 rounded border border-dev bg-white px-4 py-2 text-dev"
        >
          {labels.retry}
        </button>
      </div>
    );
  }
  return (
    <>
      {reading.state === "ready" && <QueryReading analysis={reading.value} />}
      <section aria-live="polite" className="mt-6 border-l-4 border-dev bg-white p-4">
        <h2 className="font-semibold">{labels.answer}</h2>
        {answer.state === "loading" && <p className="text-soft">{labels.answering}</p>}
        {answer.state === "failed" && <p>{labels.answerFailed}</p>}
        {answer.state === "ready" && (
          <AnswerView answer={answer.value.body} onCite={showPassage} />
        )}
      </section>
      <section className="mt-8">
        <h2 className="font-semibold">
          {labels.passages}
          {found.state === "ready" && found.value.totalMs !== null && (
            <span className="ml-2 text-sm font-normal text-soft">
              {METHOD_NAMES[found.value.methodUsed]}, {Math.round(found.value.totalMs)} ms
            </span>
          )}
        </h2>
        {found.state === "loading" && <p className="text-soft">{labels.searching}</p>}
        {found.state === "ready" && (
          <>
            {found.value.methodUsed !== method && (
              <p className="text-sm">
                {labels.fallback(METHOD_NAMES[method], METHOD_NAMES[found.value.methodUsed])}
              </p>
            )}
            {found.value.body.results.length === 0 && <p>{labels.nothing}</p>}
            <ol className="mt-2 grid gap-3">
              {found.value.body.results.map((result) => (
                <PassageCard
                  key={result.pid}
                  id={`passage-${result.pid}`}
                  result={result}
                  terms={terms}
                />
              ))}
            </ol>
          </>
        )}
      </section>
    </>
  );
}

export function Search({ place, go, loaded }: { place: Place; go: Go; loaded: Method[] }) {
  const labels = useLabels();
  return (
    <>
      <h1 className="mb-4 text-2xl font-bold sm:text-3xl">{labels.tagline}</h1>
      <SearchBox query={place.query} onSearch={(query) => go({ query })} />
      <MethodPicker place={place} go={go} loaded={loaded} />
      {place.query && <Found query={place.query} method={place.method} />}
    </>
  );
}
