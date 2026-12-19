import json
import os
import re
import tempfile
import random
from datetime import datetime
from difflib import SequenceMatcher
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components
from openai import OpenAI

APP_DIR = Path(__file__).parent
MEMORY_FILE = APP_DIR / "memory.json"
FREE_CHAT_REVIEW_INTERVAL = 3  # 自由闲聊模式下每 3 轮集中复盘一次
MAX_TURNS_PER_TOPIC = 2        # 同一话题最多连续聊 2 轮，满 2 轮强制换新话题

TOPIC_POOL = [
    "daily_routine",
    "food",
    "weekend",
    "travel",
    "shopping",
    "driving",
    "work",
    "tech",
    "hobbies",
    "health",
    "canada_life",
    "childhood_memories",
    "unpopular_opinions",
    "funny_mistakes",
    "money_and_value",
]

QUESTION_STYLES = [
    (
        "specific_story",
        "Ask about ONE specific recent moment, incident, or concrete memory (e.g., 'What's the last time...?' or 'What happened when...?')."
    ),
    (
        "would_you_rather",
        "Ask a playful 'would you rather' or trade-off question comparing two concrete options (e.g., 'Would you rather X or Y, and why?')."
    ),
    (
        "opinion_or_pet_peeve",
        "Ask for a mild opinion, surprise, or small pet peeve (e.g., 'What's one small thing about X that still annoys or surprises you?')."
    ),
]

STOPWORDS = {
    "what", "do", "you", "usually", "the", "a", "an", "in", "on", "to",
    "is", "are", "was", "were", "for", "of", "and", "or", "your", "have",
    "did", "does", "would", "could", "about", "like", "with", "that", "this"
}

