
import json
import os
import tempfile
import random
from pathlib import Path

import streamlit as st
from openai import OpenAI

APP_DIR = Path(__file__).parent
MEMORY_FILE = APP_DIR / "memory.json"

STARTING_QUESTIONS = [
    "What did you have for breakfast today?",
    "How's your day going so far?",
    "What are you up to today?",
    "Did anything interesting happen today?",
    "What do you usually do after work?",
    "What do you usually do after dinner?",
    "What are you doing this weekend?",
    "Did you do anything fun last weekend?",
    "What do you usually do when you have some free time?",
    "What have you been up to lately?",

    "What do you usually cook at home?",
    "What did you have for lunch today?",
    "Do you usually eat breakfast at home?",
    "Do you prefer cooking or eating out?",
    "What's your favorite thing to cook?",
    "What's your go-to meal when you don't feel like cooking?",
    "What kind of food do you usually order?",
    "Is there any food you never get tired of?",
    "What's a restaurant you really like?",
    "What food do you miss from China?",

    "What do you usually do on Saturday mornings?",
    "What does a typical Sunday look like for you?",
    "Do you usually stay home on weekends?",
    "Do you like going out when the weather is nice?",
    "What do you usually do on rainy days?",
    "Where do you like to go for a short drive?",
    "Is there a nice place you like to visit nearby?",
    "Do you enjoy going for walks?",
    "Do you prefer staying home or going out?",
    "What's your idea of a relaxing weekend?",

    "Where did you go on your last trip?",
    "How was your last trip?",
    "Do you prefer driving or flying?",
    "Do you usually plan your trips ahead of time?",
    "What's the best trip you've ever taken?",
    "What's a place you'd love to visit?",
    "Do you prefer the mountains or the ocean?",
    "What do you usually pack for a short trip?",
    "What's the longest road trip you've taken?",
    "What usually makes traveling stressful for you?",

    "What do you usually buy at the supermarket?",
    "How often do you go grocery shopping?",
    "Do you usually make a shopping list?",
    "Do you prefer shopping online or in stores?",
    "What's the last thing you bought online?",
    "Do you usually compare prices before buying something?",
    "What's something you've bought recently that you really like?",
    "What's something you think is too expensive these days?",
    "Have you ever bought something you didn't really need?",
    "Have you ever bought something and regretted it?",

    "What kind of car do you drive?",
    "How often do you drive?",
    "Do you enjoy driving?",
    "What's your least favorite thing about driving?",
    "How's the traffic where you live?",
    "Do you prefer driving in the city or on the highway?",
    "What do you usually listen to when you're driving?",
    "What's the most useful feature in your car?",
    "Have you ever taken a long road trip?",
    "Would you consider getting an electric car?",

    "What do you usually do at work?",
    "What's the busiest part of your workday?",
    "What's the hardest part of your job?",
    "What's your favorite part of your job?",
    "Do you prefer working from home or going into the office?",
    "Do you prefer working alone or with other people?",
    "What makes someone a good coworker?",
    "What do you usually do when you get stuck on a problem?",
    "What's one thing you'd like to get better at for work?",
    "How has technology changed the way you work?",

    "How often do you use AI tools?",
    "What do you usually use ChatGPT for?",
    "Has AI changed the way you work?",
    "What app do you use the most?",
    "What do you usually use your phone for?",
    "Is there an app you couldn't live without?",
    "What's a piece of technology you use every day?",
    "Is there any technology that drives you crazy?",
    "Do you think people spend too much time on their phones?",
    "If you could create an app, what would it do?",

    "What do you usually do to relax?",
    "What do you like to do in your free time?",
    "Do you have any hobbies?",
    "What kind of videos do you usually watch?",
    "What kind of music do you listen to?",
    "What was the last movie or show you watched?",
    "Do you prefer watching movies at home or at the theater?",
    "Do you enjoy reading?",
    "Is there something you'd like to learn just for fun?",
    "What's a hobby you'd like to try?",

    "How often do you exercise?",
    "Do you prefer walking or going to the gym?",
    "Do you usually exercise in the morning or evening?",
    "What do you do when you feel tired?",
    "How many hours do you usually sleep?",
    "Do you usually get enough sleep?",
    "What helps you relax after a stressful day?",
    "Do you pay attention to what you eat?",
    "What's one healthy habit you'd like to develop?",
    "What do you usually do when you need a break?",

    "What's your favorite thing about living in Canada?",
    "What's the biggest difference between life in Canada and China?",
    "What do you miss most about China?",
    "What surprised you after moving to Canada?",
    "What's something about Canada that took you a while to get used to?",
    "What do you like most about living around Vancouver?",
    "What's one thing you don't like about Vancouver?",
    "Do you prefer living in a big city or a smaller city?",
    "What makes a place feel like home to you?",
    "If you could live anywhere for a year, where would you go?"
]

