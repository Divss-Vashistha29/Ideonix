import { useEffect, useRef, useState } from "react";
import { Sparkles } from "lucide-react";
import { getAnalysis, startAnalysis } from "./api";
import { loadRealData } from "./data/liveData.js";

const STAGES = {
  understand_idea: "Understanding your idea",
  find_competitors: "Searching Google Play for similar apps",
  collect_reviews: "Reading user reviews",
  analyze_reviews: "Spotting market gaps",
  score_opportunity: "Scoring the opportunity",
  evaluate_features: "Evaluating features",
  build_roadmap: "Building your roadmap",
};
const warn = { color: "#c2410c" };
const compact = new Intl.NumberFormat("en", { notation: "compact" });

export default function IdeaAnalyzer() {
  const [idea, setIdea] = useState("");
  const [category, setCategory] = useState("Technology");
  const [description, setDescription] = useState("");
  const [features, setFeatures] = useState("");
  const [job, setJob] = useState(null);
  const [error, setError] = useState("");
  const timer = useRef(null);

  useEffect(() => () => clearInterval(timer.current), []);

  async function analyzeIdea(event) {
    event.preventDefault();
    setError("");
    setJob(null);
    const text = [idea, `Category: ${category}.`, description, features && `Key features: ${features}`]
      .filter(Boolean)
      .join(" ");
    try {
      const { id } = await startAnalysis(text);
      setJob({ status: "queued" });
      clearInterval(timer.current);
      timer.current = setInterval(async () => {
        try {
          const a = await getAnalysis(id);
          setJob(a);
          if (a.status === "completed" || a.status === "failed") {
            clearInterval(timer.current);
            loadRealData().catch(() => {}); // refresh dashboard, matches and reviews
          }
        } catch (err) {
          clearInterval(timer.current);
          setError(err.message);
        }
      }, 2000);
    } catch (err) {
      setError(err.message);
    }
  }

  const running = job && (job.status === "queued" || job.status === "running");
  const r = job && job.status === "completed" ? job.result : null;

  return (
    <>
      <div className="page-intro">
        <div>
          <div className="eyebrow">
            <Sparkles size={14} /> IDEA VALIDATION
          </div>
          <h2>Idea Analyzer</h2>
          <p>Describe your idea to see real competing apps, what their users complain about, and whether it is worth building.</p>
        </div>
      </div>

      <div className="panel analyzer-panel">
        <form onSubmit={analyzeIdea}>
          <label htmlFor="idea-title">App Idea Name</label>
          <input id="idea-title" value={idea} onChange={(e) => setIdea(e.target.value)} placeholder="e.g. AI-powered study planner" required />

          <label htmlFor="idea-category">Category</label>
          <select id="idea-category" value={category} onChange={(e) => setCategory(e.target.value)}>
            <option>Technology</option>
            <option>Education</option>
            <option>Finance</option>
            <option>Healthcare</option>
            <option>Lifestyle</option>
          </select>

          <label htmlFor="idea-description">Idea Description</label>
          <textarea id="idea-description" value={description} onChange={(e) => setDescription(e.target.value)} placeholder="Describe what your app will do..." rows={4} />

          <label htmlFor="idea-features">Key Features</label>
          <textarea id="idea-features" value={features} onChange={(e) => setFeatures(e.target.value)} placeholder="Enter the main features of your app..." rows={3} />

          <button type="submit" className="primary-button" disabled={running}>
            <Sparkles size={17} /> {running ? "Analyzing..." : "Analyze Idea"}
          </button>
        </form>

        {running && <p>{STAGES[job.stage] || "Starting"}... this usually takes about a minute.</p>}
        {error && <p style={warn}>{error}</p>}
        {job && job.status === "failed" && (
          <p style={warn}>The analysis failed: {job.error}</p>
        )}

        {r && (
          <div className="analysis-result">
            <div className="result-score">
              <span>OPPORTUNITY SCORE</span>
              <strong>{r.score.total}<span>/100</span></strong>
              <div className="result-verdict">{r.score.verdict.toUpperCase()}</div>
            </div>

            <div className="result-details">
              <h3>{idea}</h3>
              <p>
                <strong>Confidence:</strong> {r.score.confidence}
                {r.score.confidence === "low" && ". Few similar apps or reviews were found, so treat this as a rough signal."}
              </p>
              <p><strong>Problem:</strong> {r.idea.problem_statement}</p>
              {(r.idea.clarifying_questions || []).length > 0 && (
                <>
                  <h4>Questions that would sharpen this idea</h4>
                  {r.idea.clarifying_questions.map((q) => <p key={q}>{q}</p>)}
                </>
              )}

              <h4>Similar apps found on Google Play</h4>
              {r.matches_status === "no_meaningful_match" && <p>{r.matches_message}</p>}
              {r.competitors.map((c) => (
                <div key={c.app_id} className="app-card">
                  <p style={{ margin: 0 }}><strong>{c.name}</strong>: {c.match_category}</p>
                  <p style={{ margin: "2px 0" }}>Rated {c.rating} with {compact.format(c.installs)} installs</p>
                  {c.summary && <p style={{ margin: "2px 0" }}>{c.summary.slice(0, 200)}</p>}
                  {c.store_url && <a href={c.store_url} target="_blank" rel="noreferrer">View on Google Play</a>}
                </div>
              ))}

              <h4>Market gaps</h4>
              {r.review_analysis.gaps.length === 0 && <p>No repeated complaints were found in the reviews read.</p>}
              {r.review_analysis.gaps.slice(0, 4).map((g) => (
                <p key={g.title}><strong>{g.title}</strong> ({g.mentions} mentions): {g.missing_feature}</p>
              ))}

              <h4>Build these first</h4>
              <div className="result-tags">
                {r.roadmap.mvp_features.map((f) => <span key={f}>{f}</span>)}
              </div>
            </div>
          </div>
        )}
      </div>
    </>
  );
}