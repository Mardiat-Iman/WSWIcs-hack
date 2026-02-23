import streamlit as st
import requests

# API KEYS from secrets

WATCHMODE_API_KEY = st.secrets["WATCHMODE_API_KEY"]
GEMINI_API_KEY = st.secrets["GEMINI_API_KEY"]

# Streamlit UI

st.title("PickPerfect 🎬")

watch_type = st.radio("Type", ["Movie", "Show/Series"])
genre = st.multiselect(
    "Genre",
    ["Action", "Comedy", "Drama", "Sci-Fi", "Romance", "Thriller", "Other"]
)
length = st.selectbox("Length", ["Short (< 90 min)", "Medium", "Long"])
mood = st.text_input("Describe your mood / vibe (anything extra you want to add)")


# Gemini Ranking Function

def rank_titles_with_gemini(titles, user_mood_text, gemini_api_key):
    """
    Sends Watchmode titles and user mood description to Gemini to get ranked recommendations.
    """
    if not titles or not user_mood_text:
        return [t["title"] for t in titles]  # fallback: return original order

    titles_str = "\n".join([t["title"] for t in titles])

    prompt = f"""
You are a helpful movie/TV recommender. A user gave the following description of their mood/vibe:
"{user_mood_text}"

Here is a list of titles:
{titles_str}

Please rank the titles based on which ones best match the user's mood/vibe. Return the titles in a numbered list from best match to least relevant.
Only include the titles, no extra explanation.
"""

    url =  "https://generativelanguage.googleapis.com/v1beta2/models/gemini-1.5-t:generateText"
    headers = {
        "Authorization": f"Bearer {gemini_api_key}",
        "Content-Type": "application/json"
    }
    data = {
        "prompt": prompt,
        "temperature": 0.7,
        "maxOutputTokens": 500
    }

    response = requests.post(url, headers=headers, json=data)
    if response.status_code != 200:
        st.warning(f"Gemini API error: {response.status_code}")
        return [t["title"] for t in titles]

    response_json = response.json()
    ranked_text = response_json.get("candidates", [{}])[0].get("output", "").strip()
    ranked_titles = [line.split(". ", 1)[-1] for line in ranked_text.split("\n") if line.strip()]
    return ranked_titles


# Recommend Button Logic

if st.button("Recommend"):
    st.info("…Loading recommendations 🔃")

    # Step A — Map type to Watchmode value
    type_value = "movie" if watch_type == "Movie" else "tv_series"

    # Step B — Map genres to Watchmode genre IDs
    genre_map = {
        "Action": 1,
        "Comedy": 4,
        "Drama": 7,
        "Sci-Fi": 15,
        "Romance": 14,
        "Thriller": 17
    }

    if not genre:
        st.warning("Please select at least one genre!")
    else:
        genre_ids = [str(genre_map[g]) for g in genre if g in genre_map]
        genre_string = ",".join(genre_ids)

        # Step C — Build Watchmode API call
        url = "https://api.watchmode.com/v1/list-titles/"
        params = {
            "apiKey": WATCHMODE_API_KEY,
            "types": type_value,
            "genres": genre_string,
            "limit": 30
        }

        response = requests.get(url, params=params)

        # Step D — Handle Watchmode response
        if response.status_code == 200:
            data = response.json()
            titles = data.get("titles", [])

            if titles:
                # Step E — Rank with Gemini
                ranked_titles = rank_titles_with_gemini(titles, mood, GEMINI_API_KEY)

                st.subheader("Recommended Titles (Ranked by Your Mood):")
                for t in ranked_titles:
                    st.write(t)
            else:
                st.info("No titles found for this selection.")
        else:
            st.error(f"Watchmode API Error: {response.status_code} - {response.text}")