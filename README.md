Data Collection and Review Cleaning:
Set up the Google Play Store review scraper to search for competitor apps based on an app idea.
Collected reviews from 5 competitor apps using the Google Play Scraper library.
Collected approximately 1,000 reviews and saved them to data/competitor_reviews.csv.
Implemented the review-cleaning process in backend/nlp/cleaning.py.
Removed duplicate reviews, empty review texts, and very short reviews.
Preserved meaningful negative reviews, including those that may contain useful user feedback.
Saved the cleaned dataset to data/cleaned_reviews.csv.
After cleaning, approximately 917 reviews remained.

Tools and Libraries Used:
Python
Pandas
Google Play Scraper
Visual Studio Code
Git and GitHub
