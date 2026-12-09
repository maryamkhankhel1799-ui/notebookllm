"""Groq AI helpers: notes, quiz, video script and PDF chat."""
import json
import os
import re

MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")


def get_client(api_key):
    if not api_key or not api_key.strip():
        raise ValueError("Please enter your Groq API key in the sidebar.")
    from groq import Groq  # imported here so the rest of the app loads without it

    return Groq(api_key=api_key.strip())


def _ask(client, system, user, temperature=0.3, max_tokens=1500, json_mode=False):
    extra = {"response_format": {"type": "json_object"}} if json_mode else {}
    response = client.chat.completions.create(
        model=MODEL, temperature=temperature, max_tokens=max_tokens,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        **extra,
    )
    return response.choices[0].message.content.strip()


def parse_json(text):
    """Find and load the first JSON object in the model's reply."""
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError("The AI reply was not in the expected format. Please try again.")
    return json.loads(match.group(0))


def short_notes(client, text, length):
    system = "You write clear, accurate study notes using only the document provided."
    user = (f"Make {length} notes from this document in Markdown. Use a title, short headings, "
            "bullet points, and finish with a 'Key terms' list. Do not invent facts.\n\n"
            f"DOCUMENT:\n{text}")
    return _ask(client, system, user, max_tokens=1500)


def make_quiz(client, text, count, difficulty):
    system = "You write fair multiple-choice quizzes from a document. Reply with JSON only."
    user = (f"Create {count} {difficulty} multiple-choice questions from this document. "
            'Return JSON: {"questions":[{"question":"...","options":["A","B","C","D"],'
            '"answer_index":0,"explanation":"one short sentence"}]}. '
            "Each question has exactly 4 options and answer_index is 0-3.\n\n"
            f"DOCUMENT:\n{text}")
    data = parse_json(_ask(client, system, user, temperature=0.4, max_tokens=2500, json_mode=True))
    quiz = []
    for q in data.get("questions", []):
        options = q.get("options", [])
        index = q.get("answer_index")
        if q.get("question") and len(options) == 4 and isinstance(index, int) and 0 <= index < 4:
            quiz.append({"question": q["question"], "options": [str(o) for o in options],
                         "answer_index": index, "explanation": q.get("explanation", "")})
    if not quiz:
        raise ValueError("Could not build a quiz. Please try again.")
    return quiz


def make_video_script(client, text, slides):
    system = "You turn documents into short narrated slide videos. Reply with JSON only."
    user = (f"Create a video overview with exactly {slides} slides for this document. Return JSON: "
            '{"title":"...","slides":[{"title":"short title","bullets":["3 to 4 short bullets"],'
            '"narration":"2 or 3 friendly spoken sentences"}]}. Slide 1 introduces the topic and the '
            "last slide gives a conclusion. Write in English and use only facts from the document.\n\n"
            f"DOCUMENT:\n{text}")
    data = parse_json(_ask(client, system, user, temperature=0.5, max_tokens=2500, json_mode=True))
    slides_ok = [s for s in data.get("slides", []) if s.get("title") and s.get("narration")]
    if not slides_ok:
        raise ValueError("Could not build the video script. Please try again.")
    for s in slides_ok:
        s["bullets"] = [str(b) for b in s.get("bullets", [])][:4]
    return {"title": data.get("title", "Video Overview"), "slides": slides_ok}


def answer_question(client, question, passages):
    """Answer from the best-matching passages and cite page numbers."""
    context = "\n\n".join(f"[Page {page}] {chunk}" for page, chunk in passages)
    system = ("You answer questions using ONLY the excerpts provided. Cite pages like (p. 3). "
              "If the answer is not in the excerpts, say you could not find it in the document.")
    return _ask(client, system, f"EXCERPTS:\n{context}\n\nQUESTION: {question}", max_tokens=700)
