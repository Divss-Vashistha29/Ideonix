import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_FOLDER = PROJECT_ROOT / "data"


def clean_reviews(df):
    # if review text is NaN, replace it with empty string and strip whitespace
    df["review_text"] = df["review_text"].fillna("").astype(str).str.strip()

    # Remove exact duplicates based on app_id and review_text
    df = df.drop_duplicates(
        subset=["app_id", "review_text"]
    ).copy()

    # remove empty reviews
    df = df[df["review_text"] != ""].copy()

    # Remove reviews with less than 3 characters like "ok", "no", "bad"
    df = df[df["review_text"].str.len() >= 3].copy()

    return df.reset_index(drop=True)


def main():
    input_file = DATA_FOLDER / "competitor_reviews.csv"
    output_file = DATA_FOLDER / "cleaned_reviews.csv"

    if not input_file.exists():
        print("Error: competitor_reviews.csv nahi mili.")
        return

    df = pd.read_csv(input_file)
    original_count = len(df)

    cleaned_df = clean_reviews(df)
    cleaned_df.to_csv(
        output_file, index=False, encoding="utf-8-sig"
    )

    print("Cleaning complete!")
    print(f"Original reviews: {original_count}")
    print(f"Cleaned reviews: {len(cleaned_df)}")
    print(f"Removed reviews: {original_count - len(cleaned_df)}")
    print(f"Saved to: {output_file}")


if __name__ == "__main__":
    main()