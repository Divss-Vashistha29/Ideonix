import { useState } from "react";

import {
  LayoutDashboard,
  Lightbulb,
  MessageSquareText,
  FolderKanban,
  FileBarChart,
  Menu,
  X,
  Search,
  Bell,
  ArrowUpRight,
  ArrowDownRight,
  Sparkles,
  CircleCheck,
  Star,
  ThumbsUp,
  ThumbsDown,
  Minus,
  ChevronRight,
  Zap,
} from "lucide-react";

import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  Legend,
} from "recharts";

import {
  ideaTrend,
  categoryData,
  verdictData,
  reviewData,
  stats,
  projects,
  sentimentData,
  activity,
  meta,
} from "./data/liveData.js";
import IdeaAnalyzer from "./IdeaAnalyzer.jsx";

import "./App.css";

const menuItems = [
  { label: "Dashboard", icon: LayoutDashboard },
  { label: "Idea Analyzer", icon: Lightbulb },
  { label: "Review Insights", icon: MessageSquareText },
  { label: "Project Matches", icon: FolderKanban },
  { label: "Final Report", icon: FileBarChart },
];

// Intro Animation
function IntroScreen({ onEnter }) {
  return (
    <div className="intro-screen">
      <div className="intro-stars" />

      <div className="intro-rays intro-rays-one" />
      <div className="intro-rays intro-rays-two" />

      <div className="intro-orbit orbit-one" />
      <div className="intro-orbit orbit-two" />

      <div className="intro-content">
        <div className="intro-logo-scene">
          <div className="logo-glow" />
          <div className="logo-pulse pulse-one" />
          <div className="logo-pulse pulse-two" />

          <div className="logo-circle">
            <img
              src="/ideonix_logo.jpeg"
              alt="Ideonix logo"
              className="intro-logo-image"
            />
          </div>
        </div>

        <div className="intro-brand">
          <h1>IDEONIX</h1>
          <p>Where ideas become possibilities.</p>
        </div>

        <div className="intro-loading">
          <div className="intro-loading-track">
            <div className="intro-loading-progress" />
          </div>
          <span>PREPARING YOUR WORKSPACE</span>
        </div>

        <button className="intro-button" onClick={onEnter}>
          Explore Ideonix <ArrowUpRight size={18} />
        </button>
      </div>

      <div className="intro-bottom">
        <span>IDEAS · INSIGHTS · INNOVATION</span>
        <span>YOUR IDEA JOURNEY STARTS HERE</span>
      </div>
    </div>
  );
}

// Statistics Card
function StatCard({ item }) {
  const Icon = item.icon;

  return (
    <div className="stat-card">
      <div className={`stat-icon ${item.color}`}>
        <Icon size={21} />
      </div>

      <div className="stat-top">
        <span>{item.title}</span>
        <span className="stat-menu">•••</span>
      </div>

      <div className="stat-value">{item.value}</div>

      <div className={`stat-change ${item.up ? "positive" : "negative"}`}>
        {item.up ? (
          <ArrowUpRight size={15} />
        ) : (
          <ArrowDownRight size={15} />
        )}

        {item.change}
        <span> vs last month</span>
      </div>
    </div>
  );
}

// Activity Item
function ActivityItem({ icon: Icon, color, title, text, time }) {
  return (
    <div className="activity-item">
      <div className={`activity-icon ${color}`}>
        <Icon size={17} />
      </div>

      <div className="activity-copy">
        <strong>{title}</strong>
        <span>{text}</span>
      </div>

      <time>{time}</time>
    </div>
  );
}