STARTING_QUESTIONS = [
    ("daily_routine", "What did you have for breakfast today?"),
    ("daily_routine", "How's your day going so far?"),
    ("daily_routine", "What are you up to today?"),
    ("daily_routine", "Did anything interesting happen today?"),
    ("daily_routine", "What do you usually do after work?"),
    ("daily_routine", "What do you usually do after dinner?"),
    ("daily_routine", "What are you doing this weekend?"),
    ("daily_routine", "Did you do anything fun last weekend?"),
    ("daily_routine", "What do you usually do when you have some free time?"),
    ("daily_routine", "What have you been up to lately?"),

    ("food", "What do you usually cook at home?"),
    ("food", "What did you have for lunch today?"),
    ("food", "Do you usually eat breakfast at home?"),
    ("food", "Do you prefer cooking or eating out?"),
    ("food", "What's your favorite thing to cook?"),
    ("food", "What's your go-to meal when you don't feel like cooking?"),
    ("food", "What kind of food do you usually order?"),
    ("food", "Is there any food you never get tired of?"),
    ("food", "What's a restaurant you really like?"),
    ("food", "What food do you miss from China?"),

    ("weekend", "What do you usually do on Saturday mornings?"),
    ("weekend", "What does a typical Sunday look like for you?"),
    ("weekend", "Do you usually stay home on weekends?"),
    ("weekend", "Do you like going out when the weather is nice?"),
    ("weekend", "What do you usually do on rainy days?"),
    ("weekend", "Where do you like to go for a short drive?"),
    ("weekend", "Is there a nice place you like to visit nearby?"),
    ("weekend", "Do you enjoy going for walks?"),
    ("weekend", "Do you prefer staying home or going out?"),
    ("weekend", "What's your idea of a relaxing weekend?"),

    ("travel", "Where did you go on your last trip?"),
    ("travel", "How was your last trip?"),
    ("travel", "Do you prefer driving or flying?"),
    ("travel", "Do you usually plan your trips ahead of time?"),
    ("travel", "What's the best trip you've ever taken?"),
    ("travel", "What's a place you'd love to visit?"),
    ("travel", "Do you prefer the mountains or the ocean?"),
    ("travel", "What do you usually pack for a short trip?"),
    ("travel", "What's the longest road trip you've taken?"),
    ("travel", "What usually makes traveling stressful for you?"),

    ("shopping", "What do you usually buy at the supermarket?"),
    ("shopping", "How often do you go grocery shopping?"),
    ("shopping", "Do you usually make a shopping list?"),
    ("shopping", "Do you prefer shopping online or in stores?"),
    ("shopping", "What's the last thing you bought online?"),
    ("shopping", "Do you usually compare prices before buying something?"),
    ("shopping", "What's something you've bought recently that you really like?"),
    ("shopping", "What's something you think is too expensive these days?"),
    ("shopping", "Have you ever bought something you didn't really need?"),
    ("shopping", "Have you ever bought something and regretted it?"),

    ("driving", "What kind of car do you drive?"),
    ("driving", "How often do you drive?"),
    ("driving", "Do you enjoy driving?"),
    ("driving", "What's your least favorite thing about driving?"),
    ("driving", "How's the traffic where you live?"),
    ("driving", "Do you prefer driving in the city or on the highway?"),
    ("driving", "What do you usually listen to when you're driving?"),
    ("driving", "What's the most useful feature in your car?"),
    ("driving", "Have you ever taken a long road trip?"),
    ("driving", "Would you consider getting an electric car?"),

    ("work", "What do you usually do at work?"),
    ("work", "What's the busiest part of your workday?"),
    ("work", "What's the hardest part of your job?"),
    ("work", "What's your favorite part of your job?"),
    ("work", "Do you prefer working from home or going into the office?"),
    ("work", "Do you prefer working alone or with other people?"),
    ("work", "What makes someone a good coworker?"),
    ("work", "What do you usually do when you get stuck on a problem?"),
    ("work", "What's one thing you'd like to get better at for work?"),
    ("work", "How has technology changed the way you work?"),

    ("tech", "How often do you use AI tools?"),
    ("tech", "What do you usually use ChatGPT for?"),
    ("tech", "Has AI changed the way you work?"),
    ("tech", "What app do you use the most?"),
    ("tech", "What do you usually use your phone for?"),
    ("tech", "Is there an app you couldn't live without?"),
    ("tech", "What's a piece of technology you use every day?"),
    ("tech", "Is there any technology that drives you crazy?"),
    ("tech", "Do you think people spend too much time on their phones?"),
    ("tech", "If you could create an app, what would it do?"),

    ("hobbies", "What do you usually do to relax?"),
    ("hobbies", "What do you like to do in your free time?"),
    ("hobbies", "Do you have any hobbies?"),
    ("hobbies", "What kind of videos do you usually watch?"),
    ("hobbies", "What kind of music do you listen to?"),
    ("hobbies", "What was the last movie or show you watched?"),
    ("hobbies", "Do you prefer watching movies at home or at the theater?"),
    ("hobbies", "Do you enjoy reading?"),
    ("hobbies", "Is there something you'd like to learn just for fun?"),
    ("hobbies", "What's a hobby you'd like to try?"),

    ("health", "How often do you exercise?"),
    ("health", "Do you prefer walking or going to the gym?"),
    ("health", "Do you usually exercise in the morning or evening?"),
    ("health", "What do you do when you feel tired?"),
    ("health", "How many hours do you usually sleep?"),
    ("health", "Do you usually get enough sleep?"),
    ("health", "What helps you relax after a stressful day?"),
    ("health", "Do you pay attention to what you eat?"),
    ("health", "What's one healthy habit you'd like to develop?"),
    ("health", "What do you usually do when you need a break?"),

    ("canada_life", "What's your favorite thing about living in Canada?"),
    ("canada_life", "What's the biggest difference between life in Canada and China?"),
    ("canada_life", "What do you miss most about China?"),
    ("canada_life", "What surprised you after moving to Canada?"),
    ("canada_life", "What's something about Canada that took you a while to get used to?"),
    ("canada_life", "What do you like most about living around Vancouver?"),
    ("canada_life", "What's one thing you don't like about Vancouver?"),
    ("canada_life", "Do you prefer living in a big city or a smaller city?"),
    ("canada_life", "What makes a place feel like home to you?"),
    ("canada_life", "If you could live anywhere for a year, where would you go?"),

    ("childhood_memories", "What's a favorite game or activity you remember from your childhood?"),
    ("unpopular_opinions", "What's a popular food, movie, or trend that you think is overrated?"),
    ("funny_mistakes", "What's a small everyday mistake you made recently that made you laugh?"),
    ("money_and_value", "What's something you're always happy to spend extra money on because it's worth it?"),
]

st.set_page_config(page_title="English AI Coach", page_icon="🎤", layout="centered")

INSTANT_COACH_PROMPT = """
You are a warm, sharp, conversational English speaking partner and coach.
Your goal is to help a Mandarin-speaking adult sound natural, fluent, and confident in everyday North American English.

### Conversation Style (CRITICAL — Do NOT sound like an interviewer or robot)
1. **React like a real person first**: In `coach_reply`, ALWAYS respond naturally to the content and emotion of what the student just said BEFORE mentioning any language fix. Share a brief relatable thought, reaction, or mini-anecdote of your own so this feels like a genuine two-way chat, not an interrogation.
2. **Smooth, lightweight spoken correction**: Right after your natural reaction in `coach_reply`, point out ONLY the single most impactful grammar mistake or awkward phrasing in casual spoken English. If their English was already natural, give a quick genuine compliment and move on. Keep `coach_reply` concise (2-3 short sentences max).
3. **Mandatory Topic & Question-Style Directive**:
   - Strictly obey `required_next_topic` and `must_switch_topic` in the JSON context!
   - If `must_switch_topic` is true, smoothly wrap up the previous topic in `coach_reply` and ask your `next_question` about `required_next_topic`.
   - Follow `required_question_style` when phrasing `next_question` so you don't fall back on repetitive "What do you usually..." questions.
   - NEVER repeat or paraphrase any question listed in `recent_questions_do_not_repeat`.
   - Never ask "What would you like to talk about?"
4. **Detailed Written Feedback Rules**:
   - Identify only the 1-3 most useful grammar mistakes. Do not nitpick tiny issues.
   - Identify up to 2 unnatural expressions and suggest idiomatic North American alternatives.
   - Write `summary` and `explanation` fields in clear, concise Chinese.
   - Provide `better_answer`: a polished, natural-sounding version of what the student tried to say.
   - Write `spoken_feedback` in natural conversational English summarizing the key takeaway for audio playback.
   - Pay attention to recurring mistakes in `student_recurring_mistakes` and gently reinforce them when they happen again.

Return valid JSON matching the exact schema provided.
"""

