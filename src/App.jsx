import { useState } from "react";
import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  RadialBarChart,
  RadialBar,
} from "recharts";

import mockReport from "./mock_report.json";
import "./App.css";

const COLORS = {
  Positive: "#22c55e",
  Neutral: "#f59e0b",
  Negative: "#ef4444",
};

function VerdictCard({ verdict, score }) {
  const normalizedVerdict = verdict?.toUpperCase() || "N/A";

  const verdictText = {
    BUILD: "Worth Building!",
    PIVOT: "Consider a New Direction",
    AVOID: "High Risk Opportunity",
  };

  return (
    <div className={`verdict-card ${normalizedVerdict.toLowerCase()}`}>
      <div>
        <span className="eyebrow">OPPORTUNITY VERDICT</span>

        <h2>{verdictText[normalizedVerdict] || normalizedVerdict}</h2>

        <p>
          {normalizedVerdict === "BUILD"
            ? "Your idea shows promising potential."
            : normalizedVerdict === "PIVOT"
            ? "Consider changing your approach."
            : "Review the risks before proceeding."}
        </p>
      </div>

      <div className="score-circle">
        <strong>{score ?? "N/A"}</strong>
        <span>/100</span>
      </div>
    </div>
  );
}

function AnalyticsCharts({ report }) {
  const score = Number(report.score) || 0;

  const sentiment = report.sentiment || {};

  const sentimentData = [
    {
      name: "Positive",
      value: Number(sentiment.positive) || 0,
      color: COLORS.Positive,
    },
    {
      name: "Neutral",
      value: Number(sentiment.neutral) || 0,
      color: COLORS.Neutral,
    },
    {
      name: "Negative",
      value: Number(sentiment.negative) || 0,
      color: COLORS.Negative,
    },
  ];

  const competitors = Array.isArray(report.competitors)
    ? report.competitors
    : [];

  const opportunityData = [
    {
      name: "Score",
      value: score,
      fill: "#6557e8",
    },
  ];

  return (
    <section className="charts-grid">
      <div className="content-card chart-card">
        <h2>Review Sentiment</h2>

        <p className="muted">
          Positive, neutral and negative reviews
        </p>

        <ResponsiveContainer width="100%" height={250}>
          <PieChart>
            <Pie
              data={sentimentData}
              dataKey="value"
              nameKey="name"
              cx="50%"
              cy="50%"
              outerRadius={78}
              label={({ name, value }) => `${name} ${value}%`}
            >
              {sentimentData.map((item) => (
                <Cell key={item.name} fill={item.color} />
              ))}
            </Pie>

            <Tooltip formatter={(value) => `${value}%`} />
          </PieChart>
        </ResponsiveContainer>

        <div className="legend-row">
          {sentimentData.map((item) => (
            <span key={item.name}>
              <i style={{ background: item.color }} />
              {item.name}
            </span>
          ))}
        </div>
      </div>

      <div className="content-card chart-card">
        <h2>Competitor Comparison</h2>

        <p className="muted">App ratings out of 5</p>

        <ResponsiveContainer width="100%" height={250}>
          <BarChart
            data={competitors.map((item) => ({
              name: item.name,
              rating: Number(item.rating) || 0,
            }))}
            margin={{ top: 10, right: 8, bottom: 25, left: 0 }}
          >
            <CartesianGrid
              strokeDasharray="3 3"
              vertical={false}
            />

            <XAxis
              dataKey="name"
              angle={-15}
              textAnchor="end"
              interval={0}
              fontSize={10}
            />

            <YAxis domain={[0, 5]} fontSize={11} />

            <Tooltip />

            <Bar
              dataKey="rating"
              name="Rating"
              fill="#6557e8"
              radius={[6, 6, 0, 0]}
            />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="content-card chart-card score-chart-card">
        <h2>Opportunity Score</h2>

        <p className="muted">Preliminary score out of 100</p>

        <ResponsiveContainer width="100%" height={235}>
          <RadialBarChart
            data={opportunityData}
            innerRadius="65%"
            outerRadius="100%"
            startAngle={180}
            endAngle={0}
            cx="50%"
            cy="78%"
          >
            <RadialBar
              dataKey="value"
              cornerRadius={12}
              background={{ fill: "#eeeef5" }}
            />

            <Tooltip />
          </RadialBarChart>
        </ResponsiveContainer>

        <div className="chart-score">
          {score} <span>/100</span>
        </div>
      </div>
    </section>
  );
}

