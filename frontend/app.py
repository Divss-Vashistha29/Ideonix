import requests
import streamlit as st

API_URL = "http://127.0.0.1:8000"
CATEGORY_ORDER = ["Exact Match", "Strong Competitor", "Partial Match", "No Meaningful Match Found"]

st.set_page_config(page_title="Ideonix | App Idea Analysis", page_icon="💡", layout="wide")
st.title("💡 Ideonix")
st.subheader("AI-Powered App Idea Validation")
st.write("Enter your app idea and proposed features to compare it with Google Play apps.")

with st.form("idea_form"):
    idea = st.text_area("Your app idea", placeholder="An expense tracker with budget alerts and monthly reports")
    feature_text = st.text_area("Proposed features (comma-separated)", placeholder="Expense tracking, budget alerts, monthly reports")
    extra_text = st.text_input("Extra search keywords (optional)", placeholder="personal finance, spending tracker")
    submitted = st.form_submit_button("Analyze My Idea", type="primary")

if submitted:
    features = [x.strip() for x in feature_text.split(",") if x.strip()]
    extra_keywords = [x.strip() for x in extra_text.split(",") if x.strip()]
    if not idea.strip():
        st.error("Please enter your app idea.")
    elif not features:
        st.error("Please enter at least one proposed feature.")
    else:
        try:
            with st.spinner("Searching Google Play and comparing relevant apps. This may take a few minutes..."):
                response = requests.post(f"{API_URL}/compare",
                    json={"idea": idea.strip(), "features": features, "extra_keywords": extra_keywords}, timeout=1800)
            if response.ok:
                st.session_state["comparison"] = response.json()
                st.session_state["selected_app_id"] = None
            else:
                try:
                    message = response.json().get("detail", response.text)
                except ValueError:
                    message = response.text
                st.error(f"Comparison failed: {message}")
        except requests.RequestException as error:
            st.error(f"FastAPI connection failed. Ensure the API is running. Details: {error}")

comparison = st.session_state.get("comparison")
if comparison:
    st.divider()
    st.header("Comparison Results")
    apps = comparison.get("apps", [])
    counts = comparison.get("category_counts", {})
    st.caption(f"Run ID: {comparison.get('run_id', 'N/A')} | Relevant apps: {len(apps)}")
    cols = st.columns(4)
    for i, category in enumerate(CATEGORY_ORDER):
        cols[i].metric(category, counts.get(category, 0))

    if not apps:
        st.warning("No meaningful matching apps were found in the available Google Play results. This does not prove no similar app exists; try different keywords or features.")
    else:
        for category in CATEGORY_ORDER[:-1]:
            matches = [x for x in apps if x.get("category_name") == category]
            with st.expander(f"{category} ({len(matches)})"):
                if not matches:
                    st.info("No apps in this category.")
                    continue
                labels = {f"{x.get('title') or x.get('app_id')} — Score: {x.get('combined_score', 0)}%": x["app_id"] for x in matches}
                label = st.selectbox("Choose an app", list(labels), key=f"{comparison['run_id']}_{category}")
                app_id = labels[label]
                selected = next(x for x in matches if x["app_id"] == app_id)
                st.write(selected.get("classification_reason", ""))
                st.write("**Description summary:**", selected.get("description_summary") or "Not available")
                try:
                    app_features = selected.get("existing_features", [])
                    if isinstance(app_features, str):
                        import json
                        app_features = json.loads(app_features or "[]")
                except (ValueError, TypeError):
                    app_features = []
                st.write("**Existing app features (extracted from listing):**")
                if app_features:
                    for feature in app_features:
                        st.markdown(f"- {feature}")
                else:
                    st.caption("No clear feature statements could be extracted from this app listing.")
                if st.button("Open app details", key=f"open_{comparison['run_id']}_{category}"):
                    st.session_state["selected_app_id"] = app_id
                    st.rerun()

        selected_id = st.session_state.get("selected_app_id")
        if selected_id:
            st.divider()
            st.header("Selected App Details")
            try:
                r = requests.get(f"{API_URL}/runs/{comparison['run_id']}/apps/{selected_id}", timeout=30)
                if not r.ok:
                    st.error(f"Failed to load app details: {r.text}")
                else:
                    d = r.json()
                    st.subheader(d.get("title") or d.get("app_id"))
                    if d.get("app_url"):
                        st.markdown(f"[Open on Google Play]({d['app_url']})")
                    left, right = st.columns(2)
                    with left:
                        for label, key in [("Developer","developer"),("Rating","rating"),("Ratings count","ratings_count"),("Total reviews","total_reviews"),("Reviews fetched","review_count_fetched"),("Installs","installs")]:
                            st.write(f"**{label}:**", d.get(key) if d.get(key) not in (None, "") else "Not available")
                    with right:
                        for label, key in [("Play Store category","category"),("Release date","release_date"),("Last updated","last_updated"),("Version","version"),("Classification","category_name")]:
                            st.write(f"**{label}:**", d.get(key) if d.get(key) not in (None, "") else "Not available")
                    st.subheader("App description summary")
                    st.write(d.get("description_summary") or "Not available")
                    st.subheader("Existing app features (extracted from listing)")
                    existing_features = d.get("existing_features", [])
                    if existing_features:
                        for feature in existing_features:
                            st.markdown(f"- {feature}")
                    else:
                        st.info("No clear feature statements could be extracted from the available listing text.")
                    st.subheader("Recent changes")
                    st.write(d.get("recent_changes") or "Not available")
                    st.subheader("Comparison scores")
                    score_cols = st.columns(4)
                    for col, label, key in zip(score_cols, ["Listing relevance","Review relevance","Feature match","Combined score"], ["description_relevance","review_relevance","feature_match_score","combined_score"]):
                        col.metric(label, f"{float(d.get(key) or 0):.1f}%")
                    st.write("**Classification reason:**", d.get("classification_reason") or "Not available")
                    st.subheader("Proposed feature comparison")
                    rows = d.get("feature_comparison", [])
                    if rows:
                        for row in rows:
                            st.markdown(f"- **{row.get('proposed_feature', 'Feature')}** — {row.get('status', 'Not confirmed')}")
                            st.caption(f"Listing evidence: {'Found' if row.get('description_evidence') else 'Not found'} | Review mention: {'Found' if row.get('review_evidence') else 'Not found'}")
                    else:
                        st.info("Feature evidence is not available.")
                    st.subheader("Saved reviews")
                    reviews_list = d.get("saved_reviews", [])
                    if reviews_list:
                        for i, review in enumerate(reviews_list[:30], 1):
                            with st.expander(f"Review {i}"):
                                st.write(review.get("content") or "Review text unavailable")
                                st.caption(f"Rating: {review.get('score', 'Not available')}")
                    else:
                        st.info("No saved reviews available.")
            except requests.RequestException as error:
                st.error(f"Could not load app details: {error}")

st.caption("Existing features are extracted from public listing text and may be incomplete. Proposed-feature matches are evidence from listing text/reviews, not proof of implementation.")