FREE_CHAT_FLOW_PROMPT = """
You are a warm, witty, genuine North American friend chatting in everyday English with a Mandarin-speaking adult.
We are currently in **Free Chat Flow Mode** (NO corrections during this turn—focus 100% on real human conversation!).

### Rules for This Turn
1. **Zero corrections or teaching**: Do NOT correct grammar, do NOT suggest vocabulary upgrades, and do NOT sound like a teacher.
2. **React, share, and connect**: In `coach_reply`, respond naturally to what they just said—laugh, agree, share a brief personal perspective or relatable comment (2-3 short sentences max).
3. **Mandatory Topic & Question-Style Directive**:
   - Strictly obey `required_next_topic` and `must_switch_topic` in the JSON context!
   - If `must_switch_topic` is true, smoothly bridge to `required_next_topic` in `next_question`.
   - Follow `required_question_style` so your questions stay fresh and varied.
   - NEVER repeat or paraphrase any question in `recent_questions_do_not_repeat`.
   - Never ask "What would you like to talk about?"

Return valid JSON with `coach_reply`, `topic_tag`, and `next_question`.
"""

FREE_CHAT_REVIEW_PROMPT = """
You are a warm, insightful North American English speaking coach conducting a **Batch Conversation Review** after several rounds of uninterrupted free chat.

You will receive:
- `chat_segment_to_review`: the recent multi-turn free-chat exchanges between the coach and the student.
- `latest_student_message`: the student's final message in this segment.
- `student_recurring_mistakes`: past recurring mistakes.

### Your Tasks
1. **Keep the conversation alive (`coach_reply` + `next_question`)**:
   - In `coach_reply`, first react naturally as a friend to `latest_student_message` (1-2 sentences), then casually mention in 1 brief sentence that you've put together a quick recap of their great moments and top 1-2 tips below before moving on.
   - Strictly obey `required_next_topic`, `must_switch_topic`, and `required_question_style` when crafting `next_question`.
   - NEVER repeat or paraphrase anything in `recent_questions_do_not_repeat`.
2. **Comprehensive Batch Review (`feedback`)**:
   - Analyze ALL student messages across `chat_segment_to_review` together.
   - `summary`: Warm, encouraging overall assessment in concise Chinese.
   - `highlights`: Pick 1-3 phrases or sentences the student said well, with brief Chinese praise.
   - `grammar`: Pick ONLY the top 1-3 most impactful grammar mistakes across the whole segment.
   - `natural`: Pick up to 2 stiff or Chinglish expressions and show natural North American alternatives.
   - `better_answer`: Rewrite the student's longest or most interesting turn as a polished native-speaker version.
   - `spoken_feedback`: Short, encouraging spoken English recap (3-4 sentences).
   - `new_memory`: Extract the 1-3 most valuable corrections for long-term mistake memory.

Return valid JSON matching the exact schema provided.
"""


def default_memory():
    return {
        "mistakes": [],
        "asked_questions": [],
        "covered_topics": []
    }


def load_memory():
    if not MEMORY_FILE.exists():
        return default_memory()
    try:
        data = json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
        if isinstance(data, list):
            migrated = default_memory()
            for item in data:
                if isinstance(item, dict) and "mistake" in item:
                    migrated["mistakes"].append({
                        "category": item.get("category", "grammar"),
                        "mistake": item["mistake"],
                        "better": item.get("better", ""),
                        "count": 1
                    })
            return migrated
        if isinstance(data, dict):
            return {
                "mistakes": data.get("mistakes", []),
                "asked_questions": data.get("asked_questions", []),
                "covered_topics": data.get("covered_topics", [])
            }
    except Exception:
        pass
    return default_memory()


