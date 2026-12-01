"""
Language Grammar Tutor
Paste a paragraph -> the LLM returns the corrected text plus a list of
(error, correction, rule) as JSON -> the app highlights every change.
"""
import difflib
import html
import json
import os
from collections import Counter

import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
MODEL = "gemini-4-hydrogen"

SYSTEM_PROMPT = """You are a patient English grammar tutor for language learners.
Correct the learner's paragraph and explain each mistake simply.

Rules:
1. Fix only grammar, spelling, punctuation and word choice errors.
   Keep the learner's meaning, tone and sentence structure. Do not rewrite for style.
2. For every change, report the exact wrong words as they appear in the original,
   the corrected words, and the grammar rule in one short, simple sentence.
3. Give each error a type from this list: tense, subject-verb agreement, article,
   preposition, plural, spelling, punctuation, word order, pronoun, other.
4. If the paragraph has no errors, return it unchanged with an empty "errors" list.

Respond with JSON only, in exactly this format:
{
  "corrected_text": "the full corrected paragraph",
  "errors": [
    {"error": "wrong words", "correction": "right words",
     "rule": "short explanation", "type": "one type from the list"}
  ],
  "feedback": "one encouraging sentence naming the learner's main weak area"
}"""

SAMPLES = {
    "Choose a sample...": "",
    "Tenses and agreement": "Yesterday I go to the market and buy some vegetables. My mother cook them for dinner and everyone in my family enjoy it very much.",
    "Articles and prepositions": "I am student of engineering college. I live at Chennai since five years and I am interested on artificial intelligence.",
    "Spelling and punctuation": "their are many reasons why i like reading books, it help me to relax and i learn new thing's every day",
    "Plurals and word order": "She have three brother and two sister. Always they are helping me in my homeworks.",
    "Already correct": "The weather was pleasant this morning, so we decided to walk to the library together.",
}


def get_client():
    key = st.session_state.get("api_key") or os.getenv("GEMINI_API_KEY")
    if not key:
        return None
    return genai.Client(api_key=key)


def check_grammar(client, paragraph):
    """Send the paragraph to Gemini and return the parsed JSON result."""
    response = client.models.generate_content(
        model=MODEL,
        contents=f"Learner's paragraph:\n{paragraph}",
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
            temperature=0.2,
        ),
    )
    text = response.text.strip().replace("```json", "").replace("```", "")
    data = json.loads(text)
    data.setdefault("errors", [])
    data.setdefault("feedback", "")
    return data


def highlight_changes(original, corrected):
    """Word-level diff: removed words in red strikethrough, added words in green."""
    a, b = original.split(), corrected.split()
    parts = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b).get_opcodes():
        if tag == "equal":
            parts.append(html.escape(" ".join(a[i1:i2])))
            continue
        if i2 > i1:
            parts.append(f'<del class="gt-del">{html.escape(" ".join(a[i1:i2]))}</del>')
        if j2 > j1:
            parts.append(f'<ins class="gt-ins">{html.escape(" ".join(b[j1:j2]))}</ins>')
    return " ".join(parts)


# ---------------- UI ----------------
st.set_page_config(page_title="Grammar Tutor", page_icon="✏️", layout="centered")
st.markdown(
    """<style>
    .gt-box {font-size: 1.1rem; line-height: 1.9; padding: 1rem 1.2rem;
             border-left: 4px solid #2f6fa3; border-radius: 4px;
             background: rgba(47,111,163,0.07);}
    .gt-del {color: #c0392b; text-decoration: line-through; background: rgba(192,57,43,0.12);
             padding: 0 3px; border-radius: 3px;}
    .gt-ins {color: #1e8449; text-decoration: none; font-weight: 600;
             background: rgba(30,132,73,0.14); padding: 0 3px; border-radius: 3px;}
    </style>""",
    unsafe_allow_html=True,
)

if "mistake_counts" not in st.session_state:
    st.session_state.mistake_counts = Counter()

with st.sidebar:
    st.header("Settings")
    if not os.getenv("GEMINI_API_KEY"):
        st.session_state.api_key = st.text_input("Gemini API key", type="password")
        st.caption("Get a free key at aistudio.google.com, or put it in a .env file.")
    else:
        st.success("API key loaded from .env")
    st.caption(f"Model: {MODEL}")

    st.header("Your repeated mistakes")
    if st.session_state.mistake_counts:
        st.bar_chart(dict(st.session_state.mistake_counts.most_common()))
        if st.button("Reset tally"):
            st.session_state.mistake_counts = Counter()
            st.rerun()
    else:
        st.caption("Check a paragraph to start tracking which mistakes you repeat.")

st.title("✏️ Grammar Tutor")
st.write("Paste a paragraph you wrote. You'll get it back corrected, with each mistake explained.")

sample = st.selectbox("Try a sample", list(SAMPLES.keys()))
paragraph = st.text_area("Your paragraph", value=SAMPLES[sample], height=150)

if st.button("Check my grammar", type="primary"):
    client = get_client()
    if not paragraph.strip():
        st.warning("Type or paste a paragraph first.")
    elif client is None:
        st.error("Add your Gemini API key in the sidebar or in a .env file.")
    else:
        try:
            with st.spinner("Checking your paragraph..."):
                result = check_grammar(client, paragraph)
        except json.JSONDecodeError:
            st.error("The model's reply wasn't valid JSON. Click the button again.")
            st.stop()
        except Exception as e:
            st.error(f"Couldn't reach the model: {e}")
            st.stop()

        errors = result["errors"]
        st.session_state.mistake_counts.update(e.get("type", "other") for e in errors)

        st.subheader("Changes")
        st.markdown(
            f'<div class="gt-box">{highlight_changes(paragraph, result["corrected_text"])}</div>',
            unsafe_allow_html=True,
        )

        st.subheader("Corrected paragraph")
        st.code(result["corrected_text"], language=None, wrap_lines=True)

        if errors:
            st.subheader(f"Mistakes found: {len(errors)}")
            st.table([
                {"Error": e.get("error", ""), "Correction": e.get("correction", ""),
                 "Type": e.get("type", ""), "Rule": e.get("rule", "")}
                for e in errors
            ])
        else:
            st.success("No mistakes found. Nicely written!")

        if result["feedback"]:
            st.info(result["feedback"])

        with st.expander("Raw JSON from the model"):
            st.json(result)
