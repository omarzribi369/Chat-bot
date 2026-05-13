"""
MIRA Backend - Using Groq API (Llama 3.3 70B)
Friendly conversation limited to 7 questions, then focused assessment
 15-question combined assessment for ADHD, Bipolar, and Psychosis
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Optional
from datetime import datetime
from uuid import uuid4
import httpx
import os
import re
import json
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = FastAPI(title="MIRA Mental Health Chatbot")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# GROQ API SETUP 
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
GROQ_MODEL = "llama-3.3-70b-versatile"
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

print(f"🔑 Groq API Key configured: {'Yes' if GROQ_API_KEY else 'No'}")
print(f"🤖 Groq Model: {GROQ_MODEL}")

# ===== 15-Question Combined Assessment  =====
# This unified test screens for ADHD, Bipolar Disorder, and Psychosis
# Questions selected from ASRS v1.1, MDQ, and PQ-B

COMBINED_QUESTIONS = [
    # ADHD Questions (from ASRS v1.1 Part A & B)
    {"id": "ADHD1", "disorder": "ADHD", 
     "text_en": "How often do you have trouble wrapping up the final details of a project?",
     "text_fr": "À quelle fréquence avez-vous du mal à terminer les derniers détails d'un projet ?",
     "text_derja": "Ch7al fi waqt ys3eb 3lik tkamal les détails d'un projet ?"},
    {"id": "ADHD2", "disorder": "ADHD",
     "text_en": "How often do you have difficulty getting things in order when you need to organize?",
     "text_fr": "À quelle fréquence avez-vous des difficultés à organiser les choses ?",
     "text_derja": "Ch7al fi waqt ys3eb 3lik torganise ?"},
    {"id": "ADHD3", "disorder": "ADHD",
     "text_en": "How often do you have problems remembering appointments or obligations?",
     "text_fr": "À quelle fréquence avez-vous des problèmes à vous souvenir des rendez-vous ?",
     "text_derja": "Ch7al fi waqt tansa le rendez-vous ?"},
    {"id": "ADHD4", "disorder": "ADHD",
     "text_en": "How often do you avoid or delay getting started on tasks that require a lot of thought?",
     "text_fr": "À quelle fréquence évitez-vous ou retardez-vous le début des tâches qui demandent beaucoup de réflexion ?",
     "text_derja": "Ch7al fi waqt t7awel tkhallas men les tâches li t7taj barcha tfkir ?"},
    {"id": "ADHD5", "disorder": "ADHD",
     "text_en": "How often do you fidget or squirm when you have to sit for a long time?",
     "text_fr": "À quelle fréquence bougez-vous sans arrêt quand vous devez rester assis longtemps ?",
     "text_derja": "Ch7al fi waqt t7arrek rou7ek barcha ki t7eb to93od ?"},
    {"id": "ADHD6", "disorder": "ADHD",
     "text_en": "How often do you feel overly active or compelled to do things like driven by a motor?",
     "text_fr": "À quelle fréquence vous sentez-vous hyperactif ou poussé à faire les choses ?",
     "text_derja": "Ch7al fi waqt t7es rou7ek hyperactif w t7eb t3mel 7ajet ?"},
    
    # Bipolar Questions (from MDQ)
    {"id": "BIP1", "disorder": "Bipolar",
     "text_en": "Have you ever felt so good or so hyper that others thought you weren't your normal self?",
     "text_fr": "Vous êtes-vous déjà senti si bien ou si hyper que d'autres pensaient que vous n'étiez pas vous-même ?",
     "text_derja": "Wa9t 7asseet rou7ek 7keya behya barcha 7ata lwajdin 9alou 8ir rou7ek ?"},
    {"id": "BIP2", "disorder": "Bipolar",
     "text_en": "Have you been so irritable that you shouted at people or started arguments?",
     "text_fr": "Avez-vous été si irritable que vous avez crié sur les gens ou commencé des disputes ?",
     "text_derja": "Wa9t kont 3aseb barcha 7ata t3ayyet f lwejdin ?"},
    {"id": "BIP3", "disorder": "Bipolar",
     "text_en": "Have you felt much more self-confident than usual?",
     "text_fr": "Vous êtes-vous senti beaucoup plus confiant que d'habitude ?",
     "text_derja": "7asseet rou7ek a3la barcha men 3ade ?"},
    {"id": "BIP4", "disorder": "Bipolar",
     "text_en": "Have you needed much less sleep than usual without feeling tired?",
     "text_fr": "Avez-vous eu besoin de moins de sommeil que d'habitude sans vous sentir fatigué ?",
     "text_derja": "Na3ast a9al barcha men 3ade w ma 7asseetch b ta3ban ?"},
    
    # Psychosis Questions (from PQ-B)
    {"id": "PSY1", "disorder": "Psychosis",
     "text_en": "Do familiar surroundings sometimes seem strange, confusing, or unreal to you?",
     "text_fr": "Des environnements familiers vous semblent-ils parfois étranges, confus ou irréels ?",
     "text_derja": "El blassa li ta3refhom ybanoulek 3jab walla machi mojoudin ?"},
    {"id": "PSY2", "disorder": "Psychosis",
     "text_en": "Do you feel that other people are watching you or talking about you?",
     "text_fr": "Sentez-vous que les autres vous regardent ou parlent de vous ?",
     "text_derja": "T7es bli lwejdin ychoufou fik walla yhaddsou 3lik ?"},
    {"id": "PSY3", "disorder": "Psychosis",
     "text_en": "Have you heard unusual sounds or voices that others don't hear?",
     "text_fr": "Avez-vous entendu des sons ou des voix inhabituels que d'autres n'entendent pas ?",
     "text_derja": "Tasma3 aswat li lwejdin ma yasma3ouch ?"},
    {"id": "PSY4", "disorder": "Psychosis",
     "text_en": "Have you seen unusual things that other people don't seem to see?",
     "text_fr": "Avez-vous vu des choses inhabituelles que les autres ne semblent pas voir ?",
     "text_derja": "Tchouf 7ajet li lwejdin ma ychoufouch ?"},
    {"id": "PSY5", "disorder": "Psychosis",
     "text_en": "Do you hold beliefs that other people would find unusual or bizarre?",
     "text_fr": "Avez-vous des croyances que d'autres trouveraient inhabituelles ou bizarres ?",
     "text_derja": "3andek mou3ta9dat li lwejdin ychoufouha 3jeb ?"},
]

# Scoring scale for ADHD questions (0-4 scale)
LIKERT_SCALE = [
    {"id": "never", "label": "Never", "label_fr": "Jamais", "label_derja": "Jamais", "score": 0},
    {"id": "rarely", "label": "Rarely", "label_fr": "Rarement", "label_derja": "Rarement", "score": 1},
    {"id": "sometimes", "label": "Sometimes", "label_fr": "Parfois", "label_derja": "Parfois", "score": 2},
    {"id": "often", "label": "Often", "label_fr": "Souvent", "label_derja": "Souvent", "score": 3},
    {"id": "very_often", "label": "Very Often", "label_fr": "Très souvent", "label_derja": "Très souvent", "score": 4},
]

# Yes/No scale for Bipolar and Psychosis questions
YES_NO_SCALE = [
    {"id": "no", "label": "No", "label_fr": "Non", "label_derja": "Non", "score": 0},
    {"id": "yes", "label": "Yes", "label_fr": "Oui", "label_derja": "Oui", "score": 1},
]

# ===== Data Models =====
class ConversationMessage(BaseModel):
    role: str
    content: str
    timestamp: Optional[str] = None

class ChatRequest(BaseModel):
    session_id: str
    message: str
    language: str = "fr"
    conversation_history: List[ConversationMessage]

class ButtonRequest(BaseModel):
    session_id: str
    question_id: str
    test_id: str
    button_id: str
    score: int
    language: str = "fr"
    conversation_history: List[ConversationMessage]

class ButtonOption(BaseModel):
    id: str
    label: str
    label_fr: str
    label_derja: str
    score: int

class MiraResponse(BaseModel):
    message: str
    buttons: Optional[List[ButtonOption]] = None
    question_id: Optional[str] = None
    test_id: Optional[str] = None
    show_report: bool = False
    report_content: Optional[str] = None

# ===== Session State =====
class SessionState:
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.language = "fr"
        self.user_name: Optional[str] = None
        self.selected_test: Optional[str] = None
        self.scores: Dict[str, Dict[str, int]] = {}
        self.current_question_index: int = 0
        self.stage: str = "greeting"
        self.need_to_ask_name: bool = True
        self.conversation_history: List[Dict] = []
        self.general_conversation_count: int = 0
        self.max_general_conversation: int = 10

sessions: Dict[str, SessionState] = {}

def get_session(session_id: str) -> SessionState:
    if session_id not in sessions:
        sessions[session_id] = SessionState(session_id)
    return sessions[session_id]

# ===== Scoring Functions for 15-Question Combined Test =====
def calculate_asrs_score_from_combined(scores: Dict[str, int]) -> Dict:
    """Calculate ADHD score from combined test (6 questions, max 24)"""
    adhd_questions = [f"ADHD{i}" for i in range(1, 7)]
    adhd_scores = [scores.get(q, 0) for q in adhd_questions]
    total = sum(adhd_scores)
    
    # Clinical cutoff: ASRS Part A scoring algorithm
    # Count items scored 3 or 4 (Often/Very Often)
    pos_count = sum(1 for s in adhd_scores if s >= 3)
    
    if pos_count >= 4:
        prediction = "⚠️ High probability of ADHD. Clinical consultation recommended."
    elif pos_count >= 3:
        prediction = "⚠️ Moderate probability of ADHD."
    else:
        prediction = "✅ Low probability of ADHD."
    
    return {"score": total, "max": 24, "prediction": prediction, "positive_items": pos_count}

def calculate_bipolar_score_from_combined(scores: Dict[str, int]) -> Dict:
    """Calculate Bipolar score from combined test (4 questions, max 4)"""
    bipolar_questions = [f"BIP{i}" for i in range(1, 5)]
    total = sum(scores.get(q, 0) for q in bipolar_questions)
    
    # MDQ cutoff: 7+ symptoms is positive, here we have 4 so threshold is 3
    if total >= 3:
        prediction = "⚠️ Positive screen for Bipolar Spectrum Disorder."
    elif total >= 2:
        prediction = "⚠️ Possible bipolar symptoms. Monitor and consider evaluation."
    else:
        prediction = "✅ Negative screen for Bipolar Disorder."
    
    return {"score": total, "max": 4, "prediction": prediction}

def calculate_psychosis_score_from_combined(scores: Dict[str, int]) -> Dict:
    """Calculate Psychosis score from combined test (5 questions, max 5)"""
    psychosis_questions = [f"PSY{i}" for i in range(1, 6)]
    total = sum(scores.get(q, 0) for q in psychosis_questions)
    
    # PQ-B cutoff: 6+ positive items for full PQ-B, here 5 so threshold is 3
    if total >= 3:
        prediction = "⚠️ Positive screen for psychosis risk. Clinical evaluation recommended."
    elif total >= 2:
        prediction = "⚠️ Possible attenuated psychosis symptoms. Monitor closely."
    else:
        prediction = "✅ Negative screen for psychosis symptoms."
    
    return {"score": total, "max": 5, "prediction": prediction}

# ===== Groq API Call =====
async def call_groq(messages: List[Dict]) -> str:
    """Call Groq API with conversation history"""
    if not GROQ_API_KEY:
        print("⚠️ No Groq API key found")
        return None
        
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                GROQ_API_URL,
                json={
                    "model": GROQ_MODEL,
                    "messages": messages,
                    "temperature": 0.7,
                    "max_tokens": 150,
                    "top_p": 0.9,
                },
                headers={
                    "Authorization": f"Bearer {GROQ_API_KEY}",
                    "Content-Type": "application/json"
                }
            )
            
            if response.status_code == 200:
                result = response.json()
                generated_text = result["choices"][0]["message"]["content"]
                return generated_text.strip()
            else:
                print(f"⚠️ Groq API error: {response.status_code}")
                return None
                
    except Exception as e:
        print(f"⚠️ Groq API exception: {e}")
        return None

async def get_friendly_response(request: ChatRequest, session: SessionState) -> str:
    """Get a friendly response from Groq for general conversation"""
    
    groq_messages = []
    
    if session.language == "derja":
        system_prompt = f"""نتا MIRA، مساعد نفسي لطيف. تحكي بالدارجة التونسية. تكون حنون ومتفهم. تحاول تتعرف على {session.user_name or 'الشخص'} وتحكي معاه بطريقة طبيعية.
