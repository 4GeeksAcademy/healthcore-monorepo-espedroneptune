import { useCallback, useEffect, useState } from "react";
import { CandidatesPageContent } from "../../talent-pipeline-tracker/src/components/CandidatesPageContent.jsx";
import { CandidateDetailPage } from "../../talent-pipeline-tracker/src/components/CandidateDetailPage.jsx";

export default function TalentPipeline({ onBackoffice }) {
  const [path, setPath] = useState(`${window.location.pathname}${window.location.search}`);

  useEffect(() => {
    const handlePopState = () => setPath(`${window.location.pathname}${window.location.search}`);
    window.addEventListener("popstate", handlePopState);
    return () => window.removeEventListener("popstate", handlePopState);
  }, []);

  const navigate = useCallback((to, { replace = false } = {}) => {
    const method = replace ? "replaceState" : "pushState";
    const target = to === "/" ? "/talent-pipeline" : `/talent-pipeline${to}`;
    window.history[method]({ backofficeTalentPipeline: true }, "", target);
    setPath(`${window.location.pathname}${window.location.search}`);
    window.scrollTo(0, 0);
  }, []);
  const router = {
    push: navigate,
    replace: (to) => navigate(to, { replace: true }),
    back: () => {
      if (window.history.state?.backofficeTalentPipeline) window.history.back();
      else navigate("/");
    },
  };
  const [pathname, search = ""] = path.split("?");
  const detail = pathname.match(/^\/(?:talent-pipeline\/)?candidates\/([^/]+)\/?$/);
  const searchParams = new URLSearchParams(search);

  return <div className="talent-workspace">
    <header className="talent-workspace-header">
      <div><p className="section-kicker">PEOPLE &amp; TALENT</p><h1>Talent Pipeline</h1></div>
      <button className="supplier-back" type="button" onClick={onBackoffice}>← Back to operations</button>
    </header>
    <div className="talent-tracker-content">
      {detail ? <CandidateDetailPage key={detail[1]} candidateId={decodeURIComponent(detail[1])} router={router} /> : <CandidatesPageContent router={router} searchParams={searchParams} />}
    </div>
  </div>;
}
