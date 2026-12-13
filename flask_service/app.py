import os

from flask import Flask, redirect, render_template, url_for

app = Flask(__name__)

# FastAPI ka address; browser ka JavaScript isi par API call karta hai
API_BASE = os.getenv("API_BASE", "http://127.0.0.1:8000/api/v1")


@app.context_processor
def inject_api_base():
    return {"api_base": API_BASE}


@app.get("/")
def home():
    return redirect(url_for("login_page"))


@app.get("/login")
def login_page():
    return render_template("login.html")


@app.get("/signup")
def signup_page():
    return render_template("signup.html")


@app.get("/app")
def app_home():
    return render_template("app_home.html")


@app.get("/shop")
def shop_page():
    return render_template("shop.html")


@app.get("/purchases")
def purchases_page():
    return render_template("purchases.html")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=True)
