import json
import os
import hmac
import hashlib
import time
import urllib.parse
import urllib.request
import urllib.error
import base64
from datetime import datetime, timezone
from uuid import uuid4

import boto3
from botocore.exceptions import ClientError

from src.risk_engine.handler import assess_vendor
from src.slack_notifier.handler import send_assessment_notification


ASSESSMENTS_TABLE_NAME = os.environ.get("ASSESSMENTS_TABLE_NAME")
SLACK_BOT_TOKEN = os.environ.get("SLACK_BOT_TOKEN")
SLACK_SIGNING_SECRET = os.environ.get("SLACK_SIGNING_SECRET")


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
        },
        "body": json.dumps(body),
    }


def text_response(status_code, body=""):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "text/plain",
        },
        "body": body,
    }


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def save_assessment(record, prevent_overwrite=False):
    if not ASSESSMENTS_TABLE_NAME:
        return True

    dynamodb = boto3.resource("dynamodb")
    table = dynamodb.Table(ASSESSMENTS_TABLE_NAME)
    put_args = {"Item": record}
    if prevent_overwrite:
        put_args["ConditionExpression"] = "attribute_not_exists(assessment_id)"

    try:
        table.put_item(**put_args)
        return True
    except ClientError as error:
        if error.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return False
        raise


def get_assessment(assessment_id):
    if not ASSESSMENTS_TABLE_NAME:
        return None

    dynamodb = boto3.resource("dynamodb")
    table = dynamodb.Table(ASSESSMENTS_TABLE_NAME)
    result = table.get_item(Key={"assessment_id": assessment_id})
    return result.get("Item")


def notify_if_needed(record):
    if record["status"] != "HUMAN_REVIEW_REQUIRED":
        return False

    try:
        return send_assessment_notification(record)
    except urllib.error.HTTPError as error:
        print(f"Slack notification failed: HTTP {error.code}")
        return False
    except urllib.error.URLError as error:
        print(f"Slack notification failed: URL error: {error.reason}")
        return False
    except Exception as error:
        print(f"Slack notification failed: {type(error).__name__}: {error}")
        return False


def assessment_ref(seed):
    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()
    return f"TPRM-{digest[:8].upper()}"


def create_assessment_record(intake, source=None, idempotency_key=None):
    assessment = assess_vendor(intake)
    if idempotency_key:
        assessment_id = f"slack-{idempotency_key}"
        reference = assessment_ref(idempotency_key)
    else:
        assessment_id = str(uuid4())
        reference = f"TPRM-{assessment_id[:8].upper()}"

    record = {
        "assessment_id": assessment_id,
        "assessment_ref": reference,
        "created_at": utc_now(),
        "status": "HUMAN_REVIEW_REQUIRED"
        if assessment["human_review_required"]
        else "AUTO_TRIAGED",
        "intake": intake,
        "assessment": assessment,
    }
    if source:
        record["source"] = source

    saved = save_assessment(record, prevent_overwrite=bool(idempotency_key))
    if not saved:
        existing = get_assessment(assessment_id) or record
        existing["duplicate_submission"] = True
        existing["slack_notification_sent"] = False
        print(f"Duplicate Slack submission ignored: {assessment_id}")
        return existing

    record["slack_notification_sent"] = notify_if_needed(record)
    return record


def get_header(event, header_name):
    headers = event.get("headers") or {}
    header_name = header_name.lower()
    for key, value in headers.items():
        if key.lower() == header_name:
            return value
    return ""


