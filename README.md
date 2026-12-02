# FreshShare — Smart Food Donation & Waste Management System

A beginner-friendly individual final-year CSE project built with Python, Flask, HTML, CSS and SQLite.

## Features
- Responsive, editorial shopping-style interface inspired by modern fashion/lifestyle storefronts.
- Donor and receiver/NGO registration and login.
- Publish surplus food listings with category, quantity, location, best-before date and optional image URL.
- Browse, search and filter available food.
- Receiver accounts can request donations.
- Donors can approve, decline and mark requests as collected.
- Personal dashboard for listings and requests.
- SQLite database is created automatically on first run.

## Requirements
- Python 3.9 or newer
- VS Code (recommended)

## Run the project
1. Extract the ZIP.
2. Open the `freshshare_food_donation` folder in VS Code.
3. Open the terminal in that folder.
4. Create a virtual environment (recommended):

   Windows:
   ```
   py -m venv venv
   venv\Scripts\activate
   ```

   macOS/Linux:
   ```
   python3 -m venv venv
   source venv/bin/activate
   ```

5. Install packages:
   ```
   pip install -r requirements.txt
   ```
6. Start the app:
   ```
   python app.py
   ```
7. Open the address shown in the terminal, usually:
   `http://127.0.0.1:5000`

## Suggested demo flow
1. Register one account as **Food donor**.
2. Sign in and choose **Share food** to publish a listing.
3. Sign out.
4. Register another account as **NGO / Food receiver**.
5. Browse the home page and request the food.
6. Sign out and sign in as the donor.
7. Open Dashboard and approve the request, then mark it collected.

## Project structure
```
freshshare_food_donation/
├── app.py
├── requirements.txt
├── README.md
├── freshshare.db        (created automatically when app runs)
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── auth.html
│   ├── donate.html
│   ├── dashboard.html
│   └── about.html
└── static/
    └── style.css
```

## Important notes
- The demo uses online Unsplash image URLs and Google Fonts. Internet access is needed for those remote assets. The app itself runs locally.
- For uploaded images, this starter version accepts an optional image URL. File uploads can be added as a future enhancement.
- This is an academic prototype. It does not verify food safety, identity, pickup, or legal compliance. In a real deployment, add moderation, food-safety checks, contact privacy, CSRF protection, secure production secrets, HTTPS and proper notification delivery.
- Before deployment, set a strong `SECRET_KEY` environment variable and turn off Flask debug mode.
