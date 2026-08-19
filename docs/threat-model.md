# Threat Model

This threat model covers the current prototype of the Third-Party Risk Management Orchestrator.

## System Summary

The system receives vendor intake data over HTTP, scores the vendor using configurable risk rules, stores the assessment in DynamoDB, and sends Slack notifications for high-risk assessments.

Current flow:

```text
API Gateway
-> Lambda intake handler
-> risk engine
-> policy/risk_rules.json
-> DynamoDB
-> Slack notification
```

## Trust Boundaries

External requester to API Gateway:

```text
Untrusted input enters the system.
```

API Gateway to Lambda:

```text
AWS-managed service boundary.
```

Lambda to DynamoDB:

```text
Application writes persistent assessment records.
```

Lambda to Slack:

```text
Application sends review notifications to an external SaaS service.
```

Terraform user to AWS:

```text
Deployment identity can create and modify infrastructure.
```

## Threats And Controls

### Forged Or Unauthorized Intake Requests

Threat:

```text
An unauthorized user sends fake vendor intake requests to the public API endpoint.
```

Current control:

```text
Input is validated before scoring.
```

Gap:

```text
The API endpoint does not currently require authentication.
```

Future improvement:

```text
Add API authentication or restrict intake to verified Slack requests with Slack signature validation.
```

### Malicious Or Invalid Input

Threat:

```text
An attacker submits malformed JSON, missing fields, or unexpected data types.
```

Current control:

```text
The intake handler rejects invalid JSON and the risk engine rejects missing or incorrectly typed fields.
```

Future improvement:

```text
Add request size limits, stricter schema validation, and field length validation.
```

### Incorrect Automated Classification

Threat:

```text
The rules produce a risk tier that does not match real-world vendor risk.
```

Current control:

```text
The system returns risk drivers, required reviews, and required evidence so reviewers can understand the decision.
```

Future improvement:

```text
Add policy review, test cases for risk rules, and versioned scoring changes.
```

### Overreliance On Automation

Threat:

```text
Users treat the automated score as an approval decision.
```

Current control:

```text
High-risk assessments are marked HUMAN_REVIEW_REQUIRED.
```

Future improvement:

```text
Add explicit approval workflow states and require named reviewer attestation for material risk.
```

### Slack Webhook Leakage

Threat:

```text
The Slack webhook URL is exposed in screenshots, terminal history, logs, Terraform state, or source control.
```

Current control:

```text
The webhook URL is not hardcoded in source code and is passed through a sensitive Terraform variable.
```

Gap:

```text
Terraform state may still contain sensitive environment variable values.
```

Future improvement:

```text
Store the webhook in AWS Secrets Manager or SSM Parameter Store and grant Lambda read access only to that secret.
```

### Slack Notification Failure

Threat:

```text
Slack is unavailable, the webhook is revoked, or the channel integration breaks.
```

Current control:

```text
Slack notification is non-blocking. Assessments still score, store, and return even if Slack fails.
```

Future improvement:

```text
Add retry behavior, failure metrics, alarms, and a dead-letter process for failed notifications.
```

### Excessive IAM Permissions

Threat:

```text
The deployment IAM user can create or modify more AWS resources than necessary.
```

Current control:

```text
Broad permissions are documented as a lab exception.
```

Gap:

```text
The deployment user is overpermissioned for speed.
```

Future improvement:

```text
Use a dedicated Terraform deployment role with scoped permissions and permission boundaries.
```

### Lambda Runtime Overpermissioning

Threat:

```text
If Lambda is compromised, it could access more data or services than required.
```

Current control:

```text
The Lambda execution policy is scoped primarily to DynamoDB PutItem and CloudWatch logging.
```

Future improvement:

```text
Keep runtime IAM separate from deployment IAM and periodically review Lambda permissions.
```

### Sensitive Data In Logs

Threat:

```text
Vendor details or assessment data could be exposed in CloudWatch logs.
```

Current control:

```text
The code does not intentionally log full intake payloads.
```

Future improvement:

```text
Add structured logging that avoids sensitive fields, plus log retention and access review.
```

### DynamoDB Record Tampering

Threat:

```text
Assessment records are modified or deleted without authorization.
```

Current control:

```text
DynamoDB point-in-time recovery is enabled.
```

Future improvement:

```text
Restrict write access, add audit logging, and consider immutable event history for assessment status changes.
```

### Policy Rule Manipulation

Threat:

```text
Someone changes policy/risk_rules.json to lower scores or remove evidence requirements.
```

Current control:

```text
Rules are separated from application logic and can be reviewed as a distinct artifact.
```

Future improvement:

```text
Require pull request review, policy tests, and change approvals for rule updates.
```

## Residual Risk

This prototype is suitable for a portfolio demonstration and controlled lab environment. It is not production-ready until authentication, secret management, deployment permissions, monitoring, and formal approval workflows are hardened.

The most important governance control is preserved:

```text
The system does not automatically approve high-risk vendors.
```
