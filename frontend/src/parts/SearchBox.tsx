import { useEffect, useState } from "react";
import { useLabels } from "../labels";

const EXAMPLES = ["sagarmatha kati aglo cha", "सगरमाथा कति अग्लो छ?", "Mount Everest kati height cha?"];

export function SearchBox({ query, onSearch }: { query: string; onSearch: (q: string) => void }) {
  const labels = useLabels();
  const [text, setText] = useState(query);
  useEffect(() => setText(query), [query]);

  return (
    <form
      role="search"
      onSubmit={(event) => {
        event.preventDefault();
        if (text.trim()) onSearch(text.trim());
      }}
    >
      <label htmlFor="question" className="mb-1 block text-soft">
        {labels.inputLabel}
      </label>
      <div className="flex gap-2">
        <input
          id="question"
          type="search"
          value={text}
          maxLength={512}
          autoComplete="off"
          autoCapitalize="none"
          spellCheck={false}
          placeholder={labels.placeholder}
          onChange={(event) => setText(event.target.value)}
          className="min-w-0 flex-1 rounded-lg border border-slate-400 bg-white px-4 py-3 text-lg"
        />
        <button type="submit" className="rounded-lg bg-dev px-5 font-semibold text-white">
          {labels.search}
        </button>
      </div>
      <div className="mt-3 flex flex-wrap items-center gap-2 text-sm">
        <span className="text-soft">{labels.try}:</span>
        {EXAMPLES.map((example) => (
          <button
            key={example}
            type="button"
            onClick={() => onSearch(example)}
            className="rounded-full border border-line bg-white px-3 py-1.5 hover:border-dev"
          >
            {example}
          </button>
        ))}
      </div>
    </form>
  );
}
