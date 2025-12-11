# SMS Guardian  
### AI-Powered SMS Phishing Detection System (LLM + Heuristics + Conversational Follow-Up)

SMS Guardian is an end-to-end anti-phishing system that analyzes incoming SMS messages and determines whether they are legitimate or fraudulent.  
The system combines **rule-based signal detection**, **LLM reasoning (OpenAI GPT-5.1-based)**, and an **interactive follow-up dialog** to confirm suspicious cases.

This project includes both a **FastAPI backend** and a **React (Vite) frontend** styled as an iPhone messaging interface, providing a realistic user experience.

---

## 🔒 Key Features

### 1. **Real-time SMS phishing detection**
- Detects linguistic anomalies, tone inconsistencies, suspicious greetings, payment requests, urgency language, and malicious links.
- Automatically normalizes messy SMS text (line breaks, hidden characters).

### 2. **Hybrid Detection Engine (Heuristics + LLM)**
- **Heuristic layer** identifies structured risk signals:
  - suspicious greeting ("Hi bro", "Hey man", etc.)
  - missing personal identity
  - payment/fine/fee requests
  - urgency or threats
  - shortened URLs (bit.ly, ilto.run, tinyurl, etc.)
  - abnormal grammar or structure
- **LLM reasoning layer** evaluates ambiguous (orange) cases and provides:
  - final classification (green/orange/red)
  - explanation
  - recommendations

### 3. **Interactive “Orange Flow”**
When the system is uncertain:
- User receives follow-up questions (e.g., “Are you expecting a package?”, “Did you drive on Highway 6?”)
- User answers inside the chat UI
- The LLM evaluates the answers and returns a **final verdict**

### 4. **iPhone-style UI**
A React interface replicating iMessage:
- Left side: incoming SMS (user → system)
- Right side: Guardian responses
- Smooth animations, bubble styling, and color-coded verdict indicators

---

## 🧠 Architecture Overview

