import { useState } from "react";
import type { Index, Proof, TeamFile } from "../data/types";
import { LICENSED } from "../lib/credits";
import { briefFileName, toMarkdown } from "../lib/markdown";
import { RESPONSES_NOTE } from "../lib/responses";
import { buildSheet, type SheetItem } from "../lib/sheet";

interface Props {
  readonly index: Index;
  readonly proof: Proof;
  readonly team: TeamFile;
  readonly map: string;
}

/** The brief as it prints, with buttons that stay off the paper. */
export function BriefSheet({ index, proof, team, map }: Props) {
  const sheet = buildSheet(index, proof, team, map);
  return (
    <>
      <Actions
        key={`${team.id}-${map}`}
        markdown={toMarkdown(sheet, index.synthetic)}
        fileName={briefFileName(team, map)}
      />
      <section
        aria-labelledby="sheet"
        className={`mt-4 rounded-lg border border-line bg-surface p-4 text-sm sm:p-6 print:mt-0 print:border-0 print:p-0 print:leading-tight ${sheet.items.length > 2 ? "print:text-[7.5pt]" : "print:text-[8pt]"}`}
      >
        <h2 id="sheet" className="text-xl font-semibold print:text-[13pt]">
          {sheet.title}
        </h2>
        <p>
          <strong>{sheet.summary}</strong> <span className="text-muted">{sheet.dates}</span>
        </p>
        {!index.synthetic && <p className="text-muted">{LICENSED}</p>}
        {sheet.items.map((item) => (
          <Item key={item.title} item={item} />
        ))}
        <Lines title="No preparation suggested" lines={sheet.rest} />
        <Lines title="Timing, for context only" lines={sheet.timing} columns />
      </section>
    </>
  );
}

function Item({ item }: { readonly item: SheetItem }) {
  return (
    <section className="mt-4 border-t border-line pt-3 print:mt-1.5 print:break-inside-avoid print:pt-1">
      <h3 className="text-base font-semibold print:text-[9.5pt]">
        {item.verdict}: {item.title}
      </h3>
      {item.facts.map((f) => (
        <p key={f}>{f}</p>
      ))}
      {item.warnings.map((w) => (
        <p key={w}>
          <span aria-hidden="true">&#9888; </span>
          {w}
        </p>
      ))}
      <h4 className="mt-2 font-semibold print:mt-0.5 print:inline">Ways to respond</h4>{" "}
      <p className="text-muted print:inline">
        {RESPONSES_NOTE} {item.responsesNote}
      </p>
      <ol className="list-decimal space-y-1 pl-5 print:space-y-0">
        {item.responses.map((r) => (
          <li key={r.name}>
            <strong>{r.name}.</strong> {r.action}{" "}
            <span className="text-muted">
              <em>Assumes:</em> {r.assumes} <em>Risk:</em> {r.risk}
            </span>
          </li>
        ))}
      </ol>
      {item.roundsNote !== null && (
        <>
          <h4 className="mt-2 font-semibold print:mt-0.5 print:inline">Rounds to review</h4>{" "}
          <p className="text-muted print:inline">{item.roundsNote}</p>
          <ul className="list-disc pl-5">
            {item.rounds.map((r, i) => (
              <li key={i}>{r}</li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

interface LinesProps {
  readonly title: string;
  readonly lines: readonly string[];
  /** Side by side on paper. Only for short lines. */
  readonly columns?: boolean;
}

function Lines({ title, lines, columns = false }: LinesProps) {
  if (lines.length === 0) return null;
  return (
    <section className="mt-4 border-t border-line pt-3 print:mt-1.5 print:break-inside-avoid print:pt-1">
      <h3 className="text-base font-semibold print:text-[9.5pt]">{title}</h3>
      <ul className={`list-disc pl-5 ${columns ? "print:columns-2" : ""}`}>
        {lines.map((l) => (
          <li key={l}>{l}</li>
        ))}
      </ul>
    </section>
  );
}

function Actions({ markdown, fileName }: { readonly markdown: string; readonly fileName: string }) {
  const [message, setMessage] = useState("");
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(markdown);
      setMessage("Copied.");
    } catch {
      setMessage("The browser did not allow copying. Use the download instead.");
    }
  };
  const button = "cursor-pointer rounded-md border border-line bg-surface px-3 py-2 text-sm font-semibold hover:border-accent";
  return (
    <div className="mt-6 flex flex-wrap items-center gap-2 print:hidden">
      <button type="button" className={button} onClick={() => window.print()}>
        Print or save as PDF
      </button>
      <button type="button" className={button} onClick={() => download(markdown, fileName)}>
        Download Markdown
      </button>
      <button type="button" className={button} onClick={copy}>
        Copy Markdown
      </button>
      <span role="status" className="text-sm text-muted">
        {message}
      </span>
    </div>
  );
}

function download(text: string, fileName: string) {
  const url = URL.createObjectURL(new Blob([text], { type: "text/markdown;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = fileName;
  link.click();
  // Later, because some browsers read the file only after the click has finished.
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}
