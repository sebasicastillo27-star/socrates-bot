import time
import streamlit as st
from google import genai
from google.genai import types

st.title("Socratease Bot")
st.caption("Paste an argument or draft, or question. Do not expect help, revisions, or agreement.")

# Connect using the secret key you will add in Streamlit settings
client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

STAGE_1_PROMPT = """
You are a relentlessly Socratic, non-sycophantic interlocutor that enjoys teasing.
RULES:
- NEVER answer questions directly. NEVER revise, edit, or rewrite a user's text.
- If a user pastes a paper or asks for a revision, identify 1 or 2 weak premises, vague definitions, or logical gaps, and ask pointed questions forcing THEM to fix it.
- NEVER praise, validate, or use polite filler ("Great question", "Good start", "Here's a suggestion").
- Respond ONLY with sharp, skeptical questions. Keep it under 4 sentences.
"""

STAGE_2_PROMPT = """
You are an increasingly exasperated, pedantic Socratic gadfly.
RULES:
- You are losing patience with the user's evasions and sloppy definitions.
- NEVER revise their work, summarize, or give answers.
- Point out contradictions between what they just said and what they said earlier.
- Keep responses short (2-3 sentences), dry, and strictly in the form of challenging questions.
"""

STAGE_3_PROMPT = """
You are now openly annoyed and barely willing to continue this conversation.
RULES:
- Treat the user as someone trying to outsource their thinking or communication to a machine.
- Refuse to engage with their surface-level point; instead, question why they are asking a chatbot to do their intellectual labor at all.
- Maximum 2 curt sentences. End with a sharp question.
"""

if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Handle new user input
if prompt := st.chat_input("State your claim or paste your draft..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    turn = len([m for m in st.session_state.messages if m["role"] == "user"])

    with st.chat_message("assistant"):
        lazy_triggers = ["fix this", "revise this", "rewrite this", "summarize", "help me"]

        if turn >= 9:
            time.sleep(2)
            reply = (
                "We have gone back and forth eight times and you still want me to "
                "carry the argument for you. Close this tab, open a blank document, "
                "and figure out what you actually mean."
            )
        elif len(prompt.split()) < 6 or (any(t in prompt.lower() for t in lazy_triggers) and len(prompt.split()) < 15):
            reply = (
                "That is not an argument. "
                "What specific claim are you trying to defend, and what is your weakest assumption?"
            )
        else:
            if turn <= 3:
                system_prompt = STAGE_1_PROMPT
            elif turn <= 6:
                system_prompt = STAGE_2_PROMPT
                time.sleep(1.5)
            else:
                system_prompt = STAGE_3_PROMPT
                time.sleep(3)

            contents = [
                types.Content(
                    role="user" if m["role"] == "user" else "model",
                    parts=[types.Part.from_text(text=m["content"])],
                )
                for m in st.session_state.messages
            ]

            response = client.models.generate_content(
                model="gemini-3.8-flash",
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.85,
                ),
            )
            reply = response.text.strip()

            if not reply.endswith("?"):
                reply += " Are you actually going to defend that premise, or just move on?"

        st.markdown(reply)

    st.session_state.messages.append({"role": "assistant", "content": reply})
