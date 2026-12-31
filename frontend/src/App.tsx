import { useEffect, useState } from "react";
import { health } from "./api";
import { LABELS, type Language, LanguageContext } from "./labels";
import { About } from "./pages/About";
import { Compare } from "./pages/Compare";
import { Search } from "./pages/Search";
import { METHODS, type Page, type Place, readPlace, writePlace } from "./text";
import { useLoad } from "./useLoad";

function usePlace(): [Place, (change: Partial<Place>) => void] {
  const [place, setPlace] = useState(() => readPlace(location.hash));
  useEffect(() => {
    const update = () => setPlace(readPlace(location.hash));
    addEventListener("hashchange", update);
    return () => removeEventListener("hashchange", update);
  }, []);
  return [place, (change) => (location.hash = writePlace({ ...place, ...change }))];
}

export function App() {
  const [place, go] = usePlace();
  const [language, setLanguage] = useState<Language>(() =>
    localStorage.getItem("language") === "ne" ? "ne" : "en",
  );
  const server = useLoad(health, []);
  const labels = LABELS[language];

  useEffect(() => {
    document.documentElement.lang = language;
    localStorage.setItem("language", language);
  }, [language]);

  const link = (page: Page) => (
    <a
      key={page}
      href={writePlace({ ...place, page })}
      aria-current={place.page === page ? "page" : undefined}
      className="py-2 text-soft no-underline aria-[current]:font-semibold aria-[current]:text-ink aria-[current]:shadow-[inset_0_-2px] aria-[current]:shadow-dev"
    >
      {labels[page]}
    </a>
  );

  return (
    <LanguageContext value={language}>
      <div className="mx-auto max-w-5xl px-4 pb-16">
        <header className="flex flex-wrap items-center gap-x-6 gap-y-1 border-b border-line py-2">
          <a href="#/search" className="mr-auto text-lg font-bold no-underline">
            लिपि सेतु <span className="text-rom">LipiSetu</span>
          </a>
          <nav className="flex gap-5">{(["search", "compare", "about"] as const).map(link)}</nav>
          <button
            type="button"
            lang={language === "en" ? "ne" : "en"}
            onClick={() => setLanguage(language === "en" ? "ne" : "en")}
            className="rounded border border-line bg-white px-3 py-1.5"
          >
            {language === "en" ? "नेपाली" : "English"}
          </button>
        </header>
        {server.state === "ready" && server.value.mock && (
          <p className="mt-3 rounded border border-amber-400 bg-amber-50 px-3 py-2 text-sm">
            {labels.mock}
          </p>
        )}
        <main className="pt-6">
          {place.page === "search" && <Search
              place={place}
              go={go}
              loaded={server.state === "ready" ? server.value.methods : METHODS}
            />}
          {place.page === "compare" && <Compare place={place} go={go} />}
          {place.page === "about" && <About />}
        </main>
        <footer className="mt-12 text-sm text-soft">{labels.sourceNote}</footer>
      </div>
    </LanguageContext>
  );
}