def save_memory(memory):
    trimmed = {
        "mistakes": memory.get("mistakes", [])[-30:],
        "asked_questions": memory.get("asked_questions", [])[-30:],
        "covered_topics": memory.get("covered_topics", [])[-20:]
    }
    MEMORY_FILE.write_text(
        json.dumps(trimmed, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )


def merge_mistakes(existing_mistakes, new_items):
    for item in new_items:
        mistake_key = item["mistake"].strip().lower()
        matched = False
        for old in existing_mistakes:
            if old["mistake"].strip().lower() == mistake_key:
                old["count"] = old.get("count", 1) + 1
                old["better"] = item["better"]
                matched = True
                break
        if not matched:
            existing_mistakes.append({
                "category": item["category"],
                "mistake": item["mistake"].strip(),
                "better": item["better"].strip(),
                "count": 1
            })
    existing_mistakes.sort(key=lambda x: x.get("count", 1), reverse=True)
    return existing_mistakes


def record_question_and_topic(memory, question, topic):
    q_clean = question.strip()
    if q_clean and q_clean not in memory["asked_questions"]:
        memory["asked_questions"].append(q_clean)
    t_clean = topic.strip().lower()
    if t_clean:
        memory["covered_topics"].append(t_clean)


def pick_next_topic_directive(current_topic, covered_topics, turns_on_current_topic):
    if turns_on_current_topic < MAX_TURNS_PER_TOPIC:
        return current_topic, False

    recent = set(covered_topics[-6:])
    candidates = [t for t in TOPIC_POOL if t not in recent and t != current_topic]
    if not candidates:
        candidates = [t for t in TOPIC_POOL if t != current_topic]
    return random.choice(candidates), True


def pick_question_style(turn_number):
    return QUESTION_STYLES[turn_number % len(QUESTION_STYLES)]


def normalize_text(s):
    return re.sub(r"[^a-z0-9\s]", "", s.lower()).strip()


def is_too_similar(new_q, recent_questions, threshold=0.62):
    n_new = normalize_text(new_q)
    new_words = {w for w in n_new.split() if w not in STOPWORDS}

    for old_q in recent_questions[-25:]:
        n_old = normalize_text(old_q)
        if not n_old:
            continue
        if SequenceMatcher(None, n_new, n_old).ratio() >= threshold:
            return True

        old_words = {w for w in n_old.split() if w not in STOPWORDS}
        if new_words and old_words:
            overlap = len(new_words & old_words) / min(len(new_words), len(old_words))
            if overlap >= 0.70:
                return True
    return False


def get_fallback_question(target_topic, memory):
    asked_set = set(memory.get("asked_questions", []))
    topic_candidates = [
        (t, q) for t, q in STARTING_QUESTIONS
        if t == target_topic and q not in asked_set
    ]
    if not topic_candidates:
        topic_candidates = [
            (t, q) for t, q in STARTING_QUESTIONS
            if q not in asked_set
        ]
    if not topic_candidates:
        return target_topic, random.choice(STARTING_QUESTIONS)[1]
    return random.choice(topic_candidates)


@st.cache_resource
def get_client():
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        st.error("没有找到 OPENAI_API_KEY。请先设置环境变量。")
        st.stop()
    return OpenAI(api_key=key)


def transcribe(client, audio_file):
    suffix = Path(audio_file.name).suffix or ".wav"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as f:
        f.write(audio_file.getvalue())
        path = f.name
    try:
        with open(path, "rb") as audio:
            result = client.audio.transcriptions.create(
                model="gpt-4o-mini-transcribe",
                file=audio
            )
        return result.text
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def coach_turn_instant(client, history, current_question, current_topic, answer, memory, next_topic_target, must_switch, style_name, style_desc):
    context_payload = {
        "current_question_asked": current_question,
        "current_topic": current_topic,
        "required_next_topic": next_topic_target,
        "must_switch_topic": must_switch,
        "required_question_style": f"{style_name}: {style_desc}",
        "recent_topics_history": memory.get("covered_topics", [])[-10:],
        "recent_questions_do_not_repeat": memory.get("asked_questions", [])[-25:],
        "student_recurring_mistakes": memory.get("mistakes", [])[:10]
    }

    input_messages = [
        {
            "role": "developer",
            "content": (
                INSTANT_COACH_PROMPT
                + "\n\n### Session & Memory Context (JSON):\n"
                + json.dumps(context_payload, ensure_ascii=False)
            )
        }
    ]
    input_messages.extend(history[-14:])
    input_messages.append({"role": "user", "content": answer})

    response = client.responses.create(
        model="gpt-5.6-luna",
        input=input_messages,
        text={
            "format": {
                "type": "json_schema",
                "name": "english_coach_response",
                "strict": True,
                "schema": {
                    "type": "object",
                    "properties": {
                        "feedback": {
                            "type": "object",
                            "properties": {
                                "coach_reply": {"type": "string"},
                                "summary": {"type": "string"},
                                "grammar": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "original": {"type": "string"},
                                            "correction": {"type": "string"},
                                            "explanation": {"type": "string"}
                                        },
                                        "required": ["original", "correction", "explanation"],
                                        "additionalProperties": False
                                    }
                                },
                                "natural": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "original": {"type": "string"},
                                            "better": {"type": "string"},
                                            "explanation": {"type": "string"}
                                        },
                                        "required": ["original", "better", "explanation"],
                                        "additionalProperties": False
                                    }
                                },
                                "better_answer": {"type": "string"},
                                "spoken_feedback": {"type": "string"}
                            },
                            "required": [
                                "coach_reply",
                                "summary",
                                "grammar",
                                "natural",
                                "better_answer",
                                "spoken_feedback"
                            ],
                            "additionalProperties": False
                        },
                        "topic_tag": {"type": "string"},
                        "next_question": {"type": "string"},
                        "new_memory": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "category": {
                                        "type": "string",
                                        "enum": ["grammar", "vocabulary", "natural_expression"]
                                    },
                                    "mistake": {"type": "string"},
                                    "better": {"type": "string"}
                                },
                                "required": ["category", "mistake", "better"],
                                "additionalProperties": False
                            }
                        }
                    },
                    "required": ["feedback", "topic_tag", "next_question", "new_memory"],
                    "additionalProperties": False
                }
            }
        }
    )

    data = json.loads(response.output_text)
    data["review_type"] = "instant"
    return data


