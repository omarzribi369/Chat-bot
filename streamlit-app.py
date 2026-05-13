import streamlit as st
import requests
from datetime import datetime
from uuid import uuid4

API_BASE_URL = "http://localhost:8000"

st.set_page_config(
    page_title="MIRA — Mental Health Assistant",
    page_icon="💙",
    layout="wide"
)

# Initialize session state
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid4())
if "messages" not in st.session_state:
    st.session_state.messages = []
if "test_completed" not in st.session_state:
    st.session_state.test_completed = False
if "language" not in st.session_state:
    st.session_state.language = None  # Not selected yet
if "language_selected" not in st.session_state:
    st.session_state.language_selected = False

# Language selection screen first
if not st.session_state.language_selected:
    st.markdown("# 💙 MIRA")
    st.markdown("### Your Mental Health Assistant")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("🇫🇷 Français", use_container_width=True):
            st.session_state.language = "fr"
            st.session_state.language_selected = True
            # Add welcome message in French
            st.session_state.messages.append({
                "role": "assistant",
                "content": "💙 **Salut!** Je suis MIRA, ton assistant en santé mentale.\n\nJe vais d'abord faire ta connaissance, puis on discutera de ce que tu ressens.\n\n**Alors, comment tu t'appelles?** 😊"
            })
            st.rerun()
    
    with col2:
        if st.button("🇹🇳 Derja Tunisien", use_container_width=True):
            st.session_state.language = "derja"
            st.session_state.language_selected = True
            # Add welcome message in Derja
            st.session_state.messages.append({
                "role": "assistant",
                "content": "💙 **Ahla w sahla!** Ena MIRA, مساعدك في الصحة النفسية.\n\nNheb n3ref 3lik chwaya, ba3d n7kiw 3la kifech t7es rou7ek.\n\n**Chnowa ismek?** 😊"
            })
            st.rerun()
    
    with col3:
        if st.button("🇬🇧 English", use_container_width=True):
            st.session_state.language = "en"
            st.session_state.language_selected = True
            # Add welcome message in English
            st.session_state.messages.append({
                "role": "assistant",
                "content": "💙 **Hey there!** I'm MIRA, your mental health assistant.\n\nI'll get to know you first, then we'll talk about how you've been feeling.\n\n**So, what's your name?** 😊"
            })
            st.rerun()
    
    st.markdown("---")
    st.markdown("*Choose your preferred language / اختار لغتك المفضلة*")
    st.stop()

# After language is selected, show the chat interface
# Sidebar
with st.sidebar:
    st.markdown("## 💙 About MIRA")
    if st.session_state.language == "en":
        st.markdown("""
        **How it works:**
        1. I get to know you first
        2. Then we talk about how you feel
        3. Based on our conversation, I'll suggest a screening
        4. You get a confidential report
        """)
    elif st.session_state.language == "derja":
        st.markdown("""
        **كيف تخدم:**
        1. نتعرف عليك أولاً
        2. نحكيو على كيفاش تحس روحك
        3. نحطو التقييم المناسب
        4. تعطيك تقريرك
        """)
    else:
        st.markdown("""
        **How it works:**
        1. I get to know you first
        2. Then we talk about how you feel
        3. Based on our conversation, I'll suggest a screening
        4. You get a confidential report
        """)
    
    st.markdown("---")
    st.markdown("## 🆘 Emergency")
    st.markdown("**Tunisia Helpline:** 71 391 777")
    
    if st.button("🔄 New Session", use_container_width=True):
        st.session_state.session_id = str(uuid4())
        st.session_state.messages = []
        st.session_state.test_completed = False
        st.session_state.language_selected = False
        st.session_state.language = None
        st.rerun()

# Header
if st.session_state.language == "en":
    st.title("💙 MIRA")
    st.markdown("### Your Friendly Mental Health Assistant")
elif st.session_state.language == "derja":
    st.title("💙 MIRA")
    st.markdown("### مساعدك في الصحة النفسية")
else:
    st.title("💙 MIRA")
    st.markdown("### Votre Assistant Santé Mentale")

st.markdown("---")

def send_message(user_message):
    try:
        payload = {
            "session_id": st.session_state.session_id,
            "message": user_message,
            "language": st.session_state.language,
            "conversation_history": [
                {"role": msg["role"], "content": msg["content"]}
                for msg in st.session_state.messages
            ]
        }
        response = requests.post(f"{API_BASE_URL}/mira/chat", json=payload, timeout=60)
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"Error: {response.status_code}")
            return None
    except Exception as e:
        st.error(f"Error: {str(e)}")
        return None

def send_button_selection(test_id, question_id, button_id, score):
    try:
        payload = {
            "session_id": st.session_state.session_id,
            "question_id": question_id,
            "test_id": test_id,
            "button_id": button_id,
            "score": score,
            "language": st.session_state.language,
            "conversation_history": [
                {"role": msg["role"], "content": msg["content"]}
                for msg in st.session_state.messages
            ]
        }
        response = requests.post(f"{API_BASE_URL}/mira/button", json=payload, timeout=60)
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"Error: {response.status_code}")
            return None
    except Exception as e:
        st.error(f"Error: {str(e)}")
        return None

# Chat display
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        
        if message.get("buttons"):
            st.markdown("---")
            cols = st.columns(min(4, len(message["buttons"])))
            for i, button in enumerate(message["buttons"]):
                with cols[i % len(cols)]:
                    if st.button(button["label"], key=f"btn_{message.get('question_id', '')}_{button['id']}_{i}"):
                        st.session_state.messages.append({
                            "role": "user",
                            "content": f"📌 {button['label']}"
                        })
                        
                        with st.spinner("💙 MIRA is thinking..."):
                            api_response = send_button_selection(
                                message.get("test_id", ""),
                                message.get("question_id", ""),
                                button["id"],
                                button["score"]
                            )
                        
                        if api_response:
                            if api_response.get("show_report"):
                                st.session_state.test_completed = True
                                if api_response.get("report_content"):
                                    st.session_state.messages.append({
                                        "role": "assistant",
                                        "content": api_response.get("report_content", "")
                                    })
                            else:
                                st.session_state.messages.append({
                                    "role": "assistant",
                                    "content": api_response.get("message", ""),
                                    "buttons": api_response.get("buttons"),
                                    "question_id": api_response.get("question_id"),
                                    "test_id": api_response.get("test_id")
                                })
                        st.rerun()

# User input
if not st.session_state.test_completed:
    if st.session_state.language == "en":
        placeholder = "💬 Type your message here..."
    elif st.session_state.language == "derja":
        placeholder = "💬 اكتب رسالتك هنا..."
    else:
        placeholder = "💬 Écris ton message ici..."
    
    user_input = st.chat_input(placeholder)
    
    if user_input:
        st.session_state.messages.append({"role": "user", "content": user_input})
        
        with st.spinner("💙 MIRA is thinking..."):
            api_response = send_message(user_input)
        
        if api_response:
            st.session_state.messages.append({
                "role": "assistant",
                "content": api_response.get("message", ""),
                "buttons": api_response.get("buttons"),
                "question_id": api_response.get("question_id"),
                "test_id": api_response.get("test_id")
            })
        st.rerun()

# Footer
st.markdown("---")
st.markdown(
    "<div style='text-align: center; font-size: 0.8rem; opacity: 0.7;'>"
    "💙 MIRA - Mental Health Assistant | *Screening tools only*"
    "</div>",
    unsafe_allow_html=True
)