import { useState } from "react";
import type { Example } from "../data/types";
import { type Selection, selectionHash } from "../lib/selection";

const KEY = "scouting-brief:welcome-hidden";

// Storage can be switched off in the browser. Then the welcome shows again, which does no harm.
function wasHidden(): boolean {
  try {
    return window.localStorage.getItem(KEY) !== null;
  } catch {
    return false;
  }
}

function rememberHidden() {
  try {
    window.localStorage.setItem(KEY, "1");
  } catch {
    /* see above */
  }
}

interface Props {
  readonly example: Example | null;
  readonly selection: Selection;
}

export function Welcome({ example, selection }: Props) {
  const [hidden, setHidden] = useState(wasHidden);
  if (hidden) return null;
  const hide = () => {
    rememberHidden();
    setHidden(true);
  };
  return (
    <section aria-labelledby="welcome" className="mt-6 rounded-lg border border-line bg-surface p-4 sm:p-5 print:hidden">
      <div className="flex items-start justify-between gap-4">
        <h2 id="welcome" className="text-lg font-semibold">
          New here?
        </h2>
        <button type="button" onClick={hide} className="cursor-pointer text-sm text-muted underline">
          Hide this
        </button>
      </div>
      <p className="mt-1 text-sm">
        A habit seen over a few rounds often looks strong and then fades. This tool says which habits are worth your
        preparation time.
      </p>
      <ol className="mt-3 list-decimal space-y-1 pl-5 text-sm">
        <li>
          <strong>Choose an opponent and a map.</strong>
        </li>
        <li>
          <strong>Read the verdicts.</strong> Start with Prepare, keep an eye on Watch, and skip Ignore.
        </li>
        <li>
          <strong>Take the one-page brief</strong> to your team meeting.
        </li>
      </ol>
      <p className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 text-sm">
        {example !== null && (
          <a
            href={selectionHash({ ...example, view: "cards" })}
            className="rounded-md bg-accent px-3 py-2 font-semibold text-on-accent"
          >
            Show me an example
          </a>
        )}
        <a href={selectionHash({ ...selection, view: "guide" })} className="underline">
          Explain the cards
        </a>
      </p>
    </section>
  );
}