def verify_slack_signature(event, raw_body):
    if not SLACK_SIGNING_SECRET:
        print("Slack signature verification failed: missing signing secret")
        return False

    timestamp = get_header(event, "x-slack-request-timestamp")
    signature = get_header(event, "x-slack-signature")
    if not timestamp or not signature:
        print("Slack signature verification failed: missing Slack headers")
        return False

    try:
        request_time = int(timestamp)
    except ValueError:
        print("Slack signature verification failed: invalid timestamp")
        return False

    if abs(time.time() - request_time) > 300:
        print("Slack signature verification failed: timestamp outside tolerance")
        return False

    base_string = f"v0:{timestamp}:{raw_body}".encode("utf-8")
    expected = "v0=" + hmac.new(
        SLACK_SIGNING_SECRET.encode("utf-8"),
        base_string,
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(expected, signature):
        print("Slack signature verification failed: signature mismatch")
        return False

    print("Slack signature verification succeeded")
    return True


def open_slack_modal(trigger_id):
    if not SLACK_BOT_TOKEN:
        return False

    view = {
        "type": "modal",
        "callback_id": "vendor_intake_submission",
        "title": {"type": "plain_text", "text": "Vendor Intake"},
        "submit": {"type": "plain_text", "text": "Submit"},
        "close": {"type": "plain_text", "text": "Cancel"},
        "blocks": [
            {
                "type": "input",
                "block_id": "vendor_name",
                "label": {"type": "plain_text", "text": "Vendor name"},
                "element": {
                    "type": "plain_text_input",
                    "action_id": "value",
                },
            },
            {
                "type": "input",
                "block_id": "business_purpose",
                "label": {"type": "plain_text", "text": "Business purpose"},
                "element": {
                    "type": "plain_text_input",
                    "action_id": "value",
                    "multiline": True,
                },
            },
            slack_boolean_input("ai_enabled", "AI-enabled vendor?"),
            slack_boolean_input("production_access", "Production access?"),
            slack_boolean_input("sensitive_data", "Sensitive data access?"),
            slack_boolean_input("source_code_access", "Source code access?"),
            slack_boolean_input("external_api", "External API integration?"),
        ],
    }

    payload = json.dumps({"trigger_id": trigger_id, "view": view}).encode("utf-8")
    request = urllib.request.Request(
        "https://slack.com/api/views.open",
        data=payload,
        headers={
            "Authorization": f"Bearer {SLACK_BOT_TOKEN}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    with urllib.request.urlopen(request, timeout=5) as response_body:
        result = json.loads(response_body.read().decode("utf-8"))
        if result.get("ok") is not True:
            print(f"Slack views.open failed: {result.get('error', 'unknown_error')}")
            return False

        print("Slack modal opened")
        return True


def slack_boolean_input(block_id, label):
    return {
        "type": "input",
        "block_id": block_id,
        "label": {"type": "plain_text", "text": label},
        "element": {
            "type": "radio_buttons",
            "action_id": "value",
            "options": [
                {
                    "text": {"type": "plain_text", "text": "Yes"},
                    "value": "true",
                },
                {
                    "text": {"type": "plain_text", "text": "No"},
                    "value": "false",
                },
            ],
        },
    }


def extract_slack_values(view_state):
    values = view_state["values"]
    return {
        "vendor_name": values["vendor_name"]["value"]["value"],
        "business_purpose": values["business_purpose"]["value"]["value"],
        "ai_enabled": slack_radio_bool(values, "ai_enabled"),
        "production_access": slack_radio_bool(values, "production_access"),
        "sensitive_data": slack_radio_bool(values, "sensitive_data"),
        "source_code_access": slack_radio_bool(values, "source_code_access"),
        "external_api": slack_radio_bool(values, "external_api"),
    }


def slack_radio_bool(values, block_id):
    selected = values[block_id]["value"]["selected_option"]
    return selected["value"] == "true"


def slack_submission_source(payload):
    user = payload.get("user") or {}
    team = payload.get("team") or {}
    view = payload.get("view") or {}
    return {
        "type": "slack_modal",
        "submission_id": view.get("id", "unknown"),
        "user_id": user.get("id", "unknown"),
        "team_id": team.get("id", "unknown"),
    }


def yes_no(value):
    return "Yes" if value else "No"


def slack_submission_response(record):
    assessment = record["assessment"]
    return {
        "response_action": "update",
        "view": {
            "type": "modal",
            "title": {"type": "plain_text", "text": "Assessment Created"},
            "close": {"type": "plain_text", "text": "Close"},
            "blocks": [
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": (
                            "*Vendor assessment created.*\n"
                            f"*Assessment:* `{record['assessment_ref']}`\n"
                            f"*Status:* {record['status']}\n"
                            f"*Risk:* {assessment['risk_tier']} "
                            f"({assessment['risk_score']})\n"
                            f"*Slack notification sent:* "
                            f"{yes_no(record['slack_notification_sent'])}"
                        ),
                    },
                }
            ],
        },
    }


def handle_slack_request(event):
    print("Handling Slack intake request")
    raw_body = event.get("body") or ""
    if event.get("isBase64Encoded"):
        raw_body = base64.b64decode(raw_body).decode("utf-8")
        print("Slack intake decoded base64 body")

    if not verify_slack_signature(event, raw_body):
        return text_response(401, "Invalid Slack signature")

    form = urllib.parse.parse_qs(raw_body)

    if "payload" in form:
        payload = json.loads(form["payload"][0])
        if payload.get("type") == "view_submission":
            print("Handling Slack modal submission")
            intake = extract_slack_values(payload["view"]["state"])
            submission_id = payload["view"]["id"]
            record = create_assessment_record(
                intake,
                source=slack_submission_source(payload),
                idempotency_key=submission_id,
            )
            print(f"Slack assessment created: {record['assessment_id']}")
            return response(200, slack_submission_response(record))
        return response(200, {})

    trigger_id = form.get("trigger_id", [""])[0]
    if not trigger_id:
        print("Slack intake failed: missing trigger_id")
        return text_response(400, "Missing Slack trigger_id")

    if open_slack_modal(trigger_id):
        print("Slack slash command acknowledged")
        return text_response(200, "")

    print("Slack slash command acknowledged but modal did not open")
    return text_response(200, "Unable to open vendor intake form.")


def handle_api_request(event):
    try:
        request_body = event.get("body", "{}")
        if isinstance(request_body, str):
            intake = json.loads(request_body)
        elif isinstance(request_body, dict):
            intake = request_body
        else:
            return response(400, {"error": "Request body must be a JSON object"})

        record = create_assessment_record(intake)
        return response(200, record)
    except json.JSONDecodeError:
        return response(400, {"error": "Request body must be valid JSON"})
    except ValueError as error:
        return response(400, {"error": str(error)})


def lambda_handler(event, context):
    route_key = event.get("routeKey", "")
    raw_path = event.get("rawPath", "")

    if route_key == "POST /slack/intake" or raw_path.endswith("/slack/intake"):
        return handle_slack_request(event)

    return handle_api_request(event)