// Dashboard
function Dashboard({ setActive }) {
  return (
    <>
      <section className="welcome-banner">
        <div className="welcome-copy">
          <div className="eyebrow">
            <Sparkles size={15} /> YOUR INNOVATION WORKSPACE
          </div>

          <h2>
            Turn your ideas into
            <br />
            <span>something extraordinary.</span>
          </h2>

          <p>
            Analyze ideas, discover insights, and find your next big
            opportunity — all in one place.
          </p>

          <button
            className="primary-button"
            onClick={() => setActive("Idea Analyzer")}
          >
            Analyze an Idea <ArrowUpRight size={17} />
          </button>
        </div>

        <div className="welcome-visual">
          <div className="visual-orbit visual-orbit-a" />
          <div className="visual-orbit visual-orbit-b" />

          <div className="visual-core">
            <img src="/ideonix_logo.jpeg" alt="Ideonix" />
          </div>

          <div className="floating-chip chip-top">
            <Zap size={15} /> AI Insights
          </div>

          <div className="floating-chip chip-bottom">
            <CircleCheck size={15} /> Idea Potential
          </div>
        </div>
      </section>

      <section className="stats-grid">
        {stats.map((item) => (
          <StatCard key={item.title} item={item} />
        ))}
      </section>

      <section className="chart-grid">
        <div className="panel trend-panel">
          <div className="panel-heading">
            <div>
              <h3>Idea Analysis Overview</h3>
              <p>Track your idea analysis activity</p>
            </div>

            <select defaultValue="6 months" aria-label="Chart time period">
              <option>6 months</option>
              <option>12 months</option>
            </select>
          </div>

          <div className="chart-legend">
            <span>
              <i className="legend-dot purple-dot" /> Ideas analyzed
            </span>
            <span>
              <i className="legend-dot blue-dot" /> Build potential
            </span>
          </div>

          <div className="chart-area">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart
                data={ideaTrend}
                margin={{ top: 10, right: 5, left: -20, bottom: 0 }}
              >
                <defs>
                  <linearGradient
                    id="ideasGradient"
                    x1="0"
                    y1="0"
                    x2="0"
                    y2="1"
                  >
                    <stop
                      offset="0%"
                      stopColor="#8b5cf6"
                      stopOpacity={0.25}
                    />
                    <stop
                      offset="100%"
                      stopColor="#8b5cf6"
                      stopOpacity={0}
                    />
                  </linearGradient>

                  <linearGradient
                    id="approvedGradient"
                    x1="0"
                    y1="0"
                    x2="0"
                    y2="1"
                  >
                    <stop
                      offset="0%"
                      stopColor="#38bdf8"
                      stopOpacity={0.2}
                    />
                    <stop
                      offset="100%"
                      stopColor="#38bdf8"
                      stopOpacity={0}
                    />
                  </linearGradient>
                </defs>

                <CartesianGrid
                  strokeDasharray="3 3"
                  stroke="#283047"
                  vertical={false}
                />

                <XAxis
                  dataKey="month"
                  stroke="#8790a7"
                  tickLine={false}
                  axisLine={false}
                />

                <YAxis
                  stroke="#8790a7"
                  tickLine={false}
                  axisLine={false}
                />

                <Tooltip
                  contentStyle={{
                    background: "#171d30",
                    border: "1px solid #343b55",
                    borderRadius: 12,
                    color: "#fff",
                  }}
                />

                <Area
                  type="monotone"
                  dataKey="ideas"
                  name="Ideas analyzed"
                  stroke="#a78bfa"
                  strokeWidth={3}
                  fill="url(#ideasGradient)"
                />

                <Area
                  type="monotone"
                  dataKey="approved"
                  name="Build potential"
                  stroke="#38bdf8"
                  strokeWidth={3}
                  fill="url(#approvedGradient)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="panel verdict-panel">
          <div className="panel-heading">
            <div>
              <h3>Idea Verdicts</h3>
              <p>Distribution of analyzed ideas</p>
            </div>
          </div>

          <div className="donut-chart">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={verdictData}
                  dataKey="value"
                  nameKey="name"
                  innerRadius="62%"
                  outerRadius="84%"
                  paddingAngle={5}
                  stroke="none"
                >
                  {verdictData.map((item) => (
                    <Cell key={item.name} fill={item.color} />
                  ))}
                </Pie>

                <Tooltip
                  contentStyle={{
                    background: "#171d30",
                    border: "1px solid #343b55",
                    borderRadius: 10,
                    color: "#fff",
                  }}
                />
              </PieChart>
            </ResponsiveContainer>

            <div className="donut-center">
              <strong>{meta.analyzed}</strong>
              <span>Analyzed</span>
            </div>
          </div>

          <div className="verdict-list">
            {verdictData.map((item) => (
              <div className="verdict-row" key={item.name}>
                <span>
                  <i style={{ background: item.color }} />
                  {item.name}
                </span>

                <strong>{item.value}%</strong>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="bottom-grid">
        <div className="panel category-panel">
          <div className="panel-heading">
            <div>
              <h3>Category Performance</h3>
              <p>Average idea scores by category</p>
            </div>
          </div>

          <div className="bar-chart">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={categoryData}
                layout="vertical"
                margin={{ top: 5, right: 12, left: 4, bottom: 5 }}
              >
                <CartesianGrid
                  strokeDasharray="3 3"
                  stroke="#283047"
                  horizontal={false}
                />

                <XAxis
                  type="number"
                  domain={[0, 100]}
                  stroke="#8790a7"
                  tickLine={false}
                  axisLine={false}
                />

                <YAxis
                  dataKey="name"
                  type="category"
                  width={85}
                  stroke="#aab1c5"
                  tickLine={false}
                  axisLine={false}
                  fontSize={11}
                />

                <Tooltip
                  contentStyle={{
                    background: "#171d30",
                    border: "1px solid #343b55",
                    borderRadius: 10,
                    color: "#fff",
                  }}
                />

                <Bar
                  dataKey="score"
                  name="Score"
                  fill="#8b5cf6"
                  radius={[0, 6, 6, 0]}
                  barSize={18}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="panel activity-panel">
          <div className="panel-heading">
            <div>
              <h3>Recent Activity</h3>
              <p>Your latest workspace updates</p>
            </div>
          </div>

          <div className="activity-list">
            {activity.length === 0 && (
              <p>No activity yet. Analyze your first idea to see it here.</p>
            )}

            {activity.map((item) => (
              <ActivityItem
                key={item.id}
                icon={Lightbulb}
                color={item.color}
                title={item.title}
                text={item.text}
                time={item.time}
              />
            ))}
          </div>
        </div>
      </section>
    </>
  );
}

// Review Insights
function ReviewInsights() {
    const pctOf = (name) => sentimentData.find((x) => x.name === name)?.value ?? 0;
  const topSegment = [...sentimentData].sort((a, b) => b.value - a.value)[0];
  const insight = topSegment
    ? `${topSegment.name} feedback is the largest segment (${topSegment.value}% of the reviews analyzed).`
    : "Run an analysis to see review insights.";
  const positive = reviewData.filter(
    (review) => review.sentiment === "Positive"
  ).length;

  const negative = reviewData.filter(
    (review) => review.sentiment === "Negative"
  ).length;

  const neutral = reviewData.filter(
    (review) => review.sentiment === "Neutral"
  ).length;

  return (
    <>
      <div className="page-intro">
        <div>
          <div className="eyebrow">
            <Sparkles size={14} /> CUSTOMER FEEDBACK
          </div>

          <h2>Review Insights</h2>

          <p>
            Understand user sentiment and discover product improvements.
          </p>
        </div>
      </div>

      <div className="review-stats-grid">
        <ReviewStat
          icon={ThumbsUp}
          title="Positive Reviews"
          value={`${pctOf("Positive")}%`}
          subtitle={`${positive} of ${reviewData.length} shown below`}
          color="green"
        />

        <ReviewStat
          icon={Minus}
          title="Neutral Reviews"
          value={`${pctOf("Neutral")}%`}
          subtitle={`${neutral} of ${reviewData.length} shown below`}
          color="blue"
        />

        <ReviewStat
          icon={ThumbsDown}
          title="Negative Reviews"
          value={`${pctOf("Negative")}%`}
          subtitle={`${negative} of ${reviewData.length} shown below`}
          color="orange"
        />
      </div>

      <div className="review-layout">
        <div className="panel">
          <div className="panel-heading">
            <div>
              <h3>Recent User Reviews</h3>
              <p>Latest Google Play reviews of the apps matched to your most recent idea</p>
            </div>
          </div>

          <div className="review-list">
            {reviewData.map((review, index) => (
              <div
                className="review-card"
                key={`${review.name}-${index}`}
              >
                <div className="review-card-top">
                  <div>
                    <h4>{review.name}</h4>
                    <span>{review.source}</span>
                  </div>

                  <div className="rating">
                    <Star size={15} fill="currentColor" />
                    {review.rating}
                  </div>
                </div>

                <p>“{review.text}”</p>

                <span
                  className={`sentiment ${review.sentiment.toLowerCase()}`}
                >
                  {review.sentiment === "Positive" && (
                    <ThumbsUp size={13} />
                  )}

                  {review.sentiment === "Negative" && (
                    <ThumbsDown size={13} />
                  )}

                  {review.sentiment === "Neutral" && (
                    <Minus size={13} />
                  )}

                  {review.sentiment}
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className="panel sentiment-panel">
          <div className="panel-heading">
            <div>
              <h3>Sentiment Breakdown</h3>
              <p>Share of all reviews analyzed, by star rating</p>
            </div>
          </div>

          <div className="sentiment-chart">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={sentimentData}
                  dataKey="value"
                  nameKey="name"
                  innerRadius="55%"
                  outerRadius="80%"
                  paddingAngle={4}
                  stroke="none"
                >
                  <Cell fill="#34d399" />
                  <Cell fill="#38bdf8" />
                  <Cell fill="#fb923c" />
                </Pie>

                <Tooltip
                  contentStyle={{
                    background: "#171d30",
                    border: "1px solid #343b55",
                    borderRadius: 10,
                    color: "#fff",
                  }}
                />

                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>

          <div className="insight-note">
            <Sparkles size={18} />

            <div>
              <strong>Key Insight</strong>
              <p>
                {insight}
              </p>
            </div>
          </div>
        </div>
      </div>
    </>
  );
}

function ReviewStat({ icon: Icon, title, value, subtitle, color }) {
  return (
    <div className="stat-card review-stat">
      <div className={`stat-icon ${color}`}>
        <Icon size={21} />
      </div>

      <span className="review-stat-title">{title}</span>

      <div className="stat-value">{value}</div>

      <span className="review-stat-subtitle">{subtitle}</span>
    </div>
  );
}


// Project Matches
function ProjectMatches() {
  return (
    <>
      <div className="page-intro">
        <div>
          <div className="eyebrow">
            <Sparkles size={14} /> OPPORTUNITY DISCOVERY
          </div>

          <h2>Project Matches</h2>

          <p>
            Real apps on Google Play that already serve your idea, ranked by how closely they match.
          </p>
        </div>
      </div>

      <div className="project-grid">
        {projects.map((project) => (
          <div className="panel project-card" key={project.name}>
            <div className="project-card-icon">
              <FolderKanban size={22} />
            </div>

            <span className="project-category">{project.category}</span>

            <h3>{project.name}</h3>

            <div className="project-score-row">
              <strong>{project.score}</strong>
              <span>/100</span>
            </div>

            <div className="score-track">
              <div style={{ width: `${project.score}%` }} />
            </div>

            <span className="project-status">{project.status}</span>

            <div className="project-card-footer">
              <span>Google Play app</span>
              <ChevronRight size={17} />
            </div>
          </div>
        ))}
      </div>
    </>
  );
}

// Final Report
function FinalReport() {
  return (
    <>
      <div className="page-intro">
        <div>
          <div className="eyebrow">
            <Sparkles size={14} /> ANALYSIS SUMMARY
          </div>

          <h2>Final Report</h2>

          <p>
            A snapshot of your analyses so far.
          </p>
        </div>
      </div>

      <div className="panel report-panel">
        <div className="report-header">
          <div className="report-logo">
            <img src="/ideonix_logo.jpeg" alt="Ideonix logo" />
          </div>

          <div>
            <h3>Ideonix — Idea Analysis Report</h3>
            <p>Generated from your analysis history</p>
          </div>
        </div>

        <div className="report-summary-grid">
          <div>
            <span>Total ideas</span>
            <strong>{meta.total}</strong>
          </div>

          <div>
            <span>Analyzed</span>
            <strong>{meta.analyzed}</strong>
          </div>

          <div>
            <span>Average score</span>
            <strong>{meta.avgScore}</strong>
          </div>

          <div>
            <span>Build verdict</span>
            <strong>{meta.buildPct}%</strong>
          </div>
        </div>

        <div className="report-section">
          <h3>Executive Summary</h3>

          <p>
           {meta.summary}
          </p>
        </div>

        <div className="report-section">
          <h3>Recommended Next Steps</h3>

          <ul>
            <li>Validate the strongest ideas with real user research.</li>
            <li>
              Review negative feedback to identify product improvements.
            </li>
            <li>
              Open Project Matches to study the closest existing apps on Google Play.
            </li>
          </ul>
        </div>

        <button className="primary-button" onClick={() => window.print()}>
          <FileBarChart size={17} /> Print / Save Report
        </button>
      </div>
    </>
  );
}

// Main App
function App() {
  const [showIntro, setShowIntro] = useState(true);
  const [active, setActive] = useState("Dashboard");
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [searchTerm, setSearchTerm] = useState("");

  function selectPage(label) {
    setActive(label);
    setMobileMenuOpen(false);
  }

  if (showIntro) {
    return <IntroScreen onEnter={() => setShowIntro(false)} />;
  }

  return (
    <div className="app-shell">
      {mobileMenuOpen && (
        <button
          className="mobile-overlay"
          aria-label="Close navigation"
          onClick={() => setMobileMenuOpen(false)}
        />
      )}

      <aside
        className={`sidebar ${
          mobileMenuOpen ? "sidebar-open" : ""
        }`}
      >
        <div className="sidebar-brand">
          <img src="/ideonix_logo.jpeg" alt="Ideonix logo" />

          <div>
            <strong>IDEONIX</strong>
            <span>Innovation workspace</span>
          </div>

          <button
            className="mobile-close"
            onClick={() => setMobileMenuOpen(false)}
            aria-label="Close menu"
          >
            <X size={20} />
          </button>
        </div>

        <div className="nav-label">WORKSPACE</div>

        <nav className="sidebar-nav">
          {menuItems.map((item) => {
            const Icon = item.icon;

            return (
              <button
                key={item.label}
                className={`nav-item ${
                  active === item.label ? "active" : ""
                }`}
                onClick={() => selectPage(item.label)}
              >
                <Icon size={19} />

                <span>{item.label}</span>

                {active === item.label && (
                  <span className="nav-active-dot" />
                )}
              </button>
            );
          })}
        </nav>

        <div className="sidebar-bottom">
          <div className="sidebar-help">
            <div className="help-icon">
              <Sparkles size={19} />
            </div>

            <strong>Have a new idea?</strong>

            <p>Start exploring its potential today.</p>

            <button onClick={() => selectPage("Idea Analyzer")}>
              Analyze idea <ArrowUpRight size={15} />
            </button>
          </div>

          <div className="sidebar-profile">
            <div className="profile-avatar">I</div>

            <div className="profile-info">
              <strong>{meta.userName || "Account"}</strong>
              <span>{meta.email}</span>
            </div>

            <span
              className="profile-dots"
              title="Log out"
              style={{ cursor: "pointer" }}
              onClick={() => {
              localStorage.removeItem("token");
              window.location.reload();
              }}
            >
            •••
            </span>
          </div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button
              className="mobile-menu-button"
              onClick={() => setMobileMenuOpen(true)}
              aria-label="Open menu"
            >
              <Menu size={22} />
            </button>

            <div className="breadcrumb">
              <span>Workspace</span>
              <ChevronRight size={15} />
              <strong>{active}</strong>
            </div>
          </div>

          <div className="topbar-actions">
            <label className="search-box">
              <Search size={17} />

              <input
                placeholder="Search..."
                value={searchTerm}
                onChange={(event) => setSearchTerm(event.target.value)}
                aria-label="Search"
              />

              {searchTerm && (
                <button
                  onClick={() => setSearchTerm("")}
                  aria-label="Clear search"
                  type="button"
                >
                  <X size={15} />
                </button>
              )}
            </label>

            <button
              className="notification-button"
              aria-label="Notifications"
            >
              <Bell size={19} />
              <span />
            </button>

            <div className="topbar-avatar">I</div>
          </div>
        </header>

        <div className="page-content">
          {active === "Dashboard" && (
            <Dashboard setActive={setActive} />
          )}

          {active === "Idea Analyzer" && <IdeaAnalyzer />}

          {active === "Review Insights" && <ReviewInsights />}

          {active === "Project Matches" && <ProjectMatches />}

          {active === "Final Report" && <FinalReport />}

          <footer className="app-footer">
            <span>© 2026 Ideonix</span>

            <span>
              <span className="footer-status" /> All systems ready
            </span>

            <span>Made for ideas that matter.</span>
          </footer>
        </div>
      </main>
    </div>
  );
}

export default App;