اسأل أسئلة بسيطة عن حياتهم، كيفاش يحسو روحهم، شنو يحبو يعملو في وقت فراغهم. خلي الكلام قصير ولطيف."""
    elif session.language == "fr":
        system_prompt = f"""Tu es MIRA, un assistant en santé mentale bienveillant. Tu parles français avec chaleur et empathie. Tu discutes avec {session.user_name or 'la personne'} de façon naturelle.
Pose des questions simples sur sa vie, comment il/elle se sent, ce qu'il/elle aime faire. Reste chaleureux mais va droit au but. Réponses courtes et bienveillantes."""
    else:
        system_prompt = f"""You are MIRA, a caring mental health assistant. You speak warmly and empathetically. You're chatting with {session.user_name or 'the person'} naturally.
Ask simple questions about their life, how they're feeling, what they enjoy doing. Keep responses warm but concise."""
    
    groq_messages.append({"role": "system", "content": system_prompt})
    
    # Add last few messages for context
    for msg in request.conversation_history[-6:]:
        groq_messages.append({"role": msg.role, "content": msg.content})
    
    groq_messages.append({"role": "user", "content": request.message})
    
    response = await call_groq(groq_messages)
    
    if not response:
        # Fallback responses
        fallbacks = {
            "fr": [
                f"Je vois {session.user_name}. Raconte-moi un peu plus.",
                f"D'accord {session.user_name}, et à côté de ça, comment tu te sens ?",
                f"Merci de partager {session.user_name}. Qu'est-ce qui te rend heureux en ce moment ?"
            ],
            "derja": [
                f"Fhemtek {session.user_name}. 7keyli 3la 7yetek chwaya.",
                f"Behi {session.user_name}, w kifech t7es rou7ek m3a had 7aja?",
                f"Y3aychek {session.user_name}. Chnowa ta3mel waqt t7es rou7ek mrigel?"
            ],
            "en": [
                f"I see {session.user_name}. Tell me a bit more about that.",
                f"Okay {session.user_name}, and how do you feel about that?",
                f"Thanks for sharing {session.user_name}. What makes you happy these days?"
            ]
        }
        import random
        return random.choice(fallbacks[session.language])
    
    return response

def analyze_for_test_selection_simple(conversation_history: List) -> str:
    """Simple keyword-based analysis - but now we always use combined test"""
    # With the 15-question combined test, we don't need to select a specific test
    # Always return "COMBINED"
    return "COMBINED"

async def analyze_for_test_selection(conversation_history: List, language: str) -> str:
    """Analyze conversation - now always selects the combined test"""
    # The 15-question combined test screens for all three disorders at once
    # This provides a comprehensive assessment
    return "COMBINED"

# ===== Main Chat Endpoint =====
@app.post("/mira/chat")
async def mira_chat(request: ChatRequest):
    session = get_session(request.session_id)
    session.language = request.language
    
    print(f"\n📨 Stage: {session.stage}, Conv Count: {session.general_conversation_count}/{session.max_general_conversation}")
    print(f"💬 User: {request.message}")
    
    # Extract name
    if session.need_to_ask_name:
        name_patterns = [
            r"appelle (\w+)", r"name is (\w+)", r"ana (\w+)", 
            r"ismi (\w+)", r"moi c'est (\w+)", r"je suis (\w+)"
        ]
        for pattern in name_patterns:
            match = re.search(pattern, request.message.lower())
            if match:
                session.user_name = match.group(1).capitalize()
                session.need_to_ask_name = False
                print(f"✅ Name: {session.user_name}")
                
                # Welcome message after name
                welcome = {
                    "fr": f"Ravi de te rencontrer {session.user_name}! 😊 Parle-moi un peu de toi. Comment ça va en ce moment ?",
                    "derja": f"Tcharefna {session.user_name}! 😊 7keyli 3la rou7ek. Kifech 7alek tawa?",
                    "en": f"Nice to meet you {session.user_name}! 😊 Tell me a bit about yourself. How are you doing?"
                }
                return MiraResponse(message=welcome[session.language])
    
    # Friendly conversation stage (max 7 exchanges)
    if session.stage == "greeting" or session.stage == "friendly":
        session.stage = "friendly"
        session.general_conversation_count += 1
        
        # Check if we've reached the limit (7 conversations)
        if session.general_conversation_count >= session.max_general_conversation:
            print(f"🎯 Reached {session.max_general_conversation} conversations, moving to assessment")
            
            # Transition message
            transition = {
                "fr": f"Merci {session.user_name} d'avoir partagé tout ça avec moi. Je vais maintenant te poser 15 questions pour mieux comprendre comment tu te sens. Ces questions couvrent différents aspects de la santé mentale. Commençons!",
                "derja": f"Y3aychek {session.user_name} 3al mchareka. Tawa na3mlek 15 as2ela bch nafhmou 7altek meilleur. Nebda!",
                "en": f"Thank you {session.user_name} for sharing all that with me. Now I'll ask you 15 questions to better understand how you're feeling. Let's start!"
            }
            
            # Always use combined test
            session.selected_test = "COMBINED"
            session.stage = "assessment"
            session.current_question_index = 0
            
            print(f"🎯 Selected test: {session.selected_test} (15-question combined assessment)")
            
            return MiraResponse(message=transition[session.language])
        
        # Get friendly response
        response = await get_friendly_response(request, session)
        return MiraResponse(message=response)
    
    # Assessment stage - ask 15 questions
    if session.stage == "assessment" and session.selected_test == "COMBINED":
        questions = COMBINED_QUESTIONS
        
        if session.current_question_index < len(questions):
            question = questions[session.current_question_index]
            
            # Choose button set based on disorder
            if question["disorder"] == "ADHD":
                buttons = LIKERT_SCALE
            else:
                buttons = YES_NO_SCALE
            
            if session.language == "derja":
                q_text = question["text_derja"]
            elif session.language == "fr":
                q_text = question["text_fr"]
            else:
                q_text = question["text_en"]
            
            # Add disorder indicator for user context
            disorder_label = {
                "fr": f"[Questions sur {question['disorder']}] ",
                "derja": f"[As2ela 3la {question['disorder']}] ",
                "en": f"[{question['disorder']} questions] "
            }
            
            if session.current_question_index == 0:
                intro = f"Je vais te poser 15 questions. Réponds honnêtement:\n\n"
            else:
                intro = ""
            
            response_text = f"{intro}{disorder_label[session.language]}{q_text}"
            
            localized_buttons = []
            for btn in buttons:
                if session.language == "derja":
                    label = btn["label_derja"]
                elif session.language == "fr":
                    label = btn["label_fr"]
                else:
                    label = btn["label"]
                localized_buttons.append(ButtonOption(
                    id=btn["id"],
                    label=label,
                    label_fr=btn["label_fr"],
                    label_derja=btn["label_derja"],
                    score=btn["score"]
                ))
            
            return MiraResponse(
                message=response_text,
                buttons=localized_buttons,
                question_id=question["id"],
                test_id=session.selected_test
            )
        else:
            session.stage = "report"
    
    # Fallback
    fallback = {
        "fr": f"Je suis là pour toi {session.user_name}. Continue, je t'écoute.",
        "derja": f"Rani hna {session.user_name}. Kamel, nem3ek.",
        "en": f"I'm here for you {session.user_name}. Continue, I'm listening."
    }
    return MiraResponse(message=fallback[session.language])

