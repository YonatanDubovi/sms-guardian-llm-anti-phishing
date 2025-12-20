from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
import re
import uuid
import os
import json

from dotenv import load_dotenv
from openai import OpenAI

# -------------------------------
# Load environment variables (.env)
# -------------------------------
load_dotenv()

# Recommended decision model (stable, good for structured JSON)
MODEL_NAME = "gpt-4.1-mini"

# Stronger model for initial routing assistant (better reasoning and Hebrew handling)
INITIAL_LLM_MODEL_NAME = "gpt-4.1"

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# -------------------------------
# GLOBAL SESSION STORAGE
# -------------------------------
# Stores the message, signals, and language for each session_id
SESSIONS: dict[str, dict] = {}

# -------------------------------
# FastAPI + CORS
# -------------------------------
app = FastAPI(title="SMS Guardian API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------------------
# Models
# -------------------------------

class Signal(BaseModel):
    code: str
    severity: int  # 1-4 scale (1=low, 2=medium, 3=high, 4=critical)
    description: str


class AnalyzeRequest(BaseModel):
    message: str
    language: str = "he"


class AnalyzeResponse(BaseModel):
    label: str
    score: float
    signals: List[Signal]
    explanation: str
    recommendation: str
    follow_up_questions: List[str] = []
    session_id: str


class Answer(BaseModel):
    question: str
    answer: str


class ContinueRequest(BaseModel):
    session_id: str
    answers: List[Answer]


class ContinueResponse(BaseModel):
    final_label: str
    final_score: float
    final_explanation: str
    final_recommendation: str
    used_signals: List[str]

# -------------------------------
# Text Normalization
# -------------------------------

def sanitize_message(raw: str) -> str:
    """
    Normalize raw SMS text:
    - unify line breaks
    - strip weird control characters
    - collapse excessive whitespace
    """
    # normalize line breaks
    text = raw.replace("\r\n", "\n").replace("\r", "\n")

    # remove non-printable control characters except \n and \t
    text = "".join(ch for ch in text if ch == "\n" or ch == "\t" or ch >= " ")

    # collapse spaces and tabs into a single space
    text = re.sub(r"[ \t]+", " ", text)

    # trim whitespace at start/end of lines and overall
    lines = [line.strip() for line in text.split("\n")]
    text = "\n".join(lines).strip()

    return text

# -------------------------------
# Heuristic Rule Engine
# -------------------------------

SHORTENERS = ["bit.ly", "tinyurl.com", "t.co", "did.lj", "did.li", "goo.gl", "ilto.run"]
URGENCY_WORDS_HE = ["מיד", "מיידית", "דחוף", "מייד", "מיידי", "חסום", "ייחסם", "חסימה",
                    "כדי למנוע", "יעוכב", "המשלוח יעוכב", "החשבון ייחסם", "אחרת יינקטו", "צעדים"]
PAYMENT_WORDS_HE = ["תשלום", "חוב", "להסדיר", "לתשלום", "קנס", "חיוב", "ש\"ח",
                    "עמלה", "סכום", "לחיוב", "charge", "fee"]
INFORMAL_GREETINGS_HE = ["היי גבר", "אחי", "מה נשמע", "חבר", "אחי", "מה קורה"]
COMPANY_INDICATORS_HE = ["חברה", "שירות", "משלוח", "בנק", "עיריה", "מוסד", "רשות"]

URL_REGEX = re.compile(r'https?://[^\s]+', re.IGNORECASE)


def extract_urls(text: str):
    return URL_REGEX.findall(text)


def detect_signals(message: str) -> List[Signal]:
    signals: List[Signal] = []
    message_lower = message.lower()

    # Track key indicators for combo rules
    has_payment = False
    has_suspicious_link = False
    has_tone_issue = False

    # 1. LINK ANALYSIS
    urls = extract_urls(message)
    if urls:
        for url in urls:
            if any(short in url for short in SHORTENERS):
                signals.append(Signal(
                    code="shortened_link",
                    severity=3,
                    description=f"Message contains a shortened link: {url}"
                ))
                has_suspicious_link = True
            else:
                # Check for random-looking paths
                if re.search(r'/[a-zA-Z0-9]{8,}', url):
                    signals.append(Signal(
                        code="suspicious_link",
                        severity=3,
                        description=f"Message contains a link with random-looking path: {url}"
                    ))
                    has_suspicious_link = True
                else:
                    signals.append(Signal(
                        code="external_link",
                        severity=1,
                        description=f"Message contains an external link: {url}"
                    ))

    # 2. GREETING / TONE ANALYSIS
    # Check for informal slang greeting
    has_informal_greeting = any(greeting in message for greeting in INFORMAL_GREETINGS_HE)
    has_company_mention = any(indicator in message for indicator in COMPANY_INDICATORS_HE)

    if has_informal_greeting and has_company_mention:
        signals.append(Signal(
            code="social_tone_mismatch",
            severity=3,
            description="Informal slang greeting (e.g., 'היי גבר', 'אחי') combined with company/service mention"
        ))
        has_tone_issue = True
    elif has_informal_greeting:
        signals.append(Signal(
            code="social_tone_mismatch",
            severity=2,
            description="Message uses informal slang greeting"
        ))
        has_tone_issue = True

    # Check for missing personalization in supposedly personal messages
    personal_context_words = ["משלוח", "חבילה", "קנס", "חשבון", "בנק", "מס", "עיריה", "delivery", "package"]
    has_personal_context = any(word in message_lower for word in personal_context_words)
    has_name = bool(re.search(r'\b[א-ת]{2,}\s+שלום\b', message) or re.search(r'שלום\s+[א-ת]{2,}\b', message))

    if has_personal_context and not has_name:
        signals.append(Signal(
            code="identity_target_mismatch",
            severity=3,
            description="Message appears personal/account-specific but lacks recipient name"
        ))
        has_tone_issue = True

    # 3. PAYMENT / URGENCY SEMANTICS
    if any(word in message for word in PAYMENT_WORDS_HE):
        signals.append(Signal(
            code="payment_request",
            severity=3,
            description="Message mentions payment, fee, fine, or debt"
        ))
        has_payment = True

    if any(word in message for word in URGENCY_WORDS_HE):
        signals.append(Signal(
            code="urgent_language",
            severity=3,
            description="Message contains urgent or threatening language"
        ))

    # 4. SEMANTIC DANGER PATTERN
    if has_payment and has_suspicious_link:
        signals.append(Signal(
            code="semantic_danger_pattern",
            severity=4,
            description="Dangerous combination: payment request + suspicious link"
        ))

    # 5. STYLE / SPELLING / STRUCTURE ANOMALIES
    # Check for multiple spelling issues or broken sentences
    spelling_issues = 0
    # Look for repeated characters (e.g., "מיייידי", "בבבנק")
    if re.search(r'(.)\1{2,}', message):
        spelling_issues += 1
    # Look for excessive punctuation
    if message.count('!') > 2 or message.count('?') > 2:
        spelling_issues += 1
    # Look for inconsistent spacing
    if re.search(r'\s{3,}', message) or re.search(r'[א-ת]{10,}', message):
        spelling_issues += 1

    if spelling_issues >= 2:
        signals.append(Signal(
            code="linguistic_anomaly",
            severity=2,
            description="Unusual grammar, spelling, or structure compared to professional SMS"
        ))

    # Check for mixed language in odd ways or tone switches
    hebrew_words = len(re.findall(r'[א-ת]+', message))
    english_words = len(re.findall(r'[a-zA-Z]+', message))
    if hebrew_words > 0 and english_words > 3:
        signals.append(Signal(
            code="distribution_mismatch",
            severity=2,
            description="Inconsistent structure with mixed Hebrew/English"
        ))

    # 6. KNOWN PHISHING STYLE MATCH
    # If we have multiple indicators (tone + payment + link + urgency), it's a known pattern
    indicator_count = sum([
        has_tone_issue,
        has_payment,
        has_suspicious_link,
        any(s.code == "urgent_language" for s in signals)
    ])

    if indicator_count >= 3:
        signals.append(Signal(
            code="known_phishing_style_match",
            severity=4,
            description="Message matches common phishing patterns (combines multiple risk factors)"
        ))

    return signals


def classify_from_signals(signals: List[Signal]):
    if not signals:
        return (
            "green",
            0.1,
            "No clear phishing indicators were detected.",
            "The message looks safe. Avoid clicking unknown links anyway.",
            [],
            0,  # severity_score
        )

    # Calculate total severity score
    severity_score = sum(s.severity for s in signals)

    # Extract signal codes for combo detection
    signal_codes = [s.code for s in signals]

    # HARD PHISHING RULE (override all other logic)
    # If message has: payment + suspicious link + tone/identity issue = RED
    has_payment = any(code in signal_codes for code in ["payment_request"])
    has_suspicious_link = any(code in signal_codes for code in ["shortened_link", "suspicious_link"])
    has_tone_identity_issue = any(code in signal_codes for code in ["social_tone_mismatch", "identity_target_mismatch"])

    if has_payment and has_suspicious_link and has_tone_identity_issue:
        return (
            "red",
            0.90,
            "🚨 HIGH-RISK PHISHING: Informal tone + payment request + suspicious link detected. "
            "This is a classic phishing pattern.",
            "⛔ DO NOT click the link. DO NOT make any payment. Delete this message immediately.",
            [],
            severity_score,
        )

    # NEW THRESHOLDS:
    # 0-2: green (safe)
    # 3-6: orange (needs follow-up)
    # ≥7: red (high-risk)

    if severity_score >= 7:
        return (
            "red",
            0.85,
            "Multiple strong phishing indicators detected with high severity.",
            "Do NOT click any links. Do NOT provide any information. Delete the message.",
            [],
            severity_score,
        )

    elif 3 <= severity_score <= 6:
        return (
            "orange",
            0.65,
            "Several suspicious indicators detected. This needs verification.",
            "Let's verify a few details before deciding.",
            [
                "Have you recently used this service or company?",
                "Were you expecting this message?",
            ],
            severity_score,
        )

    else:  # severity_score 1-2
        return (
            "green",
            0.25,
            "Minor indicators detected, but nothing alarming.",
            "The message appears mostly safe, but always be cautious with links.",
            [],
            severity_score,
        )

# -------------------------------
# LLM Routing Assistant
# -------------------------------

def llm_assist_initial_routing(sms_text: str, signals: List[Signal], language: str = "he") -> dict:
    """
    LLM-based routing assistant that helps decide the initial classification path.

    Args:
        sms_text: The sanitized SMS message
        signals: List of heuristic signals detected
        language: Language code (default "he" for Hebrew)

    Returns:
        dict with:
            - suggested_label: "green" | "orange" | "red"
            - confidence: float between 0 and 1
            - rationale: short explanation
    """

    # Build system prompt
    system_prompt = (
        "You are an expert SMS phishing classifier.\n\n"

        "You will receive:\n"
        "- Full SMS text (usually in Hebrew)\n"
        "- List of heuristic signals detected by the rule engine (code + severity + description)\n\n"

        "IMPORTANT: Many messages will be in Hebrew. You must correctly interpret Hebrew text, "
        "slang, and business language.\n\n"

        "Your task:\n"
        "Decide if the SMS is likely:\n"
        "- green  = legitimate / low risk\n"
        "- orange = suspicious / unclear, needs more information\n"
        "- red    = very likely phishing / fraud attempt\n\n"

        "Be STRICT when you see:\n"
        "- Informal or slang greeting that does not match an official organization\n"
        "- Payment / fee / fine / credit card details requests\n"
        "- External or shortened links\n"
        "- Urgency or threat language\n"
        "- Identity mismatch (no name where a service would usually use the customer's name)\n\n"

        "You should take the existing signals seriously but you are allowed to override them "
        "if the overall message clearly suggests the opposite.\n\n"

        "CRITICAL: You MUST output a single, machine-friendly JSON object with these exact fields:\n"
        "{\n"
        '  "suggested_label": "green" | "orange" | "red",\n'
        '  "confidence": <number between 0 and 1>,\n'
        '  "rationale": "<short explanation>"\n'
        "}\n\n"

        "The answer must be VALID JSON ONLY, no additional text before or after."
    )

    # Build signals summary for user message
    signals_summary = [
        {
            "code": s.code,
            "severity": s.severity,
            "description": s.description
        }
        for s in signals
    ]

    # Build user message (question in Hebrew)
    user_message = (
        "האם ההודעה הבאה נראית כמו ניסיון פישינג או הודעה לגיטימית?\n\n"
        f"**תוכן ההודעה:**\n{sms_text}\n\n"
        f"**אותות חשד שזוהו:**\n{json.dumps(signals_summary, ensure_ascii=False, indent=2)}"
    )

    try:
        completion = client.chat.completions.create(
            model=INITIAL_LLM_MODEL_NAME,
            temperature=0.2,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
        )

        content = completion.choices[0].message.content
        result = json.loads(content)

        # Validate and extract fields with defaults
        suggested_label = result.get("suggested_label", "orange")
        if suggested_label not in ["green", "orange", "red"]:
            suggested_label = "orange"

        confidence = result.get("confidence", 0.5)
        if not isinstance(confidence, (int, float)) or confidence < 0 or confidence > 1:
            confidence = 0.5

        rationale = result.get("rationale", "LLM analysis completed")

        return {
            "suggested_label": suggested_label,
            "confidence": float(confidence),
            "rationale": str(rationale)
        }

    except Exception as e:
        # On error, default to orange with low confidence
        return {
            "suggested_label": "orange",
            "confidence": 0.5,
            "rationale": f"LLM routing error: {str(e)}"
        }

# -------------------------------
# LLM Decision Function (for orange cases)
# -------------------------------

def llm_decide_final_label(message: str,
                           signals: list[dict],
                           answers: list[dict],
                           language: str = "he") -> dict:
    """
    LLM produces final_label, final_score, explanation, recommendation.
    """

    system_prompt = (
        "You are an expert fraud analyst specializing in SMS phishing detection. "
        "Given the SMS text, heuristic signals, and user's follow-up answers, "
        "decide whether the message is phishing (red), suspicious (orange), or safe (green).\n\n"

        "SIGNAL MEANINGS:\n"
        "- social_tone_mismatch: Informal/slang tone (e.g., 'היי גבר', 'אחי') in supposedly official message\n"
        "- identity_target_mismatch: No personal name when message should be personalized\n"
        "- payment_request: Mentions payment, fee, fine, or debt\n"
        "- shortened_link/suspicious_link: URL shortener or random-looking domain\n"
        "- urgent_language: Threatening or time-pressure language\n"
        "- semantic_danger_pattern: Payment + suspicious link combination\n"
        "- known_phishing_style_match: Matches common phishing patterns\n"
        "- linguistic_anomaly: Poor grammar, spelling, or structure\n"
        "- distribution_mismatch: Inconsistent format for message type\n\n"

        "CRITICAL: Be VERY STRICT when you see this combination:\n"
        "1. Informal/slang tone towards the user\n"
        "2. Request for payment/fee/fine\n"
        "3. External or shortened link\n"
        "This combination is VERY LIKELY PHISHING and should receive 'red' verdict "
        "unless there is EXTREMELY STRONG evidence to the contrary.\n\n"

        "In your explanation, reference the specific signals you used (e.g., 'informal tone', "
        "'payment request', 'shortened link', 'no use of your name').\n\n"

        "Respond with STRICT JSON only."
    )

    user_payload = {
        "message": message,
        "signals": signals,
        "answers": answers,
        "metadata": {
            "labels": ["green", "orange", "red"],
            "language": language
        }
    }

    completion = client.chat.completions.create(
        model=MODEL_NAME,
        temperature=0.2,
        messages=[
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": (
                    "Analyze the following JSON and return a JSON object with keys: "
                    "`final_label`, `final_score`, `final_explanation`, "
                    "`final_recommendation`, `used_signals`.\n\n"
                    + json.dumps(user_payload, ensure_ascii=False)
                ),
            },
        ],
    )

    content = completion.choices[0].message.content
    return json.loads(content)

