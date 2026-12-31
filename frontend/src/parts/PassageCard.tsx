import { type ReactNode, useState } from "react";
import { passage, type Result } from "../api";
import { useLabels } from "../labels";
import { markMatches } from "../text";
import { useLoad } from "../useLoad";

export function Marked({ text, terms }: { text: string; terms: string[] }) {
  return markMatches(text, terms).map((piece, i) =>
    piece.match ? <mark key={i}>{piece.text}</mark> : piece.text,
  );
}

function FullPassage({ pid, terms }: { pid: string; terms: string[] }) {
  const labels = useLabels();
  const loaded = useLoad((signal) => passage(pid, signal), [pid]);
  if (loaded.state === "loading") return <p>{labels.loading}</p>;
  if (loaded.state === "failed") return <p>{labels.loadFailed}</p>;
  return (
    <>
      <p className="whitespace-pre-line" lang="ne">
        <Marked text={loaded.value.text} terms={terms} />
      </p>
      <a href={loaded.value.url} target="_blank" rel="noreferrer">
        {labels.wikipedia}
      </a>
    </>
  );
}

export function PassageCard(props: {
  result: Result;
  terms: string[];
  id?: string;
  note?: ReactNode;
}) {
  const { result, terms, id, note } = props;
  const labels = useLabels();
  const [open, setOpen] = useState(false);
  return (
    <li
      id={id}
      tabIndex={-1}
      className="rounded-lg border border-line bg-white p-4 target:border-dev focus:border-dev focus:outline-2 focus:outline-dev"
    >
      <div className="flex items-baseline gap-2">
        <span className="text-soft">{result.rank}.</span>
        <h3 className="text-lg font-semibold" lang="ne">
          <Marked text={result.title} terms={terms} />
        </h3>
        <span className="ml-auto shrink-0 text-sm text-soft">{note ?? result.score.toPrecision(3)}</span>
      </div>
      <div className="mt-1">
        {open ? (
          <FullPassage pid={result.pid} terms={terms} />
        ) : (
          <p lang="ne">
            <Marked text={result.snippet} terms={terms} />
          </p>
        )}
      </div>
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
        className="mt-1 py-1 text-sm text-dev underline underline-offset-2"
      >
        {open ? labels.close : labels.readAll}
      </button>
    </li>
  );
}
