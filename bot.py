import os, json
from flask import Flask, request, jsonify
import requests

app = Flask(__name__)

# Load from Render Environment Variables later
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN", "clippers123")
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN", "")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID", "")

# Simple memory - later we save to Google Sheets
users = {}

def send_whatsapp(to, text):
    if not WHATSAPP_TOKEN or not PHONE_NUMBER_ID:
        print(f"Would send to {to}: {text}")
        return
    url = f"https://graph.facebook.com/v21.0/{PHONE_NUMBER_ID}/messages"
    headers = {"Authorization": f"Bearer {WHATSAPP_TOKEN}", "Content-Type": "application/json"}
    data = {"messaging_product": "whatsapp", "to": to, "type": "text", "text": {"body": text}}
    requests.post(url, headers=headers, json=data)

@app.route("/")
def home():
    return "Clippers Hub Bot is Live! ✂️"

@app.route("/webhook", methods=["GET"])
def verify():
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")
    if mode == "subscribe" and token == VERIFY_TOKEN:
        return challenge, 200
    return "Verification failed", 403

@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.get_json()
    try:
        entry = data["entry"][0]["changes"][0]["value"]
        if "messages" in entry:
            msg = entry["messages"][0]
            sender = msg["from"]
            text = msg.get("text", {}).get("body", "").strip().lower()

            if sender not in users:
                users[sender] = {"step": "instagram"}
                send_whatsapp(sender, "Welcome to Clippers Hub! ✂️\n\nWhat is your Instagram username?")
            elif users[sender]["step"] == "instagram":
                users[sender]["instagram"] = text
                users[sender]["step"] = "form"
                send_whatsapp(sender, f"Thanks @{text}! ✅\n\nHave you filled the form? Reply YES or NO")
            elif users[sender]["step"] == "form":
                if text == "yes":
                    users[sender]["step"] = "done"
                    send_whatsapp(sender, "Perfect! You're in the Hub 🎉\nWe will message you with updates.")
                    print(f"NEW USER: {users[sender]} - Phone: {sender}")
                else:
                    send_whatsapp(sender, "No wahala! Fill the form here: https://forms.gle/your-form-link\nThen reply YES")
            else:
                send_whatsapp(sender, "You're already registered! 🎉 Reply HI to start again.")
    except Exception as e:
        print("Error:", e)
    return jsonify({"status": "ok"}), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)))
