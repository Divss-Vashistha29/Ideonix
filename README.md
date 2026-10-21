Ideonix — AI-Powered App Idea Validation & Market Gap Analysis

Ideonix is an AI-powered application idea analysis platform that helps users evaluate a proposed app idea against existing applications available on Google Play. It identifies potential competitors, compares proposed features with available app listing information, analyzes user reviews, and highlights possible market gaps.

The goal is to help developers understand existing solutions, identify areas for improvement, and make more informed decisions before developing their applications.

«Project status: Under development. The current implementation includes Google Play app discovery, metadata collection, five-category competitor classification, review collection and sentiment analysis, and a Streamlit frontend with a FastAPI backend. Additional analysis and integration features are planned.»

---

Table of Contents

- "Project Overview" (#project-overview)
- "Objectives" (#objectives)
- "Key Features" (#key-features)
- "System Workflow" (#system-workflow)
- "Five-Category Classification" (#five-category-classification)
- "Project Architecture" (#project-architecture)
- "Team Responsibilities" (#team-responsibilities)
- "Technology Stack" (#technology-stack)
- "Project Structure" (#project-structure)
- "Installation and Setup" (#installation-and-setup)
- "Running the Application" (#running-the-application)
- "Data Storage" (#data-storage)
- "Git Workflow and Commands" (#git-workflow-and-commands)
- "Development Guidelines" (#development-guidelines)
- "Limitations" (#limitations)
- "Future Enhancements" (#future-enhancements)
- "Team" (#team)

---

Project Overview

When developers plan a new application, they need to understand whether similar applications already exist, which features competitors provide, what users complain about, and what improvements could differentiate their product.

Ideonix aims to simplify this process by collecting publicly available Google Play information and analyzing it against a user's proposed application idea.

The platform considers:

- App title, description, summary, and available listing information.
- Proposed features entered by the user.
- App ratings, rating counts, review counts, and other available metadata.
- User reviews and review sentiment.
- Potential feature gaps and opportunities for improvement.

The results are presented through an interactive dashboard, allowing users to explore competitor categories, individual applications, and supporting evidence.

Objectives

1. Automate the discovery of relevant existing applications.
2. Compare a user's app idea with available competitor information.
3. Classify discovered applications into five competitor categories.
4. Identify proposed features that appear in available app listing text.
5. Analyze user reviews to understand sentiment and recurring feedback.
6. Preserve collected data for repeatable analysis and future reporting.
7. Provide an interactive interface for exploring results.
8. Support evidence-based product planning without guaranteeing market success.

Key Features

1. App Idea Input

Users can enter a short or detailed application idea and provide a list of proposed features.

Example:

- App idea: An AI chatbot that organizes conversation history into searchable folders.
- Proposed features: Chat history management, folder organization, topic-based search.

2. Google Play App Discovery

The backend searches Google Play using keywords derived from the user's idea and optional additional keywords.

Discovered apps are deduplicated using their application IDs.

3. Competitor Information Collection

Where available, Ideonix collects:

- App title and developer.
- App description and summary.
- Rating and rating count.
- Total review count and number of reviews fetched.
- Install range.
- App category or genre.
- Release date and last-updated date.
- Version and recent changes.
- Google Play URL and screenshots.

Unavailable fields are handled as missing information rather than invented values.

4. Five-Category Classification

Each discovered application is assigned an initial competitor category based on the available comparison evidence.

5. Feature Comparison

Ideonix compares proposed features with the information available in app listings and reviews.

Feature evidence is distinguished as:

- Mentioned in the app listing.
- Mentioned in reviews only.
- Not confirmed in the available text.

A feature mentioned in a review is not automatically treated as an implemented application feature.

6. Review Analysis

The system collects available reviews and performs sentiment analysis to help identify positive feedback, negative feedback, and potential areas of user dissatisfaction.

Review analysis is intended to support future theme extraction and evidence-based market-gap identification.

7. Interactive Dashboard

The planned user experience is:

1. Enter an app idea and its proposed features.
2. Start the analysis.
3. View counts for the five competitor categories.
4. Open a category to see its applications.
5. Select an application to inspect its metadata, feature comparison, and review evidence.
6. Explore potential gaps and recommendations as those modules become available.

8. Data Persistence

Each analysis run is stored separately under "data/idea_runs/". The system preserves comparison results, app metadata, and collected review data for later analysis.

---

System Workflow

User enters app idea and proposed features
                  |
                  v
       Streamlit Frontend
                  |
                  v
          FastAPI Backend
                  |
                  v
      Keyword Generation
                  |
                  v
      Google Play Discovery
                  |
                  v
       App Metadata Fetching
                  |
                  v
    Description and Feature Comparison
                  |
                  v
         Review Collection
                  |
                  v
       Five-Category Classification
                  |
                  v
       Save Results and Reviews
                  |
                  v
       Category Counts Dashboard
                  |
                  v
    Category -> Application -> Details

The workflow is being developed incrementally. Detailed metadata and review views depend on successful backend integration and the availability of collected data.

Five-Category Classification

Ideonix uses the following categories:

Category| Meaning
Exact Match| Available evidence indicates a very close match between the proposed idea and an existing application.
Strong Competitor| The application appears to address a substantially similar problem or audience.
Partial Match| Some proposed features or aspects of the idea overlap with the application.
Indirect Competitor| The application may address a related need, although direct overlap is limited.
No Meaningful Match Found| The available evidence does not establish a meaningful match.

Classification is an initial heuristic, not a definitive judgment of product similarity. Keyword overlap, incomplete listings, and limited review samples can affect the result. Categories should be interpreted alongside the evidence and explanation shown for each app.

---

Project Architecture

Ideonix follows a frontend-backend architecture.

Frontend — Streamlit

Responsibilities:

- Accept the user's idea and proposed features.
- Provide optional keyword input.
- Send analysis requests to the backend API.
- Display progress and errors.
- Show category counts.
- Display application lists within each category.
- Show application metadata, feature evidence, and review information.

Primary directory: "frontend/"

Backend — FastAPI

Responsibilities:

- Expose API endpoints for idea analysis and result retrieval.
- Coordinate the existing NLP and Google Play scraping modules.
- Run app comparison and classification.
- Retrieve saved results and review data.
- Return structured JSON responses to the frontend.

Primary directory: "backend/"

NLP and Data Collection

Responsibilities:

- Generate search keywords.
- Clean and process collected text.
- Compare app descriptions and proposed features.
- Calculate review relevance where supported.
- Analyze sentiment and prepare evidence for future theme analysis.

Primary directory: "backend/nlp/"

Data Storage

Responsibilities:

- Store each analysis run separately.
- Preserve app comparison results in CSV format.
- Store app metadata and idea information.
- Store collected reviews and sentiment-analysis output.

Primary directory: "data/"

Architecture Diagram

+--------------------------+
|   Streamlit Frontend     |
|   frontend/app.py        |
+------------+-------------+
             |
             | HTTP / JSON
             v
+--------------------------+
|      FastAPI Backend     |
|      backend/api.py      |
+------------+-------------+
             |
       +-----+------+
       |            |
       v            v
+--------------+  +----------------+
| NLP Modules  |  | Google Play    |
| Comparison   |  | Scraper        |
| Classification| | Metadata/Reviews|
+------+-------+  +-------+--------+
       |                  |
       +--------+---------+
                |
                v
+--------------------------+
|      Data Storage        |
| CSV / JSON / Review Data |
+------------+-------------+
             |
             v
+--------------------------+
| Results returned to UI   |
| Categories -> Apps ->    |
| Metadata and Evidence    |
+--------------------------+

---

Team Responsibilities

The project is organized into four main areas so team members can work in parallel while coordinating through shared APIs and data formats.

1. Divyanshi — Data and NLP Lead

Primary focus: Competitor discovery, text processing, comparison logic, and review analysis.

Responsibilities:

- Develop and maintain Google Play scraping workflows.
- Clean and normalize app descriptions and review text.
- Generate and refine search keywords.
- Support Hindi, English, and Hinglish idea processing.
- Develop the five-category classification logic.
- Compare proposed features with app listing evidence.
- Support sentiment analysis and review-theme extraction.
- Identify potential market gaps using available evidence.
- Evaluate comparison quality and document limitations.

Main areas: "backend/nlp/", relevant data-processing code, and comparison evaluation.

2. Anjali — Dashboard and Data Analytics Lead

Primary focus: Interactive results visualization and analytical presentation.

Responsibilities:

- Design the competitor analysis dashboard.
- Display counts for all five categories.
- Build category-wise application lists.
- Present ratings, developers, descriptions, and available metadata.
- Visualize review sentiment and recurring themes.
- Design feature comparison and evidence cards.
- Present potential gaps, recommendations, and opportunity indicators.
- Keep the dashboard responsive and easy to navigate.

Main area: Frontend dashboard and data visualization.

3. Deepika — Input Flow, Frontend Support, and Testing Lead

Primary focus: User input, interaction flow, testing, and documentation.

Responsibilities:

- Develop the idea input interface.
- Support proposed-feature and keyword input.
- Improve loading, navigation, and error messages.
- Test the complete user journey from input to results.
- Check API integration and invalid-input handling.
- Document bugs and coordinate fixes with the responsible teammate.
- Prepare project documentation, presentation material, and demo workflow.

Main area: Frontend input flow, testing, and project documentation.

4. Mustafa — Full-Stack Development and Integration Lead

Primary focus: Connecting frontend, backend, APIs, and stored data.

Responsibilities:

- Integrate Streamlit with the FastAPI backend.
- Connect API endpoints with the existing NLP modules.
- Coordinate JSON response formats and data contracts.
- Connect category counts, application lists, and detail views.
- Integrate saved CSV and JSON results with the dashboard.
- Support authentication or database connectivity if included in scope.
- Assist with debugging, deployment, and performance optimization.
- Ensure the end-to-end workflow functions consistently.

Main area: Full-stack integration and backend/frontend coordination.

Team Coordination

- Divyanshi maintains comparison and NLP logic.
- Anjali develops the analytical dashboard.
- Deepika supports input flow, testing, and documentation.
- Mustafa coordinates end-to-end integration.

Changes to shared API responses or output formats should be communicated before merging. Dashboard requirements should be agreed upon with the backend team so that the API returns the fields the interface needs.

---

Technology Stack

Technology| Purpose
Python| Main programming language
Streamlit| Frontend and interactive dashboard
FastAPI| Backend API
Uvicorn| ASGI server for FastAPI
"google-play-scraper"| Google Play app discovery, metadata, and reviews
CSV| Structured comparison-result storage
JSON| Idea, metadata, review, and analysis storage
NLP and text-processing libraries| Keyword processing and comparison
Sentiment analysis model| Review sentiment classification
Git and GitHub| Version control and team collaboration

The exact libraries and versions should be recorded in "requirements.txt" or the project's chosen dependency-management file.

---

Project Structure

The following is the intended high-level structure. Some files may be added or reorganized as implementation continues.

Ideonix/
│
├── backend/
│   ├── api.py
│   └── nlp/
│       ├── scraper.py
│       ├── cleaning.py
│       ├── idea_input.py
│       ├── idea_compare.py
│       ├── description_matching.py
│       ├── feature_matching.py
│       ├── sentiment.py
│       └── analyze_saved_reviews.py
│
├── frontend/
│   └── app.py
│
├── data/
│   └── idea_runs/
│       └── <analysis_run>/
│           ├── idea.json
│           ├── comparison.csv
│           ├── <app_id>_reviews.json
│           └── sentiment output files, when generated
│
├── tests/                  # Add as tests are developed
├── requirements.txt        # If maintained by the project
├── .gitignore
└── README.md

Important: The structure above documents the main modules and intended organization. Keep the existing project files and actual filenames in sync with this README rather than creating duplicate modules unnecessarily.

---

Installation and Setup

Prerequisites

- Python installed on your system.
- Git installed.
- A local clone of the Ideonix repository.
- Internet access for Google Play data collection.
- VS Code or another Python editor.

1. Clone the Repository

git clone <YOUR_GITHUB_REPOSITORY_URL>
cd Ideonix

Replace the placeholder with the actual GitHub repository URL.

If the repository contains a nested "Ideonix" project directory, enter the inner folder that contains "backend", "frontend", and "data".

2. Create a Virtual Environment

Windows PowerShell:

python -m venv .venv

Activate it:

.\.venv\Scripts\Activate.ps1

If PowerShell blocks activation, follow your system's execution-policy guidance or use the VS Code terminal configured for the project.

3. Install Dependencies

If the project has a maintained "requirements.txt":

python -m pip install -r requirements.txt

If dependencies are not yet recorded, install the packages required by the current implementation and then maintain a dependency file so teammates can reproduce the environment.

4. Verify the Project Root

In PowerShell:

Get-ChildItem -Directory

From the correct project root, you should see the project's folders, including "backend" and "frontend".

---

Running the Application

Run commands from the inner project root, not from inside "frontend" or "backend".

Terminal 1 — Start FastAPI

python -m uvicorn backend.api:app --reload

If the backend module is named or located differently in your current branch, adjust the import path to match the actual file structure.

The API will typically be available at:

- API base: "http://127.0.0.1:8000"
- Interactive API documentation: "http://127.0.0.1:8000/docs"

Terminal 2 — Start Streamlit

Open a second terminal at the same project root:

python -m streamlit run frontend/app.py

Streamlit will print the local address where the frontend is available, commonly:

"http://localhost:8501"

Keep the backend terminal running while using the frontend.

---

Data Storage

Each comparison run should be stored separately to avoid overwriting earlier analyses.

Typical outputs include:

- "idea.json" — the submitted idea and search keywords.
- "comparison.csv" — competitor metadata, classification, comparison scores, and reasons.
- "<app_id>_reviews.json" — collected review text and associated scores.
- Sentiment output files — sentiment results for processed reviews.

Data Handling Guidelines

- Preserve previous analysis runs.
- Do not commit virtual environments or API secrets.
- Avoid committing large generated datasets unless the team explicitly needs them in version control.
- Do not invent missing metadata.
- Keep the number of fetched reviews distinct from the app's total review count.
- Use stable field names across backend responses, CSV files, and frontend components.

---

Git Workflow and Commands

The team should use branches so that one person's changes do not accidentally overwrite another person's work.

1. Check the Current Branch and Changes

git status
git branch

2. Create a New Feature Branch

git switch -c feature/your-feature-name

Examples:

git switch -c feature/category-dashboard
git switch -c feature/feature-comparison
git switch -c feature/api-integration

Choose a branch name that describes your task.

3. Review Changes

git status
git diff

4. Stage Changes

Stage all intended project changes:

git add .

Before committing, check that generated files, secrets, virtual environments, and unrelated files are not being added.

Alternatively, stage only selected files:

git add backend/api.py frontend/app.py

5. Commit Changes

git commit -m "Add competitor classification workflow"

Use a short message describing what changed.

6. Push a New Branch

git push -u origin feature/your-feature-name

7. Update Your Local Branch

For the shared main branch:

git switch main
git pull origin main

Then return to your feature branch:

git switch feature/your-feature-name

If the main branch has new changes, integrate them according to the team's agreed workflow and resolve any conflicts before pushing.

8. Open a Pull Request

On GitHub:

1. Open the repository.
2. Select the recently pushed branch.
3. Create a Pull Request targeting the agreed base branch.
4. Describe the changes and tests performed.
5. Request review from the relevant teammate.
6. Merge after review and conflict resolution.

9. Check Recent Commits

git log --oneline -5

10. Important Git Safety Rules

- Do not delete or replace the shared project structure without coordinating with the team.
- Do not force-push to a shared branch unless the team explicitly agrees.
- Do not use "git reset --hard" to solve an unfamiliar problem; it can discard local work.
- Check "git status" before committing.
- Commit working changes in small, understandable steps.
- Keep the README updated when architecture, API routes, dependencies, or team responsibilities change.

---

Development Guidelines

API and Data Contracts

The frontend and backend should agree on stable JSON field names. A category response should provide enough information to display category counts, and an application detail response should provide available metadata, feature evidence, and review evidence.

Example conceptual response:

{
  "category": "Strong Competitor",
  "count": 12,
  "apps": [
    {
      "app_id": "example.application.id",
      "title": "Example App",
      "rating": 4.2,
      "developer": "Example Developer",
      "classification_reason": "Available listing evidence overlaps with the proposed idea."
    }
  ]
}

This is an illustrative schema, not a claim that the current API already returns these exact fields.

Performance

Google Play requests can take time, especially when many keywords and apps are processed. Consider request limits, caching, duplicate removal, progress indicators, timeouts, and loading detailed data only when needed.

Testing

Before merging a change:

- Check that the module imports successfully.
- Test invalid and empty user input.
- Test the API response and frontend display.
- Confirm that saved CSV and JSON files contain the expected fields.
- Confirm that old analysis runs remain intact.
- Check error handling when metadata or reviews are unavailable.

---

Limitations

- Google Play data availability can vary by application and region.
- App listings may omit features or contain incomplete metadata.
- Review samples may not represent every user.
- Keyword-based comparisons can produce false matches or miss semantically related applications.
- A review mentioning a feature does not prove that the feature is implemented.
- Sentiment classification and competitor categories may be imperfect.
- Identified market gaps are hypotheses requiring further validation.
- Ideonix does not guarantee an app's commercial success.

---

Future Enhancements

Planned improvements may include:

- Stronger semantic similarity between app ideas and descriptions.
- Improved Hindi, English, and Hinglish support.
- Review-theme extraction and complaint clustering.
- Evidence-backed market-gap identification.
- Proposed-feature feasibility and risk assessment.
- Opportunity analysis and MVP recommendations.
- Development progress tracking.
- Additional data sources beyond Google Play.
- Developer discovery through publicly available company profiles and official contact links.
- More comprehensive automated tests and deployment support.

These enhancements should be treated as planned work until implemented and tested.

---

Team

Ideonix is developed collaboratively by four team members:

- Divyanshi — Data and NLP Lead
- Anjali — Dashboard and Data Analytics Lead
- Deepika — Input Flow, Frontend Support, and Testing Lead
- Mustafa — Full-Stack Development and Integration Lead

---

Project Vision

Ideonix aims to connect app idea validation, competitor discovery, feature comparison, and user-feedback analysis in one platform. By presenting results with transparent evidence and clear limitations, it helps developers explore opportunities and plan their next steps more effectively.
