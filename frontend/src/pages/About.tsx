import { type ResultTable, resultTables } from "../api";
import { useLabels } from "../labels";
import { useLoad } from "../useLoad";

function Table({ table }: { table: ResultTable }) {
  return (
    <figure className="mt-4 overflow-x-auto">
      <figcaption className="font-semibold">{table.name.replaceAll("_", " ")}</figcaption>
      <table className="mt-1 w-full border-collapse bg-white text-left text-sm">
        <thead>
          <tr>
            {table.columns.map((column) => (
              <th key={column} scope="col" className="border-b-2 border-line px-3 py-2">
                {column}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {table.rows.map((row, i) => (
            <tr key={i}>
              {row.map((cell, j) => (
                <td key={j} className="border-b border-line px-3 py-2 tabular-nums">
                  {cell}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </figure>
  );
}

export function About() {
  const labels = useLabels();
  const tables = useLoad(resultTables, []);
  return (
    <>
      <h1 className="text-2xl font-bold">{labels.aboutTitle}</h1>
      <p className="mt-2 max-w-prose">{labels.aboutText}</p>

      <h2 className="mt-8 text-lg font-semibold">{labels.pipeline}</h2>
      {/* Follows "Lane 3: a query" in docs/architecture/ARCHITECTURE.md. */}
      <ol className="mt-3 grid gap-6 md:grid-cols-[repeat(3,1fr)_2fr_1fr] md:gap-7">
        {labels.steps.map(([title, detail], i) => (
          <li key={title} className="relative rounded-lg border border-line bg-white p-3">
            <strong className="block">{title}</strong>
            <span className="text-sm text-soft">{detail}</span>
            {i < labels.steps.length - 1 && (
              <span
                aria-hidden
                className="absolute -bottom-6 left-1/2 text-dev md:top-1/2 md:-right-6 md:bottom-auto md:left-auto md:-translate-y-1/2"
              >
                <span className="md:hidden">↓</span>
                <span className="hidden md:inline">→</span>
              </span>
            )}
          </li>
        ))}
      </ol>

      <h2 className="mt-8 text-lg font-semibold">{labels.results}</h2>
      {tables.state === "loading" && <p>{labels.loading}</p>}
      {tables.state === "failed" && <p role="alert">{labels.loadFailed}</p>}
      {tables.state === "ready" &&
        (tables.value.length === 0 ? (
          <p className="mt-1">{labels.noResults}</p>
        ) : (
          tables.value.map((table) => <Table key={table.name} table={table} />)
        ))}
    </>
  );
}
