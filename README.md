# 🩺 Sanjeevani Triage Copilot

> **AI-powered multilingual health triage assistant for community health workers, built with Google Gemma 4.**

**Sanjeevani Triage Copilot** is a multilingual (Hindi + English) symptom-triage decision-support system designed for **ASHA workers, ANMs, and frontline healthcare workers** in India. It helps classify patient symptoms into urgency levels and recommends the next appropriate action using **Google Gemma 4** together with a deterministic safety layer.

> ⚠️ **Disclaimer:** This is a **decision-support tool**, **not a medical diagnosis system**. It does not diagnose diseases. It only classifies symptom urgency and recommends appropriate next steps. Final medical decisions should always be made by qualified healthcare professionals.

---

# 🎯 Problem Statement

Community health workers are often the **first point of contact** for patients in rural and semi-urban India. They must quickly decide whether a patient:

- Requires immediate emergency care
- Should visit a clinic soon
- Can safely manage symptoms at home

Making these decisions consistently is difficult because of:

- Limited medical decision-support tools
- Language barriers
- Low-resource environments
- Limited internet connectivity
- High workload

Sanjeevani assists health workers by providing fast, structured, multilingual symptom triage while keeping human decision-making at the center.

---

# ✨ Key Features

- 🌍 Multilingual symptom input (Hindi + English + Hinglish)
- 🤖 Powered by Google Gemma 4
- 🛡️ Deterministic safety guardrail layer
- 📚 Guideline-based retrieval from structured medical rules
- 🚨 Automatic emergency override for red-flag symptoms
- ⚕️ Conservative fail-safe recommendations during API failures
- 💻 Lightweight Flask web application
- 📱 Mobile-friendly interface

---

# 🏗️ System Architecture
User Input
    (Hindi / English / Hinglish)
                 │
                 ▼
    Retriever (retriever.py)
    Keyword match against structured medical
guideline corpus (triage_rules.json)
│
▼
Gemma 4 Classification Engine
(gemma_client.py)
Structured JSON output using response_schema
│
▼
Deterministic Safety Guardrails
(guardrails.py)
Force-escalates emergency cases using
predefined red-flag symptom detection
│
▼
Flask Backend (app.py)
│
▼
HTML/CSS/JS Frontend
(templates/index.html)
---

# 🧠 How Gemma 4 Is Used

The application uses **Gemma 4 (gemma-4-31b-it)** through the **Google AI Studio API**.

Gemma receives:

- Patient symptom description
- Retrieved medical guideline context

Gemma returns:

- Structured urgency classification
- Recommended next action
- Human-readable explanation

Instead of generating free-form text, the application uses **Gemma's native structured output (`response_schema`)**, making responses predictable and easier to validate.

---

# 🛡️ Safety-First Design

The core design principle of this project is:

> **Patient safety always takes priority over AI predictions.**

Every request passes through **three independent safety layers**.

## 1️⃣ Guideline Retrieval

The patient's symptoms are matched against a structured guideline corpus (`triage_rules.json`) derived from:

- WHO IMCI Chart Booklet
- India NHM / ASHA Guidelines

The retrieved context is sent to Gemma to improve grounding.

---

## 2️⃣ Gemma 4 Classification

Gemma performs multilingual symptom understanding and classifies the urgency level using structured output.

---

## 3️⃣ Deterministic Guardrail Override

After Gemma responds, the prediction is verified using a **pure Python safety layer**.

This layer:

- Does **not** call the LLM.
- Searches for emergency keywords in Hindi and English.
- Immediately overrides the AI prediction if a red-flag symptom is detected.

Example red flags:

- Chest pain
- Difficulty breathing
- Severe bleeding
- Unconsciousness
- Convulsions
- High-risk emergency symptoms

Even if Gemma predicts **Clinic Visit**, the guardrail automatically changes the result to **Emergency** whenever necessary.

---

# 🔄 Fail-Safe Behaviour

If the Google AI Studio API is unavailable:

- The application never guesses.
- A conservative **Visit Clinic** recommendation is returned.
- The deterministic guardrail still evaluates the patient's symptoms.
- Emergency cases continue to be escalated correctly.

This ensures patient safety even during API outages.

---

# 📚 Medical Knowledge Base

The retrieval layer is based on structured medical guidance inspired by:

- WHO IMCI (Integrated Management of Childhood Illness)
- National Health Mission (NHM)
- ASHA Training Guidelines
- Community health referral recommendations

The knowledge base is stored locally inside:
---

# 💻 Tech Stack

| Component | Technology |
|------------|------------|
| AI Model | Google Gemma 4 (gemma-4-31b-it) |
| API | Google AI Studio API |
| Backend | Flask |
| Frontend | HTML, CSS, JavaScript |
| Language | Python |
| Retrieval | Keyword-based Retrieval |
| Safety Layer | Deterministic Python Guardrails |

---

# 📂 Project Structure
sanjeevani/
│
├── app.py
├── gemma_client.py
├── guardrails.py
├── pipeline.py
├── retriever.py
├── triage_rules.json
├── requirements.txt
├── .env.example
├── README.md
│
└── templates/
└── index.html
---

# 🚀 Installation

## Clone the repository

```bash
git clone https://github.com/kavinash-47/sanjeevani-triage-copilot.git
cd sanjeevani-triage-copilot
```

## Install dependencies

```bash
pip install -r requirements.txt
```

## Configure environment variables

Create a `.env` file using `.env.example`.

```env
GOOGLE_API_KEY=YOUR_GOOGLE_AI_STUDIO_API_KEY
MODEL_NAME=gemma-4-31b-it
```

## Run the application

```bash
python app.py
```

Open: http://127.0.0.1:5000
---

# 📷 Screenshots

> Screenshots will be added before final submission.

---

# 🎥 Demo Video

> Demo video will be added before final submission.

---

# ⚠️ Known Limitations

- Validated primarily for Hindi (Devanagari), English, and Hinglish.
- Romanized Hindi has partial support.
- Retrieval uses keyword matching rather than embeddings.
- Designed for transparency and explainability over retrieval complexity.
- Future versions may support larger multilingual medical corpora using embedding-based retrieval.

---

# 🔮 Future Improvements

- Voice input for ASHA workers
- Regional Indian language support
- Offline inference
- Medical image support
- GPS-enabled hospital recommendations
- Better retrieval using vector embeddings
- Integration with government healthcare systems

---

# 📜 References

- WHO IMCI (Integrated Management of Childhood Illness)
- National Health Mission (NHM)
- ASHA Training Guidelines
- Google Gemma 4 Documentation

---

# 👨‍💻 Built For

**Build with Gemma 4 | AI Durg Hackathon**

**Track:** Sanjeevani – Multilingual Health Triage

Built using **Google Gemma 4** to improve accessible healthcare decision support for frontline workers.