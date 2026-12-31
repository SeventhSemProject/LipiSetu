import { useState } from "react";
import { type AskResponse, passage } from "../api";
import { useLabels } from "../labels";
import { splitAnswer } from "../text";
import { useLoad } from "../useLoad";

function Source({ number, pid, title }: { number: number; pid: string; title: string }) {
  const labels = useLabels();
  const loaded = useLoad((signal) => passage(pid, signal), [pid]);
  return (
    <li>
      [{number}] <span lang="ne">{title}</span>
      {loaded.state === "ready" && (
        <>
          {" · "}
          <a href={loaded.value.url} target="_blank" rel="noreferrer">
            {labels.wikipedia}
          </a>
        </>
      )}
    </li>
  );
}

/** The answer. [n] is the n-th passage of answer.results and moves to that passage below. */
export function AnswerView(props: { answer: AskResponse; onCite: (pid: string) => void }) {
  const { answer, onCite } = props;
  const labels = useLabels();
  const [roman, setRoman] = useState(false);
  const cited = answer.results.filter((result) => answer.citations.includes(result.pid));

  return (
    <>
      <p className="mt-2 text-xl" lang={roman ? "ne-Latn" : "ne"}>
        {splitAnswer(roman ? answer.answer_romanized : answer.answer).map((part, i) => {
          if (typeof part === "string") return part;
          const source = cited.find((result) => result.rank === part.cite);
          return source ? (
            <button
              key={i}
              type="button"
              aria-label={`${labels.sources} ${part.cite}: ${source.title}`}
              onClick={() => onCite(source.pid)}
              className="mx-0.5 rounded px-1 text-base font-semibold text-dev underline"
            >
              [{part.cite}]
            </button>
          ) : (
            `[${part.cite}]`
          );
        })}
      </p>
      <p className="mt-1 text-sm text-soft">
        {roman && <strong>{labels.autoRoman}. </strong>}
        {answer.answer_type === "generated" ? labels.generated : labels.extractive}
      </p>
      <label className="mt-2 flex w-fit items-center gap-2 py-1">
        <input
          type="checkbox"
          checked={roman}
          onChange={(event) => setRoman(event.target.checked)}
          className="size-4 accent-dev"
        />
        {labels.showRoman}
      </label>
      {cited.length > 0 && (
        <ul aria-label={labels.sources} className="mt-2 text-sm">
          {cited.map((result) => (
            <Source key={result.pid} number={result.rank} pid={result.pid} title={result.title} />
          ))}
        </ul>
      )}
    </>
  );
}
