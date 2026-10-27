"""Final report in the required order, plus AI recommendations and additional-feature impact.

Section keys keep the order the frontend should display them in:
  1_idea_overview, 2_competitor_discovery, 3_comparison_results, 4_category_analytics,
  5_ai_improvement_recommendations, 6_additional_feature_impact, 7_final_report

Every section works without Gemini. Gemini only improves the wording when GEMINI_API_KEY is set.
"""
import json
from typing import Any, Dict, List, Optional, Sequence, Tuple

from backend.nlp import config, llm_client
from backend.nlp.feature_matching import PARTIAL, SUPPORTED, link_reviews_to_features, match_idea_features
from backend.nlp.text_utils import clean_text, content_terms, normalize_term

LAYER_KEYS = ("frontend", "backend", "database", "security", "processing")

_LAYER_RULES_RAW = (
    (("notification", "alert", "reminder", "remind", "schedule"), {
        "frontend": "Notification permission prompt and an in-app alert screen.",
        "backend": "Scheduler plus a push service (for example FCM) to fire alerts on time.",
        "database": "Store schedule or reminder rows with the user's timezone.",
        "security": "Keep sensitive values out of lock-screen notification text.",
        "processing": "Time-based jobs; batch sends when many users share a time slot.",
    }),
    (("payment", "upi", "wallet", "pay", "billing", "invoice"), {
        "frontend": "Payment screens with clear confirmation and failure states.",
        "backend": "Gateway integration, webhooks and retry handling.",
        "database": "Immutable transaction ledger with reconciliation fields.",
        "security": "Tokenised gateway flows only, audit logs; this is the highest-risk layer.",
        "processing": "Idempotent payment processing; reconcile asynchronously.",
    }),
    (("chat", "message", "share", "social", "friend", "group"), {
        "frontend": "Chat or sharing UI with read states and report or block options.",
        "backend": "Real-time messaging or share endpoints with rate limits.",
        "database": "Message or share records with indexes on user and time.",
        "security": "Privacy controls, moderation and protection of shared personal data.",
        "processing": "Fan-out for group sends; keep heavy media work in background jobs.",
    }),
    (("recommend", "personalize", "personalise", "predict", "assistant"), {
        "frontend": "Personalised views with an explanation of why items are shown.",
        "backend": "Ranking or model service with a fallback when it is unavailable.",
        "database": "Store user preference signals and model versions.",
        "security": "Limit personal data sent to models; document consent.",
        "processing": "Model inference cost and latency; cache results where possible.",
    }),
    (("offline", "sync", "backup", "cloud"), {
        "frontend": "Offline indicators and visible sync status.",
        "backend": "Sync API with conflict resolution and versioning.",
        "database": "Local cache plus server store; sync timestamps or version fields.",
        "security": "Encrypt data at rest and in transit; handle account deletion.",
        "processing": "Queue sync work and retry on reconnect.",
    }),
    (("report", "analytics", "chart", "insight", "statistic"), {
        "frontend": "Charts and summary cards with clear time-range controls.",
        "backend": "Aggregation endpoints or scheduled roll-up jobs.",
        "database": "Pre-aggregated tables for monthly and category totals.",
        "security": "Ensure reports only show the signed-in user's data.",
        "processing": "Roll-ups run as batch jobs; avoid heavy queries on each screen load.",
    }),
    (("scan", "ocr", "camera", "photo", "image"), {
        "frontend": "Camera capture flow with a manual correction screen.",
        "backend": "OCR or vision service with timeouts and a manual fallback.",
        "database": "Store extracted fields and the original image reference.",
        "security": "Delete raw images after processing unless the user keeps them.",
        "processing": "Heavy on-device or server compute; queue large batches.",
    }),
)

LAYER_RULES = tuple(
    (frozenset(normalize_term(word) for word in words), plan)
    for words, plan in _LAYER_RULES_RAW
)

DEFAULT_PLAN = {
    "frontend": "Dedicated screen with clear empty and error states for the feature.",
    "backend": "New API endpoints with validation for the feature's data.",
    "database": "New tables or fields, with a migration plan and indexes.",
    "security": "Check permissions and how much user data the feature exposes.",
    "processing": "Estimate per-request work and decide whether it needs background jobs.",
}


def _layer_plan(feature: str) -> Dict[str, str]:
    terms = set(content_terms(feature))
    for trigger_terms, plan in LAYER_RULES:
        if terms & trigger_terms:
            return dict(plan)
    return dict(DEFAULT_PLAN)


def _competition_label(apps_with: int, checked: int) -> str:
    if checked == 0:
        return "No competitor data"
    share = apps_with / checked
    if share >= 0.6:
        return "Table stakes: most matched apps already have it"
    if share <= 0.3:
        return "Differentiator: few matched apps have it"
    return "Expected: some matched apps have it"


def _pooled_reviews(matches: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    pooled: List[Dict[str, Any]] = []
    for app in matches:
        pooled.extend(app.get("reviews", []))
    return pooled


def _apps_with_feature(feature: str, matches: Sequence[Dict[str, Any]]) -> int:
    count = 0
    for app in matches:
        status = match_idea_features([feature], app.get("feature_keywords", []))[0]["status"]
        if status in (SUPPORTED, PARTIAL):
            count += 1
    return count


def _ai_feature_impact(feature: str, idea_result: Dict[str, Any], facts: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    prompt = (
        "You are a senior product engineer reviewing one proposed feature for an app idea.\n"
        f"App idea: {idea_result.get('idea', '')}\n"
        f"Planned features: {', '.join(idea_result.get('proposed_features', [])) or 'none'}\n"
        f"Proposed additional feature: {feature}\n"
        f"Facts from competitor data (JSON): {json.dumps(facts, ensure_ascii=False)}\n\n"
        'Return a JSON object with keys: "frontend", "backend", "database", "security", "processing" '
        "(each one sentence on what changes in that layer), "
        '"overall_impact" (two sentences on the effect on the idea), '
        '"idea_effect" (one sentence: differentiator, table stakes or supporting feature, and why), '
        '"risks" (list of 2-4 short strings), "effort_level" ("Low", "Medium" or "High"). '
        "Base statements on the facts given. Do not claim that competitors have features that are not in the facts."
    )
    data = llm_client.generate_json(prompt)
    return data if isinstance(data, dict) else None


def _idea_effect_text(label: str) -> str:
    if label.startswith("Differentiator"):
        return "Could strengthen your unique selling point, but check demand before building it."
    if label.startswith("Table stakes"):
        return "Probably expected by users; it will not set you apart on its own."
    if label.startswith("No competitor"):
        return "Not enough competitor data to judge its effect on the idea yet."
    return "A useful supporting feature; its value depends on how well it is executed."


def assess_additional_feature(feature: str, idea_result: Dict[str, Any], matches: Sequence[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    feature = clean_text(feature)
    if not feature:
        return None

    apps_with = _apps_with_feature(feature, matches)
    linked = link_reviews_to_features(_pooled_reviews(matches), [feature])[feature]
    competition_label = _competition_label(apps_with, len(matches))
    facts = {
        "feature": feature,
        "competition": {
            "matched_apps_with_feature": apps_with,
            "matched_apps_checked": len(matches),
            "label": competition_label,
        },
        "review_evidence": {
            "mentions": linked["mentions"],
            "positive": linked["Positive"],
            "negative": linked["Negative"],
            "negative_examples": linked["examples"]["Negative"],
        },
    }

    plan = _layer_plan(feature)
    result: Dict[str, Any] = {"feature": feature, **facts}
    ai = _ai_feature_impact(feature, idea_result, facts) if llm_client.is_enabled() else None
    if ai:
        for key in LAYER_KEYS:
            result[key] = clean_text(ai.get(key)) or plan[key]
        result["overall_impact"] = clean_text(ai.get("overall_impact"))
        result["idea_effect"] = clean_text(ai.get("idea_effect"))
        result["risks"] = [clean_text(x) for x in ai.get("risks", []) if clean_text(x)] if isinstance(ai.get("risks"), list) else []
        result["effort_level"] = clean_text(ai.get("effort_level")) or "Medium"
        result["source"] = "gemini"
    else:
        result.update(plan)
        result["overall_impact"] = (
            f"'{feature}' touches the frontend, backend, database, security and processing layers above. "
            f"Competition: {competition_label.lower()}. Review evidence: {linked['mentions']} mention(s), "
            f"{linked['Negative']} negative."
        )
        result["idea_effect"] = _idea_effect_text(competition_label)
        result["risks"] = ["Each layer adds build and maintenance cost; keep the first version small."]
        result["effort_level"] = "Medium"
        result["source"] = "rule_based"
    return result


def build_rule_recommendations(categories: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    scored: List[Tuple[int, Dict[str, Any]]] = []
    for category, block in categories.items():
        rows = {row["feature"]: row for row in block["feature_analytics"]}
        for feature in block["weaknesses"][:2]:
            row = rows[feature]
            scored.append((row["negative"], {
                "category": category,
                "title": f"Fix the '{feature}' experience",
                "action": (f"Read the negative '{feature}' reviews in {category.lower()} apps and make "
                           "that flow reliable and easy to understand before you build it."),
                "why": (f"{row['negative']} negative vs {row['positive']} positive mentions "
                        f"across {block['app_count']} matched app(s)."),
            }))
        for theme in block["common_complaints"]["themes"][:2]:
            scored.append((theme["negative_reviews"], {
                "category": category,
                "title": f"Prevent '{theme['theme']}' complaints",
                "action": f"Make {theme['theme'].lower()} a launch-blocking quality check for your idea.",
                "why": f"{theme['negative_reviews']} negative review(s) in {category.lower()} apps mention it.",
            }))
        for gap in block["market_gaps"][:2]:
            scored.append((1, {
                "category": category,
                "title": f"Consider '{gap}' as a differentiator",
                "action": (f"No matched app lists '{gap}'. Check demand with 5-10 target users "
                           "before committing to it."),
                "why": "Store data shows no matched app with this feature, and reviews give little evidence yet.",
            }))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    items: List[Dict[str, Any]] = []
    seen_titles = set()
    for _, rec in scored:
        if rec["title"] in seen_titles:
            continue
        seen_titles.add(rec["title"])
        items.append({"priority": len(items) + 1, **rec})
        if len(items) == 8:
            break
    return items


def _ai_recommendations(categories: Dict[str, Dict[str, Any]], idea_result: Dict[str, Any]) -> Optional[List[Dict[str, Any]]]:
    digest = {
        category: {
            "matched_apps": block["app_count"],
            "sentiment_percentages": block["overall_sentiment"]["sentiment_percentages"],
            "strengths": block["strengths"],
            "weaknesses": block["weaknesses"],
            "complaint_themes": block["common_complaints"]["themes"][:4],
            "market_gaps": block["market_gaps"],
        }
        for category, block in categories.items()
    }
    prompt = (
        "You are advising a founder who is building this app idea:\n"
        f"{idea_result.get('idea', '')}\n\n"
        "Evidence from matched competitor apps and their reviews (JSON):\n"
        f"{json.dumps(digest, ensure_ascii=False)}\n\n"
        "Return a JSON array of up to 5 recommendations. Each item has keys: "
        '"category", "title", "action" (concrete, one or two sentences), '
        '"why" (cite the evidence numbers). Recommend only what the evidence supports. '
        "Do not invent competitor features."
    )
    data = llm_client.generate_json(prompt)
    if not isinstance(data, list):
        return None
    items: List[Dict[str, Any]] = []
    for item in data[:5]:
        if isinstance(item, dict) and clean_text(item.get("title")) and clean_text(item.get("action")):
            items.append({
                "priority": len(items) + 1,
                "category": clean_text(item.get("category")),
                "title": clean_text(item.get("title")),
                "action": clean_text(item.get("action")),
                "why": clean_text(item.get("why")),
            })
    return items or None


def _evidence_lines(categories: Dict[str, Dict[str, Any]], meta: Dict[str, Any], matches: Sequence[Dict[str, Any]]) -> List[str]:
    lines = [
        f"Discovery: {meta.get('candidates_found', 0)} app(s) found in search, "
        f"{len(matches)} relevant after matching."
    ]
    time_info = meta.get("time", {})
    lines.append(
        f"Run time: {time_info.get('elapsed_seconds', 0)}s of {time_info.get('budget_seconds', 0)}s budget. "
        f"Queries run: {len(meta.get('queries_used', []))}, skipped: {len(meta.get('queries_skipped', []))}. "
        f"Apps checked: {meta.get('checked', 0)} of {meta.get('candidates_found', 0)} found. "
        f"Reviews collected for {meta.get('reviews_collected_for', 0)} of {meta.get('relevant', 0)} relevant app(s)."
    )
    for category, block in categories.items():
        pct = block["overall_sentiment"]["sentiment_percentages"]
        lines.append(
            f"{category}: {block['app_count']} app(s), {block['total_reviews']} usable reviews, "
            f"{pct['Positive']}% positive and {pct['Negative']}% negative."
        )
        negative_rows = [row for row in block["feature_analytics"] if row["sentiment_lean"] == "Negative majority"]
        for row in negative_rows[:2]:
            lines.append(
                f"{category}: '{row['feature']}' leans negative "
                f"({row['negative']} negative vs {row['positive']} positive mentions)."
            )
        for gap in block["market_gaps"][:2]:
            lines.append(f"{category}: '{gap}' is not listed by any matched app.")
    return lines


def _risks(categories: Dict[str, Dict[str, Any]], matches: Sequence[Dict[str, Any]]) -> List[str]:
    risks: List[str] = []
    if not llm_client.is_enabled():
        risks.append("AI summary and feature labels are rule-based because GEMINI_API_KEY is not set.")
    total = sum(block["total_reviews"] for block in categories.values())
    if matches and total < len(matches) * config.REVIEWS_PER_APP * 0.5:
        risks.append(f"Only {total} usable review(s) across {len(matches)} app(s); percentages are indicative.")
    risks.append(
        "The sentiment model is trained on multilingual social-media text. Romanised Hinglish and "
        "sarcasm can be misread; check low-confidence rows in the *_sentiment.json files."
    )
    risks.append(
        "Feature mentions use keyword matching in reviews, so a review that uses a word may not be "
        "about that feature."
    )
    risks.append(
        "Match thresholds, the 60% majority rule and the minimum of 3 mentions are heuristics. "
        "Calibrate them with a few labelled examples from your own data."
    )
    if not matches:
        risks.append("No relevant apps were found; try a more specific idea or add proposed features.")
    return risks


def build_final_report(
    idea_result: Dict[str, Any],
    meta: Dict[str, Any],
    matches: Sequence[Dict[str, Any]],
    categories: Dict[str, Dict[str, Any]],
    additional_feature: Optional[str] = None,
) -> Dict[str, Any]:
    rule_items = build_rule_recommendations(categories) if categories else []
    ai_items = _ai_recommendations(categories, idea_result) if categories else None
    items = ai_items or rule_items

    if matches:
        grouped: Dict[str, List[Dict[str, Any]]] = {}
        for category in config.CATEGORY_ORDER:
            group = [
                {
                    "app_id": app["app_id"],
                    "title": app.get("title"),
                    "similarity": app.get("description_relevance"),
                    "matched_terms": app.get("matched_terms", []),
                }
                for app in matches if app.get("category") == category
            ]
            if group:
                grouped[category] = group
        comparison = {
            "status": "matches_found",
            "message": None,
            "match_count": len(matches),
            "categories": grouped,
        }
    else:
        comparison = {
            "status": "no_meaningful_match",
            "label": config.CATEGORY_NONE,
            "message": "No relevant apps were found in the search results.",
            "match_count": 0,
            "categories": {},
        }

    additional = assess_additional_feature(additional_feature, idea_result, matches) if clean_text(additional_feature) else None

    return {
        "1_idea_overview": {
            "idea": idea_result.get("idea"),
            "language": idea_result.get("language"),
            "keywords": idea_result.get("keywords", []),
            **idea_result.get("overview", {}),
        },
        "2_competitor_discovery": {
            "queries_used": meta.get("queries_used", []),
            "candidates_found": meta.get("candidates_found", 0),
            "checked_in_detail": meta.get("checked", 0),
            "coverage": {
                "time_budget_seconds": meta.get("time", {}).get("budget_seconds"),
                "elapsed_seconds": meta.get("time", {}).get("elapsed_seconds"),
                "queries_skipped": meta.get("queries_skipped", []),
                "details_skipped": meta.get("details_skipped", 0),
                "details_failed": meta.get("details_failed", 0),
                "reviews_skipped": meta.get("reviews_skipped", 0),
            },
            "all_found_apps": meta.get("discovered", []),
            "relevant_apps": [
                {
                    "app_id": app["app_id"],
                    "title": app.get("title"),
                    "developer": app.get("developer"),
                    "store_rating": app.get("score"),
                    "summary": app.get("description_summary"),
                    "summary_source": app.get("summary_source"),
                    "feature_keywords": app.get("feature_keywords", []),
                }
                for app in matches
            ],
        },
        "3_comparison_results": comparison,
        "4_category_analytics": categories,
        "5_ai_improvement_recommendations": {
            "source": "gemini" if ai_items else "rule_based",
            "items": items,
        },
        "6_additional_feature_impact": additional,
        "7_final_report": {
            "evidence": _evidence_lines(categories, meta, matches),
            "implementation_priorities": [
                {"priority": item["priority"], "item": item["title"], "reason": item["why"]}
                for item in items[:5]
            ],
            "risks": _risks(categories, matches),
        },
    }