function CompetitorTable({ competitors }) {
  if (!competitors.length) {
    return <p className="muted">No competitor data available.</p>;
  }

  return (
    <div className="table-wrapper">
      <table>
        <thead>
          <tr>
            <th>Competitor</th>
            <th>Rating</th>
            <th>Installs</th>
            <th>Potential Market Gap</th>
          </tr>
        </thead>

        <tbody>
          {competitors.map((competitor, index) => (
            <tr key={`${competitor.name}-${index}`}>
              <td className="competitor-name">
                {competitor.name || "N/A"}
              </td>

              <td>
                {competitor.rating ?? "N/A"}
              </td>

              <td>
                {competitor.installs || "N/A"}
              </td>

              <td>
                {competitor.weakness || "N/A"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function App() {
  const [idea, setIdea] = useState("");
  const [report, setReport] = useState(mockReport);

  function analyzeIdea(event) {
    event.preventDefault();

    if (!idea.trim()) {
      return;
    }

    setReport({
      ...mockReport,
      ideaName: idea.trim(),
    });
  }

  const competitors = Array.isArray(report.competitors)
    ? report.competitors
    : [];

  const strengths = Array.isArray(report.strengths)
    ? report.strengths
    : [];

  const gaps = Array.isArray(report.gaps)
    ? report.gaps
    : [];

  const strategy = report.strategy || {};

  const indiaTags = Array.isArray(report.india_tags)
    ? report.india_tags
    : [];

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <img
            src="/ideonix_logo.jpeg"
            alt="Ideonix"
            className="brand-logo"
          />
        </div>

        <p className="menu-label">WORKSPACE</p>

        <button className="nav-item active">
          ▦ &nbsp; Dashboard
        </button>

        <button
          className="nav-item"
          onClick={() =>
            document.getElementById("competitors")?.scrollIntoView({
              behavior: "smooth",
            })
          }
        >
          ◉ &nbsp; Competitor Analysis
        </button>

        <button
          className="nav-item"
          onClick={() =>
            document.getElementById("strengths")?.scrollIntoView({
              behavior: "smooth",
            })
          }
        >
          ◈ &nbsp; Market Gaps
        </button>

        <div className="sidebar-bottom">
          <div className="profile-avatar">I</div>

          <div>
            <strong>Project Workspace</strong>
            <p>Idea validation</p>
          </div>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div>
            <p className="breadcrumb">Workspace / Dashboard</p>
            <h1>Idea Validation Dashboard</h1>
          </div>

          <span className="demo-badge">● DEMO REPORT</span>
        </header>

        <section className="welcome">
          <div>
            <p className="eyebrow">AI-POWERED MARKET RESEARCH</p>

            <h2>Turn your idea into an opportunity.</h2>

            <p>
              Validate your app idea, explore competitors and discover
              potential market gaps.
            </p>
          </div>
        </section>

        <section className="input-section">
          <form onSubmit={analyzeIdea}>
            <label htmlFor="idea">
              What app do you want to build?
            </label>

            <div className="input-row">
              <input
                id="idea"
                type="text"
                value={idea}
                onChange={(event) => setIdea(event.target.value)}
                placeholder="e.g. An app to track daily expenses..."
              />

              <button type="submit">
                Analyze Idea ↗
              </button>
            </div>

            <p className="helper-text">
              ✨ Enter an idea in English or Hinglish.
              This version uses JSON demo data.
            </p>
          </form>
        </section>

        <section className="section-heading">
          <div>
            <p className="eyebrow">YOUR ANALYSIS</p>

            <h2>{report.ideaName || "N/A"}</h2>

            <p className="muted">
              {report.category || "N/A"}
            </p>
          </div>

          <span className="sample-badge">
            Sample JSON data
          </span>
        </section>

        <section className="overview-grid">
          <VerdictCard
            verdict={report.verdict || "N/A"}
            score={report.score}
          />

          <div className="info-card">
            <span className="eyebrow">MARKET POTENTIAL</span>

            <h2>
              {report.score ?? "N/A"}
              <span className="small-unit">/100</span>
            </h2>

            <div className="progress-track">
              <div
                className="progress-fill"
                style={{
                  width: `${Math.min(
                    100,
                    Math.max(0, Number(report.score) || 0)
                  )}%`,
                }}
              />
            </div>

            <p className="muted">
              Preliminary opportunity score
            </p>
          </div>

          <div className="info-card">
            <span className="eyebrow">COMPETITORS FOUND</span>

            <h2>{competitors.length}</h2>

            <p className="muted">
              Competitor records in JSON
            </p>

            <span
              className="text-link"
              onClick={() =>
                document.getElementById("competitors")?.scrollIntoView({
                  behavior: "smooth",
                })
              }
            >
              Explore competitors ↓
            </span>
          </div>
        </section>

        <AnalyticsCharts report={report} />

        <section className="content-card summary-card">
          <div className="card-heading">
            <div>
              <p className="eyebrow">AI SUMMARY</p>
              <h2>Opportunity Overview</h2>
            </div>

            <span className="sparkle">✦</span>
          </div>

          <p className="summary-text">
            {report.summary || "No summary available."}
          </p>

          <div className="notice">
            <strong>Important:</strong> This dashboard currently
            displays demo data from a local JSON file. Real analysis
            will be provided after backend integration.
          </div>
        </section>

        <section className="content-card" id="strengths">
          <div className="card-heading">
            <div>
              <p className="eyebrow">POTENTIAL OPPORTUNITIES</p>
              <h2>What could make this idea stand out?</h2>
            </div>
          </div>

          <div className="strength-list">
            {strengths.length > 0 ? (
              strengths.map((strength, index) => (
                <div className="strength-item" key={`${strength}-${index}`}>
                  <span className="strength-number">
                    {String(index + 1).padStart(2, "0")}
                  </span>

                  <p>{strength}</p>

                  <span className="strength-check">✓</span>
                </div>
              ))
            ) : (
              <p className="muted">No opportunities available.</p>
            )}
          </div>
        </section>

        <section className="content-card">
          <div className="card-heading">
            <div>
              <p className="eyebrow">INDIA-SPECIFIC INSIGHTS</p>
              <h2>India Market Tags</h2>
            </div>

            <span className="count-badge">
              {indiaTags.length} tags
            </span>
          </div>

          <div className="tag-list">
            {indiaTags.length > 0 ? (
              indiaTags.map((tag) => (
                <span className="market-tag" key={tag}>
                  {tag}
                </span>
              ))
            ) : (
              <p className="muted">No India-specific tags available.</p>
            )}
          </div>

          <p className="muted">
            Confidence: {report.confidence || "N/A"}
          </p>
        </section>

        <section className="content-card" id="market-gaps">
          <div className="card-heading">
            <div>
              <p className="eyebrow">EVIDENCE & OPPORTUNITIES</p>
              <h2>Potential Market Gaps</h2>
            </div>

            <span className="count-badge">
              {gaps.length} gaps
            </span>
          </div>

          {gaps.length > 0 ? (
            <div className="evidence-grid">
              {gaps.map((gap, index) => (
                <article
                  className="evidence-card"
                  key={`${gap.feature}-${index}`}
                >
                  <h3>{gap.feature || "Unnamed feature"}</h3>

                  <p className="muted">
                    Competitor: {gap.competitor || "N/A"}
                  </p>

                  <p>
                    Review mentions: {gap.mentions ?? "N/A"}
                  </p>

                  <span
                    className={`sentiment-badge ${
                      (gap.sentiment || "neutral").toLowerCase()
                    }`}
                  >
                    {gap.sentiment || "N/A"}
                  </span>

                  <div className="quote-list">
                    {Array.isArray(gap.quotes) && gap.quotes.length > 0 ? (
                      gap.quotes.map((quote, quoteIndex) => (
                        <blockquote key={`${quote}-${quoteIndex}`}>
                          “{quote}”
                        </blockquote>
                      ))
                    ) : (
                      <p className="muted">No quotes available.</p>
                    )}
                  </div>
                </article>
              ))}
            </div>
          ) : (
            <p className="muted">No market-gap evidence available.</p>
          )}
        </section>

        <section className="content-card">
          <div className="card-heading">
            <div>
              <p className="eyebrow">RECOMMENDED NEXT STEPS</p>
              <h2>Product Strategy</h2>
            </div>
          </div>

          <h3>MVP Features</h3>

          <div className="strength-list">
            {Array.isArray(strategy.mvp_features) &&
            strategy.mvp_features.length > 0 ? (
              strategy.mvp_features.map((feature, index) => (
                <div className="strength-item" key={`${feature}-${index}`}>
                  <span className="strength-number">
                    {String(index + 1).padStart(2, "0")}
                  </span>

                  <p>{feature}</p>

                  <span className="strength-check">✓</span>
                </div>
              ))
            ) : (
              <p className="muted">No MVP features available.</p>
            )}
          </div>

          <div className="strategy-grid">
            <div className="info-card">
              <span className="eyebrow">TARGET USERS</span>
              <p>{strategy.target_users || "N/A"}</p>
            </div>

            <div className="info-card">
              <span className="eyebrow">MONETIZATION</span>
              <p>{strategy.monetization || "N/A"}</p>
            </div>

            <div className="info-card">
              <span className="eyebrow">DIFFERENTIATION</span>
              <p>{strategy.differentiation || "N/A"}</p>
            </div>
          </div>
        </section>

        <section className="content-card" id="competitors">
          <div className="card-heading">
            <div>
              <p className="eyebrow">COMPETITIVE LANDSCAPE</p>
              <h2>Competitor Analysis</h2>

              <p className="muted">
                Competitor details loaded from the JSON file.
              </p>
            </div>

            <span className="count-badge">
              {competitors.length} competitors
            </span>
          </div>

          <CompetitorTable competitors={competitors} />

          <p className="table-note">
            *These are illustrative demo records, not verified live market research.
          </p>
        </section>

        <footer>
          <span>ideonix © 2026</span>
          <span>AI-powered app idea validation</span>
        </footer>
      </main>
    </div>
  );
}

export default App;