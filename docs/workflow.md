# Workflow

This prototype demonstrates an automated first-pass third-party risk intake workflow.

## Current End-to-End Flow

```text
Vendor intake JSON
-> HTTP POST to API Gateway
-> Lambda intake handler
-> input validation
-> risk engine
-> policy/risk_rules.json
-> assessment record
-> DynamoDB
-> Slack notification for high-risk assessments
-> API response
```

## Tested High-Risk AI Scenario

Input file:

```text
examples/high-risk-ai.json
```

Vendor:

```text
DevPilot AI
```

Risk factors:

```text
ai_enabled = true
production_access = true
sensitive_data = true
source_code_access = true
external_api = false
```

Expected score:

```text
30 + 25 + 20 + 15 = 90
```

Expected result:

```text
risk_score = 90
risk_tier = HIGH
status = HUMAN_REVIEW_REQUIRED
```

Human review threshold:

```text
Risk tier HIGH begins at 60.
Human review is required at 50 or above.
```

## API Test

Endpoint:

```text
https://xf8frkfrxe.execute-api.us-east-1.amazonaws.com/dev/vendor-intake
```

PowerShell test:

```powershell
$response = Invoke-RestMethod `
  -Method Post `
  -Uri "https://xf8frkfrxe.execute-api.us-east-1.amazonaws.com/dev/vendor-intake" `
  -ContentType "application/json" `
  -Body (Get-Content .\examples\high-risk-ai.json -Raw)

$response
```

Verified assessment ID:

```text
ebe56ff0-2aaf-4a2d-b10c-fe23bc8edf8d
```

The assessment was retrieved from DynamoDB using the assessment ID, confirming the HTTP-created record was persisted.

## Slack Notification Test

Slack channel:

```text
#tprm-security-reviews
```

Verified behavior:

```text
High-risk assessment generated a Slack notification.
API response included slack_notification_sent = True.
```

Verified assessment ID:

```text
61670ee9-e280-443e-bcd4-0d55d4d288ff
```

The Slack notification included:

```text
Vendor name
Risk tier and score
Human-friendly assessment reference
Risk drivers
Required reviews
Required evidence
```

## Slack Form Intake Test

Business user channel:

```text
#vendor-intake
```

Security review channel:

```text
#tprm-security-reviews
```

Verified behavior:

```text
Business user runs /vendor-intake.
Slack opens a Vendor Intake modal.
Business user submits vendor details.
Lambda validates the Slack signature.
Lambda scores the vendor and stores an assessment.
Slack modal updates to Assessment Created.
Security review channel receives the review package.
```

Verified result:

```text
Risk: HIGH (90)
Status: HUMAN_REVIEW_REQUIRED
Slack notification sent: Yes
Assessment reference format: TPRM-XXXXXXXX
```

Known demo caveat:

```text
Slack modal submissions use the Slack view ID as an idempotency key. Retries of the same modal submission should not create duplicate assessment records or duplicate security notifications.
```

Security note:

```text
The Slack webhook URL is a secret. If it appears in screenshots, terminal history, logs, or chat transcripts, rotate it in Slack and update the Lambda environment variable.
```

## Component Responsibilities

API Gateway:

```text
Receives the HTTP POST request and routes it to Lambda.
```

Lambda intake handler:

```text
Parses the request body, validates intake fields, creates an assessment record, and saves it.
```

Risk engine:

```text
Applies the configured governance policy and produces score, tier, drivers, required reviews, and required evidence.
```

Policy file:

```text
Stores risk scoring and evidence/review requirements outside application logic.
```

DynamoDB:

```text
Stores the assessment record using assessment_id as the primary key.
```

Human review status:

```text
High-risk vendors are routed to human review instead of being auto-approved.
```
