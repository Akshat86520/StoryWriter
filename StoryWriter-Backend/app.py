from flask import Flask, jsonify, request, render_template
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
import bcrypt
from dotenv import load_dotenv
import os
import json
from textblob import TextBlob
import google.generativeai as genai


# ================== LOAD ENV ==================
load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
if not GOOGLE_API_KEY:
    raise RuntimeError("❌ GOOGLE_API_KEY not found in environment")

genai.configure(api_key=GOOGLE_API_KEY)

# ================== APP SETUP ==================

app = Flask(__name__, static_folder='static', template_folder='templates')
CORS(app)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///storywriter.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ================== DATABASE MODELS ==================

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)

class Story(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    author = db.Column(db.String(100), nullable=False)
    content = db.Column(db.Text, nullable=False)
    language = db.Column(db.String(10), nullable=False, default="en")
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))

# ================== PAGES ==================

@app.route('/')
def home():
    return render_template('login.html')

@app.route('/signup-page')
def signup_page():
    return render_template('signup.html')

@app.route('/writer')
def writer_page():
    return render_template('writer.html')

# ================== AUTH ==================

@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    user = User.query.filter_by(username=data.get("username")).first()

    if not user or not bcrypt.checkpw(
        data.get("password").encode(),
        user.password.encode()
    ):
        return jsonify({"success": False}), 401

    return jsonify({"success": True, "user_id": user.id})

@app.route('/signup', methods=['POST'])
def signup():
    data = request.get_json()

    if User.query.filter_by(username=data["username"]).first():
        return jsonify({"message": "User exists"}), 409

    hashed = bcrypt.hashpw(data["password"].encode(), bcrypt.gensalt())
    user = User(username=data["username"], password=hashed.decode())

    db.session.add(user)
    db.session.commit()

    return jsonify({"message": "Account created"}), 201

# ================== STORIES ==================

@app.route('/stories', methods=['GET'])
def get_stories():
    user_id = request.args.get("user_id")

    if not user_id:
        return jsonify([])

    try:
        stories = Story.query.filter_by(user_id=int(user_id)).all()
    except:
        return jsonify([])

    return jsonify([
        {
            "id": s.id,
            "title": s.title,
            "author": s.author,
            "language": s.language,
            "content": s.content
        }
        for s in stories
    ])

# ================== GENERATE STORY ==================

@app.route('/generate-story', methods=['POST'])
def generate_story():
    try:
        data = request.get_json()

        mood = data.get("mood", "calm")
        title = data.get("title", "").strip()
        prompt = data.get("prompt", "").strip()

        instruction = f"""
You are a creative story writer for children aged 10–11.

Rules:
- If the user text is empty, start a NEW story based on the title.
- If text exists, continue AFTER the last sentence.
- Mood: {mood}
- Keep language simple and engaging.
- Write 2 short paragraphs.

Story title: {title if title else "Untitled"}

User text:
{prompt if prompt else "(start a new story)"}
"""

        model = genai.GenerativeModel("gemini-1.5-flash")
        response = model.generate_content(instruction)

        return jsonify({
            "text": response.text,
            "mood": mood
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ================== WRITER BLOCK ==================

@app.route('/writer-block', methods=['POST'])
def writer_block():
    try:
        data = request.get_json()
        current_story = data.get("current_story", "").strip()
        mood = data.get("mood", "neutral")
        # from google import genai
        # client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

        # for m in client.models.list():
        #     print(m.name)
        instruction = f"""
You are an expert creative writing assistant.

The mood of the story is: {mood}.
All suggestions must maintain this mood.

Return ONLY valid JSON.

Format strictly like:

{{
  "plot_twists": ["idea1", "idea2", "idea3"],
  "conflict": "one conflict idea"
}}

Story:
{current_story if current_story else "Create a creative starting direction."}
"""

        model = genai.GenerativeModel("gemini-2.5-flash")
        response = model.generate_content(instruction)

        raw_text = getattr(response, "text", None)
        if not raw_text:
            raw_text = response.candidates[0].content.parts[0].text

        raw_text = raw_text.strip()

        if raw_text.startswith("```"):
            raw_text = raw_text.split("```")[1]
            raw_text = raw_text.replace("json", "").strip()

        parsed_response = json.loads(raw_text)

        return jsonify(parsed_response)

    except Exception as e:
        return jsonify({
            "error": "Invalid AI response format",
            "details": str(e)
        }), 500
# ================== CREATIVITY SCORE ==================

@app.route('/creativity-score', methods=['POST'])
def creativity_score():
    try:
        data = request.get_json()
        story = data.get("story", "").strip()

        if not story:
            return jsonify({
                "score": 0,
                "feedback": ["Start writing your story first."]
            })

        # Spelling Check
        blob = TextBlob(story)
        misspelled = []

        for word in blob.words:
            corrected = str(TextBlob(word).correct())
            if word.lower() != corrected.lower():
                misspelled.append(word)

        misspelled_count = len(set(misspelled))

        words = story.split()
        total_words = len(words)
        unique_words = len(set(words))
        sentence_count = story.count('.') + story.count('!') + story.count('?')
        dialogue_count = story.count('"')

        score = 0
        feedback = []

        if total_words > 100:
            score += 30
        else:
            feedback.append("Try expanding your story with more details.")

        if unique_words / total_words > 0.5:
            score += 30
        else:
            feedback.append("Try using more varied vocabulary.")

        if sentence_count >= 3:
            score += 20
        else:
            feedback.append("Add more complete sentences to improve flow.")

        if dialogue_count >= 2:
            score += 20
        else:
            feedback.append("Consider adding dialogue to make it engaging.")

        if misspelled_count == 0:
            score += 20
        else:
            feedback.append(f"Found {misspelled_count} possible spelling errors.")

        return jsonify({
            "score": score,
            "feedback": feedback,
            "spelling_errors": list(set(misspelled))
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ================== RUN ==================

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)