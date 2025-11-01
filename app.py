from flask import Flask, redirect, request, jsonify, session
from flask_cors import CORS
from google_auth_oauthlib.flow import Flow
import os
import pathlib
from googleapiclient.discovery import build

app = Flask(__name__)
app.secret_key = "your_secret_key_here"  # you can type anything random here
CORS(app)

# This line allows running on HTTP instead of HTTPS (for testing)
os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"

# Your Google OAuth credentials
GOOGLE_CLIENT_ID = "155614041521-o0d1kqdtu5ojqrsifo598dmbgoe2nf78.apps.googleusercontent.com"
client_secrets_file = os.path.join(pathlib.Path(__file__).parent, "client_secret.json")

# Setup the OAuth 2.0 flow
flow = Flow.from_client_secrets_file(
    client_secrets_file=client_secrets_file,
    scopes=[
        "https://www.googleapis.com/auth/userinfo.profile",
        "https://www.googleapis.com/auth/userinfo.email",
        "openid",
        "https://www.googleapis.com/auth/calendar.readonly"  # <-- added scope
    ],
    redirect_uri="http://127.0.0.1:5000/callback"
)

@app.route("/")
def home():
    return "Welcome to Google Sign-In API!"

@app.route("/login")
def login():
    authorization_url, state = flow.authorization_url()
    session["state"] = state
    return redirect(authorization_url)

@app.route("/callback")
def callback():
    flow.fetch_token(authorization_response=request.url)
    credentials = flow.credentials
    session["credentials"] = {
        "token": credentials.token,
        "refresh_token": credentials.refresh_token,
        "token_uri": credentials.token_uri,
        "client_id": credentials.client_id,
        "client_secret": credentials.client_secret,
        "scopes": credentials.scopes
    }

    # Get user info from Google API
    service = build('oauth2', 'v2', credentials=credentials)
    user_info = service.userinfo().get().execute()

    # After successful login, redirect back to React with user data
    name = user_info["name"]
    email = user_info["email"]
    picture = user_info["picture"]

    # Redirect to React frontend with user info in query parameters
    return redirect(
        f"http://localhost:3000/profile?name={name}&email={email}&picture={picture}"
    )

@app.route("/calendar")
def get_calendar():
    # Check if user is logged in
    if "credentials" not in session:
        return redirect("/login")

    from google.oauth2.credentials import Credentials

    creds_info = session["credentials"]
    creds = Credentials(
        token=creds_info["token"],
        refresh_token=creds_info.get("refresh_token"),
        token_uri=creds_info["token_uri"],
        client_id=creds_info["client_id"],
        client_secret=creds_info["client_secret"],
        scopes=creds_info["scopes"]
    )

    # Build the Calendar API service
    service = build("calendar", "v3", credentials=creds)

    events_result = (
        service.events()
        .list(calendarId="primary", maxResults=5, singleEvents=True, orderBy="startTime")
        .execute()
    )

    events = events_result.get("items", [])

    return jsonify(events)

if __name__ == "__main__":
    app.run(debug=True)
