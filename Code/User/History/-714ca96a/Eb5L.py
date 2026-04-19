import os


# Flask app initialization
app = Flask(__name__)


# Routes
@app.route("/")
def index():
    return "Hello World!"


if __name__ == "__main__":
    app.run(debug=True)
