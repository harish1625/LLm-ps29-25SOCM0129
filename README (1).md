# Language Grammar Tutor

**Problem statement:** Learners make repeated grammar mistakes. This app takes a paragraph, returns the corrected text, highlights every change, and lists each mistake as (error, correction, rule) in JSON. It also tallies mistake types across checks so learners can see which errors they repeat.

**Tools:** Python, Streamlit, Google Gemini 2.5 Flash (via the `google-genai` SDK), python-dotenv.

## How to run

```bash
pip install -r requirements.txt
```

Create a `.env` file (copy `.env.example`) and add your free key from https://aistudio.google.com:

```
GEMINI_API_KEY=your_key_here
```

Then start the app:

```bash
streamlit run app.py
```

## How it works

1. The user pastes a paragraph (or picks a sample).
2. The app sends it to Gemini with a system prompt that asks for JSON only: `corrected_text`, a list of `errors` (error, correction, rule, type), and one line of `feedback`.
3. The JSON is parsed; a word-level diff highlights removed words in red and added words in green.
4. Errors are shown in a table, and their types are added to a running "repeated mistakes" chart in the sidebar.

## Screenshots

_Add 1–2 screenshots here._