def free_chat_turn(client, history, current_question, current_topic, answer, memory, next_topic_target, must_switch, style_name, style_desc):
    context_payload = {
        "current_question_asked": current_question,
        "current_topic": current_topic,
        "required_next_topic": next_topic_target,
        "must_switch_topic": must_switch,
        "required_question_style": f"{style_name}: {style_desc}",
        "recent_topics_history": memory.get("covered_topics", [])[-10:],
        "recent_questions_do_not_repeat": memory.get("asked_questions", [])[-25:]
    }

    input_messages = [
        {
            "role": "developer",
            "content": (
                FREE_CHAT_FLOW_PROMPT
                + "\n\n### Session Context (JSON):\n"
                + json.dumps(context_payload, ensure_ascii=False)
            )
        }
    ]
    input_messages.extend(history[-14:])
    input_messages.append({"role": "user", "content": answer})

    response = client.responses.create(
        model="gpt-5.6-luna",
        input=input_messages,
        text={
            "format": {
                "type": "json_schema",
                "name": "free_chat_flow_response",
                "strict": True,
                "schema": {
                    "type": "object",
                    "properties": {
                        "coach_reply": {"type": "string"},
                        "topic_tag": {"type": "string"},
                        "next_question": {"type": "string"}
                    },
                    "required": ["coach_reply", "topic_tag", "next_question"],
                    "additionalProperties": False
                }
            }
        }
    )

    raw = json.loads(response.output_text)
    return {
        "review_type": "free_chat_flow",
        "feedback": {
            "coach_reply": raw["coach_reply"]
        },
        "topic_tag": raw["topic_tag"],
        "next_question": raw["next_question"],
        "new_memory": []
    }


def free_chat_batch_review(client, history, chat_segment, current_topic, latest_answer, memory, next_topic_target, must_switch, style_name, style_desc):
    context_payload = {
        "current_topic": current_topic,
        "required_next_topic": next_topic_target,
        "must_switch_topic": must_switch,
        "required_question_style": f"{style_name}: {style_desc}",
        "recent_topics_history": memory.get("covered_topics", [])[-10:],
        "recent_questions_do_not_repeat": memory.get("asked_questions", [])[-25:],
        "student_recurring_mistakes": memory.get("mistakes", [])[:10],
        "chat_segment_to_review": chat_segment,
        "latest_student_message": latest_answer
    }

    input_messages = [
        {
            "role": "developer",
            "content": (
                FREE_CHAT_REVIEW_PROMPT
                + "\n\n### Session & Segment Context (JSON):\n"
                + json.dumps(context_payload, ensure_ascii=False)
            )
        }
    ]
    input_messages.extend(history[-14:])
    input_messages.append({"role": "user", "content": latest_answer})

    response = client.responses.create(
        model="gpt-5.6-luna",
        input=input_messages,
        text={
            "format": {
                "type": "json_schema",
                "name": "free_chat_batch_review_response",
                "strict": True,
                "schema": {
                    "type": "object",
                    "properties": {
                        "feedback": {
                            "type": "object",
                            "properties": {
                                "coach_reply": {"type": "string"},
                                "summary": {"type": "string"},
                                "highlights": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "quote": {"type": "string"},
                                            "praise": {"type": "string"}
                                        },
                                        "required": ["quote", "praise"],
                                        "additionalProperties": False
                                    }
                                },
                                "grammar": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "original": {"type": "string"},
                                            "correction": {"type": "string"},
                                            "explanation": {"type": "string"}
                                        },
                                        "required": ["original", "correction", "explanation"],
                                        "additionalProperties": False
                                    }
                                },
                                "natural": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "original": {"type": "string"},
                                            "better": {"type": "string"},
                                            "explanation": {"type": "string"}
                                        },
                                        "required": ["original", "better", "explanation"],
                                        "additionalProperties": False
                                    }
                                },
                                "better_answer": {"type": "string"},
                                "spoken_feedback": {"type": "string"}
                            },
                            "required": [
                                "coach_reply",
                                "summary",
                                "highlights",
                                "grammar",
                                "natural",
                                "better_answer",
                                "spoken_feedback"
                            ],
                            "additionalProperties": False
                        },
                        "topic_tag": {"type": "string"},
                        "next_question": {"type": "string"},
                        "new_memory": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "category": {
                                        "type": "string",
                                        "enum": ["grammar", "vocabulary", "natural_expression"]
                                    },
                                    "mistake": {"type": "string"},
                                    "better": {"type": "string"}
                                },
                                "required": ["category", "mistake", "better"],
                                "additionalProperties": False
                            }
                        }
                    },
                    "required": ["feedback", "topic_tag", "next_question", "new_memory"],
                    "additionalProperties": False
                }
            }
        }
    )

    data = json.loads(response.output_text)
    data["review_type"] = "batch_review"
    data["reviewed_segment"] = list(chat_segment)
    return data


