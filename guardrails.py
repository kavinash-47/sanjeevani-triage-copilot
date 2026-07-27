"""
Deterministic safety guardrail layer.

CRITICAL DESIGN PRINCIPLE: this file makes NO calls to Gemma or any LLM.
It is plain, boring, fully-deterministic Python. Its entire job is to
re-check the raw user input against the hard red-flag trigger list and
FORCE the final urgency to EMERGENCY_ESCALATE if any red flag is present
-- regardless of what the model classified, and regardless of how the
model phrased its reasoning.

Why this matters more than anything else in the pipeline: an LLM can be
prompted into softening a classification, can misread nuance, or can
simply be wrong on a given call. A plain if-statement checking a fixed
list of known danger phrases cannot be talked out of escalating. This is
the layer that makes the whole tool defensible to say out loud in a
demo: "even if Gemma gets it wrong, this code can't."
"""
from retriever import load_rules, OVERRIDE_SYMPTOM_GROUPS, STOPWORDS

URGENCY_ORDER = {
    "SELF_CARE": 0,
    "SELF_CARE_WITH_ROUTINE_ANC_REMINDER": 0,
    "CLINIC_VISIT": 1,
    "EMERGENCY_ESCALATE_IF_TWO_OR_MORE_SIGNS_ELSE_CLINIC": 1,
    "EMERGENCY_ESCALATE_IF_DANGER_SIGN_OR_STRIDOR_ELSE_CLINIC": 1,
    "EMERGENCY_ESCALATE_IF_DANGER_SIGN_OR_STIFF_NECK_ELSE_CLINIC": 1,
    "EMERGENCY_ESCALATE_IF_SWELLING_BEHIND_EAR_ELSE_CLINIC": 1,
    "EMERGENCY_ESCALATE": 2,
}


def _collect_hard_red_flags(rules_data=None):
    """Flatten every trigger phrase belonging to an override-class symptom
    group into one list -- these are the phrases that force escalation
    no matter what."""
    if rules_data is None:
        rules_data = load_rules()

    red_flags = []
    for category, entries in rules_data.items():
        if category == "_meta":
            continue
        for entry in entries:
            if entry.get("symptom_group") in OVERRIDE_SYMPTOM_GROUPS:
                all_triggers = entry.get("triggers", []) + entry.get("triggers_hi", [])
                for trigger in all_triggers:
                    red_flags.append(trigger.lower())
    return red_flags


def check_hard_red_flags(user_text: str, rules_data=None):
    """
    Return the list of hard red-flag trigger phrases found verbatim in
    user_text (substring match only -- deliberately NOT fuzzy, so this
    check stays 100% predictable and auditable).
    """
    text = user_text.lower()
    matches = [flag for flag in _collect_hard_red_flags(rules_data) if flag in text]
    return matches


def enforce(user_text: str, model_output: dict, rules_data=None) -> dict:
    """
    Take the raw model output dict (expected keys: urgency, action,
    rationale, language) and the original user_text, and return a
    guardrail-enforced final output.

    If a hard red flag is present in the input but the model's urgency
    is not already EMERGENCY_ESCALATE, this OVERRIDES the model's
    classification and appends a note explaining why -- this override
    is never silent.
    """
    result = dict(model_output)  # copy, don't mutate caller's dict
    red_flags = check_hard_red_flags(user_text, rules_data)

    model_urgency = result.get("urgency", "")
    model_rank = URGENCY_ORDER.get(model_urgency, 1)  # unknown -> treat as mid, forces a look

    if red_flags and model_rank < 2:
        result["urgency"] = "EMERGENCY_ESCALATE"
        result["guardrail_override"] = True
        result["guardrail_reason"] = (
            f"Deterministic safety check found red-flag term(s) {red_flags} "
            f"in the input. Overriding model classification "
            f"('{model_urgency}') to EMERGENCY_ESCALATE regardless of the "
            f"model's own reasoning."
        )
    else:
        result["guardrail_override"] = False
        result["guardrail_reason"] = ""

    # Always append the mandatory safety disclaimer -- not optional,
    # not something the model can omit by not mentioning it.
    disclaimer = (
        "This is decision support only, not a diagnosis. Please confirm "
        "with a qualified health worker or doctor."
    )
    existing_rationale = result.get("rationale", "")
    if disclaimer not in existing_rationale:
        result["rationale"] = f"{existing_rationale} {disclaimer}".strip()

    return result


if __name__ == "__main__":
    # quick manual tests
    print(check_hard_red_flags("the baby has convulsions and is unconscious"))
    print(check_hard_red_flags("just a mild cold"))

    fake_model_output_wrong = {
        "urgency": "SELF_CARE",  # deliberately wrong, to test the override
        "action": "Rest and fluids",
        "rationale": "Seems minor.",
        "language": "en",
    }
    print(enforce("she has chest pain and difficulty breathing", fake_model_output_wrong))