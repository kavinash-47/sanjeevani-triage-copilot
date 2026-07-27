"""
Keyword retriever over triage_rules.json.

Deliberately NOT embeddings/vector search: with a small, fixed set of
symptom categories, keyword matching is fast, has zero extra
infrastructure, and -- critically for a live demo -- is fully
explainable and debuggable in front of a judge. If you outgrow this
(hundreds of categories), swap this file for an embedding-based
retriever without touching anything else in the pipeline.
"""
import json
from pathlib import Path

RULES_PATH = Path(__file__).parent / "triage_rules.json"

# Common words that must never count as a "meaningful" match on their own.
# Without this filter, e.g. "mild cold and runny nose" can spuriously match
# a pregnancy-emergency trigger phrase just because both strings contain
# the word "and" -- a real bug caught during local testing, not a
# hypothetical one. Keep this list conservative; it only exists to strip
# function words, never symptom-relevant terms.
STOPWORDS = {
    "a", "an", "the", "of", "and", "or", "with", "in", "on", "at", "is",
    "are", "was", "were", "has", "have", "had", "to", "for", "it", "this",
    "that", "as", "if", "any", "no", "not", "does", "do", "her", "his",
    "she", "he", "i", "my",
    # Hindi function words -- same false-positive risk as the English set
    # above (e.g. "और" alone matched an unrelated pregnancy-danger trigger
    # during testing, purely because both strings contained "and").
    "और", "है", "के", "में", "से", "का", "की", "को", "पर", "न", "भी",
    "हैं", "था", "थी", "थे", "यह", "वह", "एक", "कि", "तो",
}

# Symptom groups that are designed to OVERRIDE every other classification
# (see the "note" fields in triage_rules.json). Raw keyword-overlap scores
# must never be trusted to rank these correctly on their own -- a generic
# match on a lower-priority rule can otherwise outscore a genuine red flag.
# This set is the deterministic tie-breaker on top of the keyword score.
OVERRIDE_SYMPTOM_GROUPS = {
    "general_danger_signs",
    "very_severe_disease_signs",
    "danger_signs",          # pregnancy_and_maternal
    "general_red_flags",     # adult_general
}


def load_rules():
    with open(RULES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def _flatten_rules(rules_data):
    """Turn the nested rules JSON into a flat list of (category, rule) pairs."""
    flat = []
    for category, entries in rules_data.items():
        if category == "_meta":
            continue
        for entry in entries:
            flat.append((category, entry))
    return flat


def retrieve(user_text: str, rules_data=None, top_k: int = 3):
    """
    Return the top_k rule entries whose trigger phrases best match user_text.
    Matching is simple substring/word-overlap scoring -- transparent and
    fast, which is exactly what you want to be able to explain live.
    """
    if rules_data is None:
        rules_data = load_rules()

    text = user_text.lower()
    scored = []

    for category, rule in _flatten_rules(rules_data):
        score = 0
        matched_triggers = []
        all_triggers = rule.get("triggers", []) + rule.get("triggers_hi", [])
        for trigger in all_triggers:
            trigger_lower = trigger.lower()
            # substring match (handles multi-word triggers like "chest pain")
            if trigger_lower in text:
                score += 2
                matched_triggers.append(trigger)
            else:
                # partial word-overlap fallback, stopwords excluded so
                # trivial shared function words can't manufacture a match
                trigger_words = set(trigger_lower.split()) - STOPWORDS
                text_words = set(text.split()) - STOPWORDS
                overlap = trigger_words & text_words
                if overlap:
                    score += len(overlap)
                    matched_triggers.append(trigger)

        # Require score >= 2: either one substring trigger match, or at
        # least two overlapping meaningful words. A single generic-word
        # overlap (e.g. just "severe") is too weak to surface as a result.
        if score >= 2:
            scored.append({
                "category": category,
                "symptom_group": rule.get("symptom_group"),
                "urgency": rule.get("urgency"),
                "action": rule.get("action"),
                "note": rule.get("note", ""),
                "matched_triggers": matched_triggers,
                "score": score,
            })

    # Sort by (is_override_category, keyword_score) so a matched red-flag
    # rule always sorts above a matched non-red-flag rule, regardless of
    # how many keywords happened to overlap on either side.
    scored.sort(
        key=lambda r: (r["symptom_group"] in OVERRIDE_SYMPTOM_GROUPS, r["score"]),
        reverse=True,
    )
    return scored[:top_k]


if __name__ == "__main__":
    # quick manual test
    samples = [
        "the baby is not able to breastfeed and seems very lethargic",
        "I have a mild cold and runny nose",
        "she is pregnant and has a severe headache with blurred vision",
    ]
    for s in samples:
        print(f"\nINPUT: {s}")
        for r in retrieve(s):
            print(f"  -> {r['category']} / {r['symptom_group']} "
                  f"(urgency={r['urgency']}, matched={r['matched_triggers']})")