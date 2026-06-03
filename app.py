from flask import Flask, request, jsonify, send_from_directory
from groq import Groq
import requests
import webbrowser

app = Flask(__name__, static_folder='.')

# ── CONFIG ──
from dotenv import load_dotenv
import os
load_dotenv()

GROQ_KEY = os.getenv("GROQ_KEY")
TMDB_KEY = os.getenv("TMDB_KEY")
client = Groq(api_key=GROQ_KEY)

# ── SERVE FRONTEND ──
@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

# ── PICK ENDPOINT ──
@app.route('/pick', methods=['POST'])
def pick():
    data = request.json
    vibes = data.get('vibes', [])
    content_type = data.get('type', 'Either')
    exclude = data.get('exclude', '')

    vibe_text = "\n".join([f"Person {i+1}: {v}" for i, v in enumerate(vibes)])

    prompt = f"""A group of people want to watch something together.
Here are their moods:
{vibe_text}
Content type preference: {content_type}

Suggest ONE perfect {content_type.lower()} for this group. Do NOT suggest {exclude if exclude else 'anything already suggested'}.
Respond in this EXACT format with no extra text:
TITLE: [exact title]
YEAR: [release year]
REASON: [2-3 fun sentences explaining why this fits everyone's vibe]
VIBE: [3-5 words describing the overall feel]"""

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=300
        )

        text = response.choices[0].message.content.strip()

        title = year = reason = vibe = ""
        for line in text.split("\n"):
            if line.startswith("TITLE:"):   title  = line.replace("TITLE:", "").strip()
            if line.startswith("YEAR:"):    year   = line.replace("YEAR:", "").strip()
            if line.startswith("REASON:"): reason = line.replace("REASON:", "").strip()
            if line.startswith("VIBE:"):   vibe   = line.replace("VIBE:", "").strip()

        # Fetch from TMDB
        poster = None
        rating = None
        search_type = "movie" if content_type == "Movie" else "tv" if content_type == "Show" else "multi"
        tmdb_url = f"https://api.themoviedb.org/3/search/{search_type}?api_key={TMDB_KEY}&query={title}&year={year}"
        tmdb_res = requests.get(tmdb_url).json()

        if tmdb_res.get("results"):
            movie = tmdb_res["results"][0]
            if movie.get("poster_path"):
                poster = f"https://image.tmdb.org/t/p/w300{movie['poster_path']}"
            if movie.get("vote_average"):
                rating = round(movie["vote_average"], 1)

        return jsonify({
            "title": title,
            "year": year,
            "reason": reason,
            "vibe": vibe,
            "poster": poster,
            "rating": rating
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    webbrowser.open('http://localhost:5000')
    app.run(debug=True, port=5000)