"""
End-to-end triage pipeline: retrieve -> Gemma 4 classify -> guardrail enforce.

Single entry point (triage()) so both the CLI demo and, later, the UI
call exactly one function and get a fully-processed, guardrail-safe
result -- no caller ever talks to Gemma or the retriever directly.
"""
from retriever import retrieve
from gemma_client import classify
from guardrails import enforce, check_hard_red_flags

# If the Gemma API call fails outright (network issue, quota, bad key),
# fail SAFE -- never fail open to SELF_CARE. CLINIC_VISIT is the
# conservative default: it costs a wasted visit at worst, versus a
# missed emergency at best-case-scenario-gone-wrong.
FAILSAFE_OUTPUT_TEMPLATE = {
    "urgency": "CLINIC_VISIT",
    "action": (
        "The triage assistant could not complete its assessment right now. "
        "As a precaution, please visit the nearest clinic or health worker "
        "for an in-person assessment."
    ),
    "rationale": "System error during classification -- defaulting to a safe, conservative recommendation rather than guessing.",
    "language": "en",
}


def triage(user_text: str, api_key: str = None) -> dict:
    """
    Run the full pipeline on a single piece of user input.
    Returns a dict with keys: urgency, action, rationale, language,
    guardrail_override, guardrail_reason, retrieved_context (for
    debugging/demo transparency -- you can hide this in the UI or show
    it as an "why did it say this" expandable panel, which is a nice
    trust-building UI touch for a live demo).
    """
    retrieved = retrieve(user_text)

    try:
        model_output = classify(user_text, retrieved, api_key=api_key)
    except Exception as e:
        # Fail-safe path: hard red flags still get checked even if
        # Gemma itself is unreachable, so a real emergency phrase still
        # escalates even during an API outage.
        model_output = dict(FAILSAFE_OUTPUT_TEMPLATE)
        model_output["_api_error"] = str(e)

    final = enforce(user_text, model_output)
    final["retrieved_context"] = [
        {"category": r["category"], "symptom_group": r["symptom_group"], "urgency": r["urgency"]}
        for r in retrieved
    ]
    return final


if __name__ == "__main__":
    import sys
    import json

    print("Sanjeevani triage pipeline -- CLI test mode")
    print("(Ctrl+C to quit)\n")
    while True:
        try:
            text = input("Patient/symptom description: ").strip()
            if not text:
                continue
            result = triage(text)
            print(json.dumps(result, indent=2, ensure_ascii=False))
            print()
        except KeyboardInterrupt:
            print("\nExiting.")
            sys.exit(0)