import json
import os
import urllib.request


SLACK_WEBHOOK_URL = os.environ.get("SLACK_WEBHOOK_URL", "")


def normalized_webhook_url():
    url = SLACK_WEBHOOK_URL.strip()
    if url.startswith("slack_webhook_url="):
        print("Slack webhook URL had variable-name prefix; removing prefix")
        url = url.removeprefix("slack_webhook_url=").strip()
    return url


def format_list(values):
    if not values:
        return "None"
    return ", ".join(values)


def build_message(record):
    assessment = record["assessment"]
    intake = record["intake"]

    return {
        "text": (
            f"Third-party risk assessment requires review: "
            f"{intake['vendor_name']} ({assessment['risk_tier']})"
        ),
        "blocks": [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": (
                        "*Third-Party Risk Assessment*\n"
                        f"*Vendor:* {intake['vendor_name']}\n"
                        f"*Status:* {record['status']}\n"
                        f"*Risk:* {assessment['risk_tier']} "
                        f"({assessment['risk_score']})\n"
                        f"*Assessment:* "
                        f"`{record.get('assessment_ref', record['assessment_id'])}`"
                    ),
                },
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": (
                        f"*Risk Drivers:* {format_list(assessment['risk_drivers'])}\n"
                        f"*Required Reviews:* "
                        f"{format_list(assessment['required_reviews'])}\n"
                        f"*Required Evidence:* "
                        f"{format_list(assessment['required_evidence'])}"
                    ),
                },
            },
        ],
    }


def send_assessment_notification(record):
    webhook_url = normalized_webhook_url()
    if not webhook_url:
        return False

    payload = json.dumps(build_message(record)).encode("utf-8")
    request = urllib.request.Request(
        webhook_url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    with urllib.request.urlopen(request, timeout=2) as response:
        return 200 <= response.status < 300