# -------------------------------
# Routes
# -------------------------------

@app.get("/")
def root():
    return {"status": "ok"}

@app.post("/api/analyze_sms", response_model=AnalyzeResponse)
def analyze_sms(req: AnalyzeRequest):
    # Normalize the raw SMS text
    normalized_message = sanitize_message(req.message)

    # Detect heuristic signals
    signals = detect_signals(normalized_message)

    # Get heuristic classification with severity score
    heuristic_label, heuristic_score, explanation, recommendation, follow_up_questions, severity_score = classify_from_signals(signals)

    # Decide whether to call LLM routing assistant
    # Skip LLM for very clear cases to save cost and latency
    llm_result = None
    should_call_llm = False

    if severity_score <= 2:
        # Very low risk - skip LLM, keep green
        should_call_llm = False
    elif severity_score >= 9:
        # Very high risk - skip LLM, keep red
        should_call_llm = False
    else:
        # Mid-range (3-8) - ambiguous, call LLM
        should_call_llm = True

    # Call LLM routing assistant if needed
    if should_call_llm and signals:
        llm_result = llm_assist_initial_routing(
            sms_text=normalized_message,
            signals=signals,
            language=req.language
        )

    # Merge heuristic and LLM results
    final_label = heuristic_label
    final_score = heuristic_score
    final_explanation = explanation
    final_recommendation = recommendation
    final_follow_up_questions = follow_up_questions

    if llm_result:
        # Apply merging strategy based on LLM confidence
        llm_confidence = llm_result["confidence"]
        llm_label = llm_result["suggested_label"]

        if llm_confidence < 0.6:
            # Low LLM confidence - prefer heuristic, but apply safety checks
            signal_codes = [s.code for s in signals]
            has_payment = "payment_request" in signal_codes
            has_link = any(code in signal_codes for code in ["shortened_link", "suspicious_link", "external_link"])

            if heuristic_label == "green" and has_payment and has_link:
                # Upgrade to orange at minimum for safety
                final_label = "orange"
                final_score = 0.55
                final_explanation = "Several risk factors detected. LLM-assisted analysis suggests caution."
                final_recommendation = "Let's verify a few details before deciding."
                final_follow_up_questions = [
                    "Have you recently used this service or company?",
                    "Were you expecting this message?",
                ]
            else:
                # Keep heuristic result
                final_label = heuristic_label

        elif llm_confidence >= 0.8:
            # High LLM confidence - allow LLM to override
            if llm_label == "red":
                # LLM strongly suggests red - override to red
                final_label = "red"
                final_score = max(0.85, llm_confidence)
                final_explanation = f"LLM-assisted analysis detected high phishing risk. {llm_result['rationale']}"
                final_recommendation = "Do NOT click any links. Do NOT provide any information. Delete the message."
                final_follow_up_questions = []

            elif llm_label == "green" and heuristic_label in ["orange"]:
                # LLM strongly suggests green, heuristic was borderline
                # Check for hard rules before allowing green
                signal_codes = [s.code for s in signals]
                has_hard_rule = any(code in signal_codes for code in ["semantic_danger_pattern", "known_phishing_style_match"])

                if not has_hard_rule:
                    final_label = "green"
                    final_score = 0.3
                    final_explanation = f"LLM-assisted analysis suggests message is legitimate. {llm_result['rationale']}"
                    final_recommendation = "Message appears safe, but always exercise caution with links."
                    final_follow_up_questions = []

            elif llm_label == "orange":
                # LLM suggests orange - use interactive follow-up
                final_label = "orange"
                final_score = 0.65
                final_explanation = f"LLM-assisted analysis indicates uncertainty. {llm_result['rationale']}"
                final_recommendation = "Let's verify a few details before deciding."
                final_follow_up_questions = [
                    "Have you recently used this service or company?",
                    "Were you expecting this message?",
                ]

        else:
            # Medium LLM confidence (0.6-0.8) - blend results
            if llm_label == "red" and heuristic_label != "red":
                # LLM leans red - upgrade to orange at minimum
                final_label = "orange"
                final_score = 0.70
                final_explanation = f"LLM-assisted analysis detected potential risks. {llm_result['rationale']}"
                final_recommendation = "Let's verify a few details before deciding."
                final_follow_up_questions = [
                    "Have you recently used this service or company?",
                    "Were you expecting this message?",
                ]
            elif llm_label == "orange":
                # LLM suggests orange - prefer interactive path
                final_label = "orange"
                final_score = 0.65
                final_explanation = f"LLM-assisted analysis indicates uncertainty. {llm_result['rationale']}"
                final_recommendation = "Let's verify a few details before deciding."
                final_follow_up_questions = [
                    "Have you recently used this service or company?",
                    "Were you expecting this message?",
                ]

    session_id = str(uuid.uuid4())

    # Store session data for follow-up LLM investigation
    SESSIONS[session_id] = {
        "message": normalized_message,
        "language": req.language,
        "signals": [s.model_dump() for s in signals],
    }

    return AnalyzeResponse(
        label=final_label,
        score=final_score,
        signals=signals,
        explanation=final_explanation,
        recommendation=final_recommendation,
        follow_up_questions=final_follow_up_questions,
        session_id=session_id,
    )

@app.post("/api/continue_investigation", response_model=ContinueResponse)
def continue_investigation(req: ContinueRequest):
    session = SESSIONS.get(req.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    answers = [a.model_dump() for a in req.answers]

    try:
        llm_result = llm_decide_final_label(
            message=session["message"],
            signals=session["signals"],
            answers=answers,
            language=session.get("language", "he"),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LLM error: {str(e)}")

    return ContinueResponse(
        final_label=llm_result["final_label"],
        final_score=llm_result["final_score"],
        final_explanation=llm_result["final_explanation"],
        final_recommendation=llm_result["final_recommendation"],
        used_signals=llm_result.get("used_signals", []),
    )
