import { useEffect } from "react";

/** Tab title for each screen, so browser history and tabs are readable. */
export function useTitle(title: string) {
  useEffect(() => {
    document.title = title ? `${title} · Money dashboard` : "Money dashboard";
  }, [title]);
}