@app.post("/mira/button")
async def mira_button(request: ButtonRequest):
    print(f"\n🔘 Answer: {request.button_id}")
    
    session = get_session(request.session_id)
    
    # Store answer
    if request.test_id not in session.scores:
        session.scores[request.test_id] = {}
    session.scores[request.test_id][request.question_id] = request.score
    
    # Move to next question
    session.current_question_index += 1
    
    # Get questions count
    questions = COMBINED_QUESTIONS
    
    # Check if complete
    if session.current_question_index >= len(questions):
        session.stage = "report"
        
        # Calculate results from combined test scores
        combined_scores = session.scores.get("COMBINED", {})
        
        asrs_result = calculate_asrs_score_from_combined(combined_scores)
        bipolar_result = calculate_bipolar_score_from_combined(combined_scores)
        psychosis_result = calculate_psychosis_score_from_combined(combined_scores)
        
        # Generate comprehensive report
        if session.language == "derja":
            report = f"""📋 **تقرير MIRA الشامل** 📋

شكرا {session.user_name} على ثقتك!

لقد أجبت على 15 سؤال لتقييم ثلاثة جوانب رئيسية للصحة النفسية.

---

**🔍 TDAH (ADHD):** {asrs_result['score']}/{asrs_result['max']}
عدد الأعراض الشديدة: {asrs_result['positive_items']}/6
{asrs_result['prediction']}

**🔄 الاضطراب ثنائي القطب (Bipolar):** {bipolar_result['score']}/{bipolar_result['max']}
{bipolar_result['prediction']}

**⚠️ خطر الذهان (Psychosis):** {psychosis_result['score']}/{psychosis_result['max']}
{psychosis_result['prediction']}

---

**📌 ملاحظة هامة:** 
هذا التقييم أولي فقط ويستند إلى الأسئلة المعتمدة علمياً من:
- استبيان ASRS v1.1 لتقييم ADHD
- استبيان MDQ لتقييم الاضطراب ثنائي القطب
- استبيان PQ-B لتقييم خطر الذهان

للحصول على تشخيص دقيق، استشر أخصائي الصحة النفسية.

📞 **خط المساعدة:** 71 391 777

💙 اهتم بروحك!"""
        elif session.language == "fr":
            report = f"""📋 **Rapport MIRA Complet** 📋

Merci {session.user_name} pour ta confiance!

Tu as répondu à 15 questions évaluant trois aspects clés de la santé mentale.

---

**🔍 TDAH:** {asrs_result['score']}/{asrs_result['max']}
Nombre de symptômes sévères: {asrs_result['positive_items']}/6
{asrs_result['prediction']}

**🔄 Trouble Bipolaire:** {bipolar_result['score']}/{bipolar_result['max']}
{bipolar_result['prediction']}

**⚠️ Risque Psychotique:** {psychosis_result['score']}/{psychosis_result['max']}
{psychosis_result['prediction']}

---

**📌 Note importante:** 
Ce dépistage est basé sur des questionnaires validés scientifiquement:
- ASRS v1.1 pour le TDAH
- MDQ pour le trouble bipolaire
- PQ-B pour le risque psychotique

Un diagnostic précis nécessite une évaluation complète par un professionnel de santé mentale.

📞 **Ressources:** 71 391 777

💙 Prends soin de toi!"""
        else:
            report = f"""📋 **MIRA Comprehensive Report** 📋

Thank you {session.user_name} for trusting me!

You've answered 15 questions assessing three key aspects of mental health.

---

**🔍 ADHD:** {asrs_result['score']}/{asrs_result['max']}
Severe symptoms count: {asrs_result['positive_items']}/6
{asrs_result['prediction']}

**🔄 Bipolar Disorder:** {bipolar_result['score']}/{bipolar_result['max']}
{bipolar_result['prediction']}

**⚠️ Psychosis Risk:** {psychosis_result['score']}/{psychosis_result['max']}
{psychosis_result['prediction']}

---

**📌 Important Note:** 
This screening is based on scientifically validated questionnaires:
- ASRS v1.1 for ADHD
- MDQ for Bipolar Disorder
- PQ-B for Psychosis Risk

A proper diagnosis requires comprehensive evaluation by a mental health professional.

📞 **Helpline:** 71 391 777

💙 Take care of yourself!"""
        
        return MiraResponse(
            message=f"Merci {session.user_name}! Voici ton résultat complet:",
            show_report=True,
            report_content=report
        )
    
    # Continue to next question
    return await mira_chat(ChatRequest(
        session_id=request.session_id,
        message="continue",
        language=session.language,
        conversation_history=request.conversation_history
    ))

@app.get("/mira/health")
async def health_check():
    return {
        "status": "healthy", 
        "model": GROQ_MODEL, 
        "groq_available": bool(GROQ_API_KEY),
        "sessions": len(sessions),
        "assessment_type": "15-question combined (ADHD + Bipolar + Psychosis)"
    }

if __name__ == "__main__":
    import uvicorn
    print("\n" + "="*50)
    print("🚀 MIRA Backend Starting...")
    print(f"🤖 Groq Model: {GROQ_MODEL}")
    print("💬 Friendly conversation: MAX 7 exchanges")
    print("📋 Then 15-question combined assessment")
    print("   - 6 ADHD questions (ASRS v1.1 based)")
    print("   - 4 Bipolar questions (MDQ based)")
    print("   - 5 Psychosis questions (PQ-B based)")
    if GROQ_API_KEY:
        print("✅ Groq API key found!")
    else:
        print("⚠️ No Groq API key found")
    print("📍 http://localhost:8000")
    print("="*50 + "\n")
    uvicorn.run(app, host="0.0.0.0", port=8000)