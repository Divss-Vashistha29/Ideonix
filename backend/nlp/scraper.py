import time
from pathlib import Path

import pandas as pd
from google_play_scraper import search, reviews, Sort


# Repository ke root folder ka path
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_FOLDER = PROJECT_ROOT / "data"
DATA_FOLDER.mkdir(parents=True, exist_ok=True)


def find_competitors(keywords):
    """Search for competitor apps on Google Play."""

    print(f"\nSearching Google Play for: {keywords}")

    results = search(
        keywords,
        lang="en",
        country="in",
        n_hits=10
    )

    if not results:
        print(" No matches found !")
        return []

    for number, app in enumerate(results, start=1):
        print(f"\n{number}. {app.get('title', 'Unknown app')}")
        print(f"   Developer: {app.get('developer', 'Unknown')}")
        print(f"   App ID: {app.get('appId', '')}")

    return results


def get_reviews(app_id, app_name, n=200):
    """ Fetch reviews for a specific app from Google Play."""

    print(f"\nReviews are being fetched for: {app_name}")

    all_reviews = []
    continuation_token = None

    while len(all_reviews) < n:
        batch_size = max(200, n - len(all_reviews))

        batch, continuation_token = reviews(
            app_id,
            lang="en",
            country="in",
            sort=Sort.NEWEST,
            count=batch_size,
            continuation_token=continuation_token
        )

        if not batch:
            break

        all_reviews.extend(batch)

        print(f"Progress: {len(all_reviews)}/{n}")

        if continuation_token is None:
            break

        time.sleep(2)

    rows = []

    for review in all_reviews:
        rows.append({
            "app_name": app_name,
            "app_id": app_id,
            "review_id": review.get("reviewId"),
            "review_text": review.get("content", ""),
            "rating": review.get("score"),
            "review_date": review.get("at"),
            "thumbs_up": review.get("thumbsUpCount", 0)
        })

    return rows


def choose_competitors(apps, mode):
    """ Select competitor apps either manually or automatically."""

    if mode == "automatic":
        selected = apps[:5]
        print(f"\nAutomatic mode: {len(selected)} apps selected.")
        return selected

    while True:
        choice = input(
            "\n Choose apps by number, e.g., 1,3,5: "
        )

        try:
            numbers = list(dict.fromkeys(
                int(value.strip())
                for value in choice.split(",")
                if value.strip()
            ))

            if not numbers:
                print("Choose less apps.")
                continue

            if any(number < 1 or number > len(apps)
                   for number in numbers):
                print("Choose valid app numbers from the list.")
                continue

            return [apps[number - 1] for number in numbers]

        except ValueError:
            print("Write app numbers using comma-separated, like 1,2,4.")


def main():
    keyword = input(
        "Enter keyword for app idea: "
    ).strip()

    if not keyword:
        print("Keyword cannot be empty.")
        return

    apps = find_competitors(keyword)

    if not apps:
        print(" No matches found !")
        return

    print("\nCompetitor selection mode:")
    print("1. Manual - Choose apps by number")
    print("2. Automatic - Top 5 apps select karo")

    mode_choice = input("Choose mode (1/2): ").strip()

    if mode_choice == "1":
        mode = "manual"
    elif mode_choice == "2":
        mode = "automatic"
    else:
        print("Invalid choice , Enter 1 or 2 .")
        return

    selected_apps = choose_competitors(apps, mode)
    collected_rows = []

    for app in selected_apps:
        app_id = app.get("appId")
        app_name = app.get("title", app_id)

        try:
            rows = get_reviews(
                app_id=app_id,
                app_name=app_name,
                n=200
            )
            collected_rows.extend(rows)

        except Exception as error:
            print(f"Error fetching {app_name}: {error}")

        time.sleep(2)

    if not collected_rows:
        print("\nNo reviews collected.")
        return

    df = pd.DataFrame(collected_rows)

    output_file = DATA_FOLDER / "competitor_reviews.csv"
    df.to_csv(output_file, index=False, encoding="utf-8-sig")

    print("\nCollection complete!")
    print(f"Selected apps: {len(selected_apps)}")
    print(f"Total reviews saved: {len(df)}")
    print(f"CSV file: {output_file}")


if __name__ == "__main__":
    main()