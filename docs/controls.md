# Controls

This prototype includes several basic controls that map to a small enterprise security workflow.

## Implemented Controls

Input validation:

```text
Required intake fields must be present and use the expected data types.
```

Explainable risk decisions:

```text
The system returns risk drivers, required reviews, and required evidence instead of only returning a risk tier.
```

Governance policy separation:

```text
Risk scoring rules live in policy/risk_rules.json rather than being embedded directly in the scoring loop.
```

Human oversight:

```text
Assessments with a score of 50 or above are marked HUMAN_REVIEW_REQUIRED.
```

Traceability:

```text
Each assessment receives an assessment_id and created_at timestamp.
```

DynamoDB persistence:

```text
The original intake and assessment result are stored together for later review.
```

Encryption at rest:

```text
DynamoDB server-side encryption is enabled.
```

Recovery:

```text
DynamoDB point-in-time recovery is enabled.
```

Logging:

```text
Lambda writes to a CloudWatch log group with 14-day retention.
```

Infrastructure as Code:

```text
AWS resources are managed with Terraform.
```

## Lab Exceptions

The Terraform deployment IAM user is overpermissioned for lab speed.

Current broad permissions include DynamoDB, Lambda, CloudWatch Logs, IAM, and API Gateway administration.

This is acceptable only for a short-lived learning environment. An enterprise version should use:

```text
Dedicated deployment role
Permission boundaries
Scoped Terraform permissions
Separate runtime and deployment identities
Change control for policy files
Centralized logging and alerting
```

## Future Controls

Slack request signature validation:

```text
Verify requests really came from Slack before accepting intake.
```

Slack webhook secret handling:

```text
The Slack webhook URL must not be committed to source control. In this lab it can be configured as a Lambda environment variable. In an enterprise implementation, store it in a managed secret store and restrict read access to the Lambda execution role.
```

Slack notification failure handling:

```text
Slack notification is non-blocking. If the webhook is missing, invalid, or unavailable, the assessment should still be scored, stored in DynamoDB, and returned to the API caller.
```

API authentication:

```text
Protect the intake endpoint before exposing it beyond a lab.
```

Policy integrity:

```text
Track changes to policy/risk_rules.json through version control and review.
```

Sensitive logging controls:

```text
Avoid logging sensitive vendor intake data.
```

Workflow orchestration:

```text
Use Step Functions to route LOW and HIGH risk assessments differently.
```