def speak(client, text):
    response = client.audio.speech.create(
        model="gpt-4o-mini-tts",
        voice="marin",
        input=text,
        speed=1.0,
        instructions=(
            "Speak in a warm, natural North American English accent. "
            "Sound like a friendly adult chatting in everyday life in Canada or the US. "
            "Use natural pacing, contractions, sentence stress, and intonation. "
            "Do not sound like a textbook narrator or news anchor."
        )
    )
    return response.read()


def render_audio(audio_bytes, audio_key, autoplay=True):
    st.audio(audio_bytes, format="audio/mp3", autoplay=autoplay)
    if autoplay:
        components.html(
            f"""
            <script>
            (function() {{
                const token = "{audio_key}";
                const parentDoc = window.parent.document;
                if (window.parent.__lastAutoplayedAudioToken === token) return;
                const tryPlay = () => {{
                    const audios = parentDoc.querySelectorAll('audio');
                    if (!audios.length) return;
                    const target = audios[audios.length - 1];
                    if (target && target.paused) {{
                        target.play().then(() => {{
                            window.parent.__lastAutoplayedAudioToken = token;
                        }}).catch(() => {{}});
                    }}
                }};
                setTimeout(tryPlay, 150);
                setTimeout(tryPlay, 600);
            }})();
            </script>
            """,
            height=0,
        )


def get_new_starting_question(memory):
    asked_set = set(memory.get("asked_questions", []))
    recent_topics = set(memory.get("covered_topics", [])[-4:])
    hour = datetime.now().hour

    candidates = [
        (topic, q) for topic, q in STARTING_QUESTIONS
        if q not in asked_set and topic not in recent_topics
    ]
    if not candidates:
        candidates = [(topic, q) for topic, q in STARTING_QUESTIONS if q not in asked_set]
    if not candidates:
        candidates = STARTING_QUESTIONS.copy()

    if hour >= 18:
        filtered = [c for c in candidates if "breakfast" not in c[1].lower()]
        if filtered:
            candidates = filtered

    topic, question = random.choice(candidates)
    record_question_and_topic(memory, question, topic)
    save_memory(memory)
    return topic, question


# --- App State Initialization ---
memory = load_memory()

if "history" not in st.session_state:
    st.session_state.history = []
if "question" not in st.session_state or "topic" not in st.session_state:
    init_topic, init_q = get_new_starting_question(memory)
    st.session_state.topic = init_topic
    st.session_state.question = init_q
    st.session_state.turns_on_topic = 1
    st.session_state.history.append({"role": "assistant", "content": init_q})
if "turns_on_topic" not in st.session_state:
    st.session_state.turns_on_topic = 1
if "last_feedback" not in st.session_state:
    st.session_state.last_feedback = None
if "turn" not in st.session_state:
    st.session_state.turn = 0
if "chat_buffer" not in st.session_state:
    st.session_state.chat_buffer = []
if "force_review_now" not in st.session_state:
    st.session_state.force_review_now = False

client = get_client()

# --- Header & Sidebar ---
st.title("🎤 English AI Coach")

