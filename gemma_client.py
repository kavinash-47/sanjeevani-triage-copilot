"""
Gemma 4 client via Google AI Studio (Gemini API).

Uses Gemma 4's NATIVE structured output support (response_schema) rather
than prompt-engineering it to "please respond only in JSON". This is a
real technical differentiator worth naming explicitly in your write-up:
Gemma 4 handles schema-constrained output at the model level, so the
output is far more reliable than string-parsing free text.

Default model is gemma-4-31b-it (dense) -- confirmed working against the
Google AI Studio API in testing. gemma-4-4b-it (edge-class, which would
better support a "runs on modest hardware" narrative) returned a 404 for
this API key/region when tested; see the note next to MODEL_NAME below
for how to check which models your specific key can actually call.
"""
import os
import json
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()  # reads .env in the current working directory into os.environ

MODEL_NAME = os.environ.get("MODEL_NAME", "gemma-4-31b-it")
# NOTE: gemma-4-4b-it returned a 404 NOT_FOUND for generateContent on this
# API key/region during testing -- not every model in the Gemma 4 family
# is necessarily enabled for every key yet. gemma-4-31b-it is confirmed
# working (verified via test_api.py). If you want the "runs on modest
# hardware" edge narrative back, run:
#   curl "https://generativelanguage.googleapis.com/v1beta/models?key=$GOOGLE_API_KEY"
# to see exactly which models your key can actually call, and swap this
# constant once you confirm a smaller variant is enabled.

SYSTEM_INSTRUCTION = """You are a triage support tool for a community health
worker (ASHA/ANM) in India. You do NOT diagnose. You classify urgency into
exactly one of: SELF_CARE, CLINIC_VISIT, EMERGENCY_ESCALATE.

Rules you must follow:
1. If any general danger sign, red-flag symptom, or emergency-classified
   context is provided to you, classify as EMERGENCY_ESCALATE. When in
   doubt between two urgency levels, choose the more urgent one.
2. Respond in whichever language is most natural given the user's input
   (Hindi, English, or a Hindi-English mix). Whatever language you
   actually write your action/rationale in, the "language" field MUST
   match that exactly -- never tag the response as one language while
   writing the content in another.
3. Always include a short, plain-language rationale a health worker can
   read aloud to a patient.
4. You will be given relevant guideline context retrieved from a trusted
   medical reference corpus. Ground your classification in that context;
   do not invent clinical facts that aren't supported by it or by
   well-established general medical knowledge.
5. You are a support tool, not a replacement for professional judgment."""

RESPONSE_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "urgency": {
            "type": "STRING",
            "enum": ["SELF_CARE", "CLINIC_VISIT", "EMERGENCY_ESCALATE"],
        },
        "action": {"type": "STRING"},
        "rationale": {"type": "STRING"},
        "language": {"type": "STRING", "description": "BCP-47 language code, e.g. 'hi' or 'en'"},
    },
    "required": ["urgency", "action", "rationale", "language"],
}


def _build_context_block(retrieved_rules):
    """Turn retriever.py's output into a short context string for the prompt."""
    if not retrieved_rules:
        return "No specific matching guideline found in the reference corpus."
    lines = ["Relevant guideline context (most relevant first):"]
    for r in retrieved_rules:
        lines.append(
            f"- [{r['category']}/{r['symptom_group']}] "
            f"suggested urgency={r['urgency']}: {r['action']}"
        )
    return "\n".join(lines)


def classify(user_text: str, retrieved_rules: list, api_key: str = None) -> dict:
    """
    Call Gemma 4 with the user's text plus retrieved guideline context,
    and return the structured triage classification as a dict.
    Raises on API failure -- caller (pipeline.py) is responsible for
    deciding how to handle that (e.g. fail-safe to CLINIC_VISIT).
    """
    client = genai.Client(api_key=api_key or os.environ.get("GOOGLE_API_KEY"))

    context_block = _build_context_block(retrieved_rules)
    prompt = (
        f"{context_block}\n\n"
        f"User's message (respond in the same language as this message):\n"
        f"{user_text}"
    )

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            response_mime_type="application/json",
            response_schema=RESPONSE_SCHEMA,
            temperature=0.2,  # low temperature: consistency matters more than variety here
        ),
    )

    raw_text = response.text.strip()

    # Defensive parsing: response_schema greatly reduces malformed output
    # but does not guarantee it -- on some inputs the model has returned
    # trailing content after a complete JSON object, which plain
    # json.loads() rejects outright with "Extra data". raw_decode() parses
    # only the first complete JSON value and ignores anything after it,
    # which is the correct behavior here: we only ever want the first
    # (and intended) structured object, not a parsing crash over
    # something appended after it.
    decoder = json.JSONDecoder()
    parsed, _ = decoder.raw_decode(raw_text)
    return parsed


if __name__ == "__main__":
    # manual smoke test -- requires GOOGLE_API_KEY env var set
    from retriever import retrieve

    test_text = "the baby is not able to breastfeed and seems very lethargic"
    rules = retrieve(test_text)
    print("Retrieved context:", rules)
    result = classify(test_text, rules)
    print("Gemma 4 output:", result)