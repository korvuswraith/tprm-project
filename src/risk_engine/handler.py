import json
import sys
from pathlib import Path


REQUIRED_FIELDS = {
    "vendor_name": str,
    "business_purpose": str,
    "ai_enabled": bool,
    "production_access": bool,
    "sensitive_data": bool,
    "source_code_access": bool,
    "external_api": bool,
}

HUMAN_REVIEW_THRESHOLD = 50


def load_risk_rules():
    rules_path = Path(__file__).resolve().parents[2] / "policy" / "risk_rules.json"
    rules_document = json.loads(rules_path.read_text())
    return rules_document["risk_factors"]


def validate_intake(intake):
    errors = []

    for field, expected_type in REQUIRED_FIELDS.items():
        if field not in intake:
            errors.append(f"Missing required field: {field}")
        elif not isinstance(intake[field], expected_type):
            errors.append(f"Field {field} must be {expected_type.__name__}")

    if errors:
        raise ValueError("; ".join(errors))


def risk_tier(score):
    if score >= 60:
        return "HIGH"
    if score >= 30:
        return "MEDIUM"
    return "LOW"


def assess_vendor(intake):
    validate_intake(intake)

    risk_rules = load_risk_rules()
    score = 0
    drivers = []
    required_reviews = set()
    required_evidence = set()

    for field, rule in risk_rules.items():
        if intake.get(field) is True:
            score += rule["score"]
            drivers.append(rule["driver"])
            required_reviews.update(rule["required_reviews"])
            required_evidence.update(rule["required_evidence"])

    return {
        "vendor_name": intake.get("vendor_name"),
        "risk_score": score,
        "risk_tier": risk_tier(score),
        "risk_drivers": drivers,
        "required_reviews": sorted(required_reviews),
        "required_evidence": sorted(required_evidence),
        "human_review_required": score >= HUMAN_REVIEW_THRESHOLD,
    }


def lambda_handler(event, context):
    try:
        assessment = assess_vendor(event)
        return {
            "statusCode": 200,
            "body": json.dumps(assessment),
        }
    except ValueError as error:
        return {
            "statusCode": 400,
            "body": json.dumps({"error": str(error)}),
        }


def main():
    if len(sys.argv) != 2:
        print("Usage: python src/risk_engine/handler.py examples/high-risk-ai.json")
        sys.exit(1)

    intake_path = Path(sys.argv[1])
    try:
        intake = json.loads(intake_path.read_text())
        assessment = assess_vendor(intake)
        print(json.dumps(assessment, indent=2))
    except (json.JSONDecodeError, OSError, ValueError) as error:
        print(f"Error: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