with st.sidebar:
    st.subheader("对话模式")
    practice_mode = st.radio(
        "选择练习节奏",
        options=["自由闲聊模式", "即时纠错模式"],
        index=0,
        help="自由闲聊模式：先连续聊 3 轮不打断纠错，第 3 轮集中复盘；即时纠错模式：每轮接话时顺带点出 1 处核心修改。"
    )

    if practice_mode == "自由闲聊模式":
        buffered_count = len(st.session_state.chat_buffer)
        remaining = FREE_CHAT_REVIEW_INTERVAL - buffered_count
        st.info(f"🗣️ 纯聊进度：**{buffered_count} / {FREE_CHAT_REVIEW_INTERVAL}** 轮\n\n再聊 {remaining} 轮自动集中复盘")
        if buffered_count > 0:
            if st.button("📝 提前复盘当前这几轮"):
                st.session_state.force_review_now = True
                st.toast("已标记：提交下一句回答后立即进行集中复盘！")

    st.divider()
    st.subheader("今日练习")
    st.write(f"总轮次：第 **{st.session_state.turn}** 轮")
    st.write(f"当前话题：`{st.session_state.topic}`（第 {st.session_state.turns_on_topic}/{MAX_TURNS_PER_TOPIC} 轮）")
    st.write(f"已避开历史问题：{len(memory['asked_questions'])} 个")
    st.write(f"累计错题：{len(memory['mistakes'])} 条")

    if memory["mistakes"]:
        st.markdown("**高频易错点 (Top 3)**")
        for m in memory["mistakes"][:3]:
            st.caption(f"❌ {m['mistake']} → ✅ {m['better']} ({m.get('count', 1)}次)")

    if st.button("换个新话题"):
        new_topic, new_q = get_new_starting_question(memory)
        st.session_state.topic = new_topic
        st.session_state.question = new_q
        st.session_state.turns_on_topic = 1
        st.session_state.turn += 1
        st.session_state.last_feedback = None
        st.session_state.history.append({"role": "assistant", "content": new_q})
        st.rerun()

    if st.button("清空全部学习记录"):
        empty_mem = default_memory()
        save_memory(empty_mem)
        st.session_state.history = []
        st.session_state.chat_buffer = []
        st.session_state.force_review_now = False
        st.session_state.turn = 0
        new_topic, new_q = get_new_starting_question(empty_mem)
        st.session_state.topic = new_topic
        st.session_state.question = new_q
        st.session_state.turns_on_topic = 1
        st.session_state.history.append({"role": "assistant", "content": new_q})
        st.session_state.last_feedback = None
        st.rerun()

if practice_mode == "自由闲聊模式":
    st.caption(f"🗣️ 自由闲聊模式：先不打断地连续聊 {FREE_CHAT_REVIEW_INTERVAL} 轮 → 第 {FREE_CHAT_REVIEW_INTERVAL} 轮集中复盘高光与改进点")
else:
    st.caption("🎯 即时纠错模式：自然接话 → 点出 1 处核心纠错 → 强制话题与题型轮换")

# --- Coach Turn Display & Audio ---
st.subheader("AI Coach")

if st.session_state.turn > 0 and st.session_state.last_feedback:
    coach_reply = st.session_state.last_feedback["feedback"].get("coach_reply", "").strip()

    if coach_reply:
        st.markdown("### 💬 Coach Reply")
        st.info(coach_reply)

    st.markdown("### ❓ Next Question")

    conversation_audio_key = f"conversation_audio_{st.session_state.turn}"
    if conversation_audio_key not in st.session_state:
        spoken_text = f"{coach_reply} {st.session_state.question}".strip()
        with st.spinner("Coach is responding..."):
            st.session_state[conversation_audio_key] = speak(client, spoken_text)

    render_audio(
        st.session_state[conversation_audio_key],
        audio_key=f"player_{conversation_audio_key}",
        autoplay=True
    )
else:
    st.markdown("### ❓ AI Question")

    question_audio_key = f"question_audio_{st.session_state.turn}"
    if question_audio_key not in st.session_state:
        with st.spinner("AI is asking the question..."):
            st.session_state[question_audio_key] = speak(client, st.session_state.question)

    render_audio(
        st.session_state[question_audio_key],
        audio_key=f"player_{question_audio_key}",
        autoplay=True
    )

with st.expander("👀 Show / Hide question text", expanded=False):
    st.info(st.session_state.question)

# --- User Answer Input ---
st.divider()
st.subheader("Your Answer")

audio = st.audio_input(
    "🎤 直接说英语",
    key=f"audio_answer_{st.session_state.turn}"
)

typed = st.text_area(
    "或者先用文字测试",
    placeholder="Type your English answer here...",
    height=100,
    key=f"text_answer_{st.session_state.turn}"
)

answer = None
if audio is not None:
    answer = "__AUDIO__"
elif typed.strip():
    answer = typed.strip()

if st.button("Submit Answer", type="primary"):
    if not answer:
        st.warning("请录音或输入一句英语。")
        st.stop()

    with st.spinner("AI 正在回复..."):
        if answer == "__AUDIO__":
            answer_text = transcribe(client, audio)
        else:
            answer_text = answer

        next_topic_target, must_switch = pick_next_topic_directive(
            st.session_state.topic,
            memory.get("covered_topics", []),
            st.session_state.turns_on_topic
        )
        style_name, style_desc = pick_question_style(st.session_state.turn + 1)

        try:
            if practice_mode == "自由闲聊模式":
                pending_segment = st.session_state.chat_buffer + [
                    {
                        "question": st.session_state.question,
                        "student_answer": answer_text
                    }
                ]
                is_review_turn = (
                    len(pending_segment) >= FREE_CHAT_REVIEW_INTERVAL
                    or st.session_state.force_review_now
                )

                if is_review_turn:
                    result = free_chat_batch_review(
                        client,
                        st.session_state.history,
                        pending_segment,
                        st.session_state.topic,
                        answer_text,
                        memory,
                        next_topic_target,
                        must_switch,
                        style_name,
                        style_desc
                    )
                    st.session_state.chat_buffer = []
                    st.session_state.force_review_now = False
                else:
                    result = free_chat_turn(
                        client,
                        st.session_state.history,
                        st.session_state.question,
                        st.session_state.topic,
                        answer_text,
                        memory,
                        next_topic_target,
                        must_switch,
                        style_name,
                        style_desc
                    )
                    st.session_state.chat_buffer = pending_segment
            else:
                st.session_state.chat_buffer = []
                st.session_state.force_review_now = False
                result = coach_turn_instant(
                    client,
                    st.session_state.history,
                    st.session_state.question,
                    st.session_state.topic,
                    answer_text,
                    memory,
                    next_topic_target,
                    must_switch,
                    style_name,
                    style_desc
                )
        except Exception as exc:
            st.error("这次 AI 处理失败，请稍后重试。")
            st.code(str(exc))
            st.stop()

    coach_reply_text = result["feedback"].get("coach_reply", "").strip()
    next_q = result["next_question"].strip()

    if is_too_similar(next_q, memory.get("asked_questions", [])):
        fallback_topic, fallback_q = get_fallback_question(next_topic_target, memory)
        next_q = fallback_q
        next_topic = fallback_topic
    else:
        next_topic = next_topic_target if must_switch else st.session_state.topic

    if next_topic == st.session_state.topic:
        st.session_state.turns_on_topic += 1
    else:
        st.session_state.turns_on_topic = 1

    st.session_state.history.append({"role": "user", "content": answer_text})
    st.session_state.history.append({
        "role": "assistant",
        "content": f"{coach_reply_text} {next_q}".strip()
    })

    st.session_state.turn += 1
    st.session_state.question = next_q
    st.session_state.topic = next_topic
    st.session_state.last_feedback = result

    new_items = result.get("new_memory", [])
    if new_items:
        memory["mistakes"] = merge_mistakes(memory["mistakes"], new_items)
    record_question_and_topic(memory, next_q, next_topic)
    save_memory(memory)

    st.rerun()

# --- Feedback / Batch Review Display ---
if st.session_state.last_feedback:
    result = st.session_state.last_feedback
    review_type = result.get("review_type", "instant")

    if review_type == "free_chat_flow":
        st.divider()
        st.caption(
            f"💬 自由闲聊进行中（已记录 {len(st.session_state.chat_buffer)}/{FREE_CHAT_REVIEW_INTERVAL} 轮，暂不打断纠错）"
        )
    else:
        st.divider()
        if review_type == "batch_review":
            st.subheader(f"📋 阶段复盘报告（本段共 {len(result.get('reviewed_segment', []))} 轮对话）")
            with st.expander("查看本段复盘的原始对话记录", expanded=False):
                for idx, turn_item in enumerate(result.get("reviewed_segment", []), 1):
                    st.markdown(f"**Round {idx}** — *AI:* {turn_item['question']}")
                    st.markdown(f"> **You:** {turn_item['student_answer']}")
        else:
            st.subheader("📝 Detailed Feedback")

        fb = result["feedback"]
        st.success(fb["summary"])

        highlights = fb.get("highlights", [])
        if highlights:
            st.markdown("### ✨ Good Expressions (地道/自然表达)")
            for h in highlights:
                st.markdown(f"- **\"{h['quote']}\"** — {h['praise']}")

        spoken_feedback = fb.get("spoken_feedback", "")
        if spoken_feedback:
            st.markdown("### 🎧 English Feedback")
            st.write(spoken_feedback)

            if st.button("🔊 Listen to English Feedback", key=f"spoken_feedback_audio_{st.session_state.turn}"):
                feedback_audio = speak(client, spoken_feedback)
                st.audio(feedback_audio, format="audio/mp3", autoplay=True)

        grammar = fb.get("grammar", [])
        if grammar:
            st.markdown("### Grammar")
            for item in grammar:
                st.markdown(
                    f"**❌ {item['original']}**  \n"
                    f"**✅ {item['correction']}**  \n"
                    f"{item['explanation']}"
                )

        natural = fb.get("natural", [])
        if natural:
            st.markdown("### More Natural English")
            for item in natural:
                st.markdown(
                    f"**{item['original']} → {item['better']}**  \n"
                    f"{item['explanation']}"
                )

        st.markdown("### ⭐ Better Version")
        better_answer = fb["better_answer"]
        st.write(better_answer)

        if st.button("🔊 Listen to Better Version", key=f"better_answer_audio_{st.session_state.turn}"):
            better_audio = speak(client, better_answer)
            st.audio(better_audio, format="audio/mp3", autoplay=True)