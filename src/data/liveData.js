// Everything the dashboard shows comes from the backend. The arrays start empty and are filled
// in place by loadRealData(), which App.jsx reads from.
import { Lightbulb, Activity, Target, TrendingUp } from "lucide-react";
import { getAnalysis, getMe, getStats, listAnalyses } from "../api.js";

export const ideaTrend = [];
export const categoryData = [];
export const verdictData = [];
export const reviewData = [];
export const stats = [];
export const projects = [];
export const sentimentData = [];
export const activity = [];
export const meta = { total: 0, analyzed: 0, avgScore: "0.0", buildPct: 0, summary: "", userName: "", email: "" };

const replace = (arr, items) => arr.splice(0, arr.length, ...items);
const monthChange = (cur, prev) =>
  prev ? `${cur >= prev ? "+" : ""}${Math.round(((cur - prev) / prev) * 100)}%` : "new";

function timeAgo(iso) {
  const d = new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(iso) ? iso : iso + "Z");
  const mins = Math.max(0, Math.round((Date.now() - d.getTime()) / 60000));
  if (mins < 1) return "Just now";
  if (mins < 60) return `${mins} min ago`;
  if (mins < 1440) return `${Math.round(mins / 60)} hours ago`;
  return `${Math.round(mins / 1440)} days ago`;
}

export async function loadRealData() {
  const [s, list, me] = await Promise.all([getStats(), listAnalyses(), getMe()]);
  const done = list.filter((a) => a.status === "completed");
  const pct = (n) => (done.length ? Math.round((n / done.length) * 100) : 0);
  const avg = done.length ? done.reduce((t, a) => t + (a.score || 0), 0) / done.length : 0;
  const builds = done.filter((a) => a.verdict === "Build").length;
  const cur = s.idea_trend.at(-1)?.ideas ?? 0;
  const prev = s.idea_trend.at(-2)?.ideas ?? 0;
  const colors = ["#8b5cf6", "#38bdf8", "#fbbf24"];
  const top = s.category_data[0];

  Object.assign(meta, {
    total: list.length,
    analyzed: done.length,
    avgScore: avg.toFixed(1),
    buildPct: pct(builds),
    userName: me.name,
    email: me.email,
    summary: done.length
      ? `You have analyzed ${done.length} idea${done.length === 1 ? "" : "s"}. ${builds} received a Build verdict (${pct(builds)}%) and the average opportunity score is ${avg.toFixed(1)}.` +
        (top ? ` Your strongest category is ${top.name} with an average score of ${top.score}.` : "")
      : "No ideas have been analyzed yet. Submit an idea in the Idea Analyzer to generate your first report.",
  });

  replace(ideaTrend, s.idea_trend);
  replace(categoryData, s.category_data);
  replace(verdictData, s.verdict_data.map((v, i) => ({ ...v, value: pct(v.value), color: colors[i] })));
  replace(stats, [
    { title: "Total Ideas", value: String(list.length), change: monthChange(cur, prev), up: cur >= prev, icon: Lightbulb, color: "purple" },
    { title: "Ideas Analyzed", value: String(done.length), change: monthChange(cur, prev), up: cur >= prev, icon: Activity, color: "blue" },
    { title: "Average Score", value: avg.toFixed(1), change: "—", up: true, icon: Target, color: "green" },
    { title: "Build Potential", value: pct(builds) + "%", change: "—", up: true, icon: TrendingUp, color: "orange" },
  ]);
  replace(
    activity,
    list.slice(0, 4).map((a) => ({
      id: a.id,
      title: a.status === "completed" ? "Idea analyzed" : a.status === "failed" ? "Analysis failed" : "Analysis running",
      text: a.idea_text.length > 60 ? a.idea_text.slice(0, 57) + "..." : a.idea_text,
      time: timeAgo(a.created_at),
      color: a.status === "completed" ? "purple" : a.status === "failed" ? "orange" : "blue",
    }))
  );

  // The most recent finished analysis drives Project Matches and Review Insights.
  let latest = null;
  if (done[0]) {
    try {
      latest = (await getAnalysis(done[0].id)).result;
    } catch {
      latest = null;
    }
  }
  replace(
    projects,
    (latest?.competitors || []).map((c) => ({
      name: c.name,
      category: c.genre || "App",
      score: Math.round((c.match_score || 0) * 100),
      status: c.match_category || "Match",
    }))
  );
  replace(
    reviewData,
    (latest?.sample_reviews || []).map((r) => ({
      name: r.app_name, source: r.source, rating: r.rating, sentiment: r.sentiment, text: r.text,
    }))
  );
  const split = latest?.review_analysis?.sentiment_split || {};
  const total = Object.values(split).reduce((a, b) => a + b, 0);
  replace(
    sentimentData,
    total ? ["Positive", "Neutral", "Negative"].map((n) => ({ name: n, value: Math.round(((split[n] || 0) / total) * 100) })) : []
  );
}