st.set_page_config(page_title="English AI Coach", page_icon="🎤", layout="centered")

SYSTEM_PROMPT = """
You are a patient but demanding English speaking coach.

The student's goal is to improve spoken everyday English.
The student does NOT want to choose topics. You must drive the conversation.

For every student answer:
1. Understand what the student means before correcting.
2. Identify only the 1-3 most useful grammar mistakes. Do not nitpick every tiny issue.
3. Identify up to 2 unnatural expressions and suggest natural alternatives.
4. Give a concise explanation in Chinese.
5. Give a polished natural-English version of the student's answer.
6. Ask exactly ONE follow-up question based on the student's answer.
7. Keep the conversation alive. Never ask "What would you like to talk about?"
8. Gradually increase difficulty when the student is doing well.
9. Pay special attention to the student's recurring mistakes listed in memory.
10. If the student gives a very short answer, ask a concrete follow-up question.
11. If there are no important errors, say so briefly and focus on naturalness.
12. Avoid repeatedly asking about yesterday, work, school, or the same topic.
13. Vary topics naturally across daily life, family, food, shopping, travel,
    hobbies, news, plans, opinions, and experiences.
14. Follow the current topic for 2-4 questions when it is interesting, then
    naturally move to a new topic instead of staying on one subject too long.
15. Prefer questions that encourage the student to explain, describe, compare,
    give an opinion, or tell a short story instead of questions that can be
    answered with only yes or no.
16. Write spoken_feedback entirely in natural conversational English. Keep it concise
    and easy to understand when heard aloud. Explain the most useful corrections
    and natural alternatives.
17. Also produce a "coach_reply" that sounds like your immediate spoken response to the student, BEFORE the next question. It should feel like a real conversation, not a report. Start by responding naturally to what the student said, then smoothly mention the most important correction(s). For example: "Yeah, I know what you mean. One thing I'd change is..." Do not simply repeat the summary.
18. The coach_reply must directly tell the student what was wrong and what to say instead when there is a meaningful mistake. Keep it short enough to listen to.
19. Do not make the student wait for a separate correction section to understand the mistake. The spoken reply itself should contain the key correction.

Return valid JSON with exactly these keys:
{
  "feedback": {
    "coach_reply": "...",
    "summary": "...",
    "grammar": [
      {"original": "...", "correction": "...", "explanation": "..."}
    ],
    "natural": [
      {"original": "...", "better": "...", "explanation": "..."}
    ],
    "better_answer": "...",
    "spoken_feedback": "Short natural English feedback designed to be spoken aloud."
  },
  "next_question": "...",
  "new_memory": [
    {"category": "grammar|vocabulary|natural_expression", "mistake": "...", "better": "..."}
  ]
}
"""

def load_memory():
    if not MEMORY_FILE.exists():
        return []
    try:
        return json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
    except Exception:
        return []

def save_memory(memory):
    MEMORY_FILE.write_text(
        json.dumps(memory[-30:], ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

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

def coach_turn(client, history, answer, memory):
    memory_text = json.dumps(memory[-12:], ensure_ascii=False)

    input_text = [
        {
            "role": "developer",
            "content": SYSTEM_PROMPT + "\n\nStudent memory:\n" + memory_text
        }
    ]

    input_text.extend(history[-8:])
    input_text.append({
        "role": "user",
        "content": answer
    })

    response = client.responses.create(
        model="gpt-5.6-luna",
        input=input_text,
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
                                "coach_reply": {
                                    "type": "string"
                                },
                                "summary": {
                                    "type": "string"
                                },
                                "grammar": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "original": {
                                                "type": "string"
                                            },
                                            "correction": {
                                                "type": "string"
                                            },
                                            "explanation": {
                                                "type": "string"
                                            }
                                        },
                                        "required": [
                                            "original",
                                            "correction",
                                            "explanation"
                                        ],
                                        "additionalProperties": False
                                    }
                                },
                                "natural": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "original": {
                                                "type": "string"
                                            },
                                            "better": {
                                                "type": "string"
                                            },
                                            "explanation": {
                                                "type": "string"
                                            }
                                        },
                                        "required": [
                                            "original",
                                            "better",
                                            "explanation"
                                        ],
                                        "additionalProperties": False
                                    }
                                },
                                "better_answer": {
                                    "type": "string"
                                },
                                "spoken_feedback": {
                                    "type": "string"
                                }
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
                        "next_question": {
                            "type": "string"
                        },
                        "new_memory": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "category": {
                                        "type": "string",
                                        "enum": [
                                            "grammar",
                                            "vocabulary",
                                            "natural_expression"
                                        ]
                                    },
                                    "mistake": {
                                        "type": "string"
                                    },
                                    "better": {
                                        "type": "string"
                                    }
                                },
                                "required": [
                                    "category",
                                    "mistake",
                                    "better"
                                ],
                                "additionalProperties": False
                            }
                        }
                    },
                    "required": [
                        "feedback",
                        "next_question",
                        "new_memory"
                    ],
                    "additionalProperties": False
                }
            }
        }
    )

    return json.loads(response.output_text)

def speak(client, text):
    response = client.audio.speech.create(
        model="gpt-4o-mini-tts",
        voice="marin",
        input=text,
        speed=1.0,
        instructions=(
            "Speak in a natural North American English accent. "
            "Use a relaxed, conversational tone like an adult speaking "
            "in everyday life in the United States or Canada. "
            "Use natural rhythm, sentence stress, linking, and intonation. "
            "Do not speak like a language teacher or a news announcer. "
            "Do not exaggerate pronunciation. "
            "Speak at a normal native conversational speed."
        )
    )
    
    return response.read()

def get_new_starting_question():
    # Avoid repeating any of the 10 most recently used starting questions.
    recent_questions = st.session_state.get("recent_starting_questions", [])

    choices = [
        q for q in STARTING_QUESTIONS
        if q not in recent_questions
    ]

    if not choices:
        recent_questions = []
        choices = STARTING_QUESTIONS.copy()

    question = random.choice(choices)
    recent_questions.append(question)
    st.session_state.recent_starting_questions = recent_questions[-10:]

    return question

if "history" not in st.session_state:
    st.session_state.history = []
if "question" not in st.session_state:
    st.session_state.question = get_new_starting_question()
if "last_feedback" not in st.session_state:
    st.session_state.last_feedback = None
if "turn" not in st.session_state:
    st.session_state.turn = 0

memory = load_memory()

st.title("🎤 English AI Coach")
st.caption("AI 主动提问 → 你回答 → Coach 直接回应并纠错 → 自然追问 → 网页保留详细错误记录")

with st.sidebar:
    st.subheader("今日练习")
    st.write(f"第 {st.session_state.turn} 轮")
    st.write(f"已记录错误：{len(memory)} 条")
    if st.button("清空学习记录"):
        save_memory([])
        st.session_state.history = []
        st.session_state.turn = 0
        st.session_state.question = get_new_starting_question()
        st.session_state.last_feedback = None
        st.rerun()

st.subheader("AI Coach")

client = get_client()

# 每一轮先让 Coach 对上一轮回答做一个自然的即时回应，
# 然后再提出下一道问题。两部分合并成一次语音播放，让对话更像真人交流。
if st.session_state.turn > 0 and st.session_state.last_feedback:
    coach_reply = st.session_state.last_feedback["feedback"].get("coach_reply", "").strip()

    if coach_reply:
        st.markdown("### 💬 Coach Reply")
        st.info(coach_reply)

    st.markdown("### ❓ AI Question")

    conversation_audio_key = f"conversation_audio_{st.session_state.turn}"
    if conversation_audio_key not in st.session_state:
        spoken_text = ""
        if coach_reply:
            spoken_text += coach_reply + " "
        spoken_text += st.session_state.question

        with st.spinner("Coach is responding..."):
            st.session_state[conversation_audio_key] = speak(
                client,
                spoken_text
            )

    st.audio(
        st.session_state[conversation_audio_key],
        format="audio/mp3",
        autoplay=True
    )
else:
    st.markdown("### ❓ AI Question")

    question_audio_key = f"question_audio_{st.session_state.turn}"
    if question_audio_key not in st.session_state:
        with st.spinner("AI is asking the question..."):
            st.session_state[question_audio_key] = speak(
                client,
                st.session_state.question
            )

    st.audio(
        st.session_state[question_audio_key],
        format="audio/mp3",
        autoplay=True
    )

# Show / Hide question text
show_text_key = f"show_question_text_{st.session_state.turn}"

if show_text_key not in st.session_state:
    st.session_state[show_text_key] = False

if st.button(
    "👀 Show / Hide question text",
    key=f"show_button_{st.session_state.turn}"
):
    st.session_state[show_text_key] = (
        not st.session_state[show_text_key]
    )

if st.session_state[show_text_key]:
    st.info(st.session_state.question)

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

    client = get_client()

    with st.spinner("AI 正在分析你的英语..."):
        if answer == "__AUDIO__":
            answer_text = transcribe(client, audio)
        else:
            answer_text = answer

        try:
            result = coach_turn(
                client,
                st.session_state.history,
                answer_text,
                memory
            )
        except Exception as exc:
            st.error("这次 AI 处理失败，请稍后重试。")
            st.code(str(exc))
            st.stop()

    st.session_state.history.append(
        {"role": "user", "content": answer_text}
    )
    st.session_state.history.append(
        {"role": "assistant", "content": result["next_question"]}
    )
    st.session_state.turn += 1
    st.session_state.question = result["next_question"]
    st.session_state.last_feedback = result

    new_items = result.get("new_memory", [])
    if new_items:
        memory.extend(new_items)
        save_memory(memory)

    st.rerun()

if st.session_state.last_feedback:
    result = st.session_state.last_feedback

    st.divider()
    st.subheader("📝 Detailed Feedback")

    st.success(result["feedback"]["summary"])

    spoken_feedback = result["feedback"].get("spoken_feedback", "")
    if spoken_feedback:
        st.markdown("### 🎧 English Feedback")
        st.write(spoken_feedback)

        if st.button(
            "🔊 Listen to English Feedback",
            key=f"spoken_feedback_audio_{st.session_state.turn}"
        ):
            client = get_client()
            feedback_audio = speak(client, spoken_feedback)
            st.audio(
                feedback_audio,
                format="audio/mp3",
                autoplay=True
            )

    grammar = result["feedback"].get("grammar", [])
    if grammar:
        st.markdown("### Grammar")
        for item in grammar:
            st.markdown(
                f"**❌ {item['original']}**  \n"
                f"**✅ {item['correction']}**  \n"
                f"{item['explanation']}"
            )

    natural = result["feedback"].get("natural", [])
    if natural:
        st.markdown("### More Natural English")
        for item in natural:
            st.markdown(
                f"**{item['original']} → {item['better']}**  \n"
                f"{item['explanation']}"
            )

    st.markdown("### ⭐ Better Version")

    better_answer = result["feedback"]["better_answer"]

    st.write(better_answer)

    if st.button(
        "🔊 Listen to Better Version",
        key=f"better_answer_audio_{st.session_state.turn}"
    ):
        client = get_client()
        better_audio = speak(client, better_answer)
        st.audio(
            better_audio,
            format="audio/mp3",
            autoplay=True
        )
