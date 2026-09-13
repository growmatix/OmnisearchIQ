import { useEffect, useState } from "react";
import { api } from "./api";

// Loads the user's primary website and the most relevant audit
// (latest analyzed audit, else latest of any status).
export function useLatestAudit() {
  const [state, setState] = useState({ loading: true, site: null, audit: null });
  useEffect(() => {
    let alive = true;
    (async () => {
      try {
        const ws = await api.listWebsites();
        const site = (ws || [])[0] || null;
        let audit = null;
        if (site) {
          const audits = await api.listWebsiteAudits(site.id);
          audit = (audits || []).find((a) => a.analyzed || a.analysis) || (audits || [])[0] || null;
        }
        if (alive) setState({ loading: false, site, audit });
      } catch (e) {
        if (alive) setState({ loading: false, site: null, audit: null });
      }
    })();
    return () => { alive = false; };
  }, []);
  return state;
}
