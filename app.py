from flask import Flask, request, jsonify, render_template
from google.oauth2 import id_token
from google.auth.transport import requests

app = Flask(__name__)

@app.route("/")
def home():
    return render_template("index.html")

CLIENT_ID = "467446766677-v3l6bu8o7cp1mpni5o60c8srr6stb6cd.apps.googleusercontent.com"

exception_emails = [
    "deyarjun99@gmail.com", "bretxhuang@gmail.com"
]

def verify(token):
    try:
        payload = id_token.verify_oauth2_token(token, requests.Request(), CLIENT_ID)
        email = payload["email"]
        name = payload["name"]
        domain = payload.get("hd")

        if not payload.get("email_verified"):
            return False

        if domain != "trinityschoolnyc.org" and email not in exception_emails:
            return False

        print("Hello, " + name + "!")
        print("Email: " + email)
        return True

    except ValueError:
        return False

@app.route("/verify", methods=["POST"])
def verify_user():
    token = request.json.get("token")
    approved = verify(token)

    if not approved:
        return jsonify({"message": "Access denied. Use a Trinity account."}), 401

    return jsonify({"message": "Access granted. Welcome to the Grapevine."})

if __name__ == "__main__":
    app.run(port=3000, debug=True)
