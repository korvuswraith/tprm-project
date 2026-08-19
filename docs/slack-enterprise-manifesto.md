# Slack Enterprise Workflow Manifesto

This document explains how the Slack portion of the TPRM Orchestrator should be treated in a more enterprise-ready design.

The goal is not to make Slack the system of record. The goal is to make Slack a controlled intake and notification layer that supports the security review workflow.

## Core Principle

Slack is a workflow surface, not the authoritative record.

Slack can help users:

```text
submit intake
receive triage status
notify security reviewers
prompt human action
```

The system of record should remain:

```text
DynamoDB or another controlled backend record store
```

## Recommended Slack Channels

### Business Intake Channel

Example:

```text
#vendor-intake
```

Purpose:

```text
Business users can start the intake process with /vendor-intake.
```

Recommended visibility:

```text
Open to business users who are allowed to request vendor reviews.
```

What should appear here:

```text
Short confirmation messages
Assessment ID
High-level status
```

What should not appear here:

```text
Detailed security findings
Sensitive data access details
Reviewer notes
Risk acceptance decisions
```

### Security Review Channel

Example:

```text
#tprm-alerts
#security-reviews
```

Purpose:

```text
Notify security, privacy, architecture, and AI governance reviewers that a review is needed.
```

Recommended visibility:

```text
Restricted to the TPRM/security review team.
```

What should appear here:

```text
Vendor name
Assessment ID
Risk tier and score
Required reviews
Required evidence
Link or reference to the system record
```

Use caution before posting:

```text
Production access details
Source code access details
Sensitive data categories
Business justification text
Internal reviewer comments
```

### Private Reviewer Channels

Examples:

```text
#privacy-review
#ai-governance-review
#architecture-review
```

Purpose:

```text
Route specialized reviews only when needed.
```

Example:

```text
AI-enabled vendor -> notify AI governance reviewers
Sensitive data vendor -> notify privacy reviewers
Production access vendor -> notify architecture/security reviewers
```

This should eventually be controlled by workflow logic rather than manually maintained.

## Sensitive Intake Information

Even if the intake form looks simple, several fields can be sensitive.

### Vendor Name

Why it can be sensitive:

```text
May reveal upcoming tools, strategic projects, legal work, acquisitions, security tooling, or internal initiatives.
```

Example:

```text
An unreleased AI coding assistant evaluation may reveal engineering strategy.
```

### Business Purpose

Why it can be sensitive:

```text
May disclose internal workflows, business plans, security gaps, regulated activities, or confidential use cases.
```

Example:

```text
"Used by incident response team to analyze breach evidence."
```

### AI Enabled

Why it can be sensitive:

```text
May indicate use of AI in regulated, customer-facing, engineering, legal, HR, or security processes.
```

Concern:

```text
AI usage can trigger governance, privacy, data retention, model training, and regulatory review.
```

### Production Access

Why it can be sensitive:

```text
Reveals that a third party may have access to production systems or operational environments.
```

Concern:

```text
This can expose attack surface, operational dependency, and material risk.
```

### Sensitive Data Access

Why it can be sensitive:

```text
May indicate access to customer data, employee data, financial data, health data, confidential business data, or regulated information.
```

Concern:

```text
Should usually trigger privacy, legal, security, and contractual review.
```

### Source Code Access

Why it can be sensitive:

```text
Reveals that a third party may access proprietary code, repositories, secrets, CI/CD systems, or engineering workflows.
```

Concern:

```text
May trigger secure SDLC, IP protection, and software supply-chain review.
```

### External API Integration

Why it can be sensitive:

```text
May expose internal integrations, system dependencies, data flows, and integration patterns.
```

Concern:

```text
Can introduce authentication, authorization, rate limiting, and data exposure risks.
```

## Slack Posting Rules

### Safe To Post In Security Review Channel

Usually acceptable:

```text
Vendor name
Assessment ID
Risk tier
Risk score
Required review teams
Required evidence categories
Human review required status
```

### Use Caution

Post only in restricted channels or link to the system record:

```text
Detailed business purpose
Specific sensitive data categories
Production environment names
Repository names
Internal system names
Reviewer comments
Legal or contractual concerns
Exception rationale
```

### Do Not Post Broadly

Avoid posting in general/open channels:

```text
Secrets
Credentials
Access tokens
Webhook URLs
Customer names
Regulated data details
Confidential contract terms
Detailed vulnerability findings
```

## Enterprise-Quality Slack Intake

An enterprise-quality version should include the following.

### Controlled Channels

Requirements:

```text
Dedicated intake channel
Dedicated security review channel
Restricted reviewer channels
Clear channel ownership
Periodic membership review
```

### Slack Request Verification

Requirements:

```text
Validate Slack signing secret
Reject stale timestamps
Reject signature mismatches
Do not process unsigned requests
```

Current project status:

```text
Slack signature verification is implemented for slash command and modal submission requests.
```

### Secret Management

Requirements:

```text
Do not hardcode webhook URLs
Do not paste secrets into chat
Do not commit secrets
Rotate exposed webhooks
Use AWS Secrets Manager or SSM Parameter Store in enterprise
```

Current lab status:

```text
Secrets are passed through Terraform variables for lab speed.
Terraform state should be treated as sensitive.
```

### Data Minimization

Requirements:

```text
Post only what reviewers need in Slack
Store full intake details in the backend system
Use assessment IDs to reference detailed records
Avoid sensitive details in broad channels
```

Recommended Slack alert format:

```text
Vendor
Assessment ID
Risk tier
Required reviews
Required evidence
Human review status
```

Full details should be available in:

```text
DynamoDB record
future internal review portal
future GRC system integration
```

### Reviewer Workflow

Requirements:

```text
Assign review owner
Track review status
Capture decision notes
Record who approved or rejected risk
Preserve evidence requests
Escalate overdue reviews
```

Slack can notify, but final decisions should be stored in the system of record.

## Recommended Channel For This Lab

Create a restricted channel:

```text
#tprm-security-reviews
```

Purpose:

```text
Security reviewers see new submitted assessments that require review.
```

Recommended content:

```text
Vendor name
Human-friendly assessment reference
Risk tier and score
Required reviews
Required evidence
Whether human review is required
```

Keep `#tprm-alerts` as a technical alert/test channel if helpful, but use `#tprm-security-reviews` for the business-facing demo.

### Auditability

Requirements:

```text
Record who submitted the intake
Record when it was submitted
Record assessment ID
Record risk result
Record policy version used
Record reviewer decisions
Record status changes
```

Slack messages alone are not enough for audit evidence.

### Failure Handling

Requirements:

```text
Slack notification failure should not break assessment creation
Modal submission errors should be visible to the user
Failures should be logged without exposing secrets
Repeated failures should trigger alerts
```

Current project status:

```text
Slack notification failure is non-blocking.
Assessment creation can continue even if Slack notification fails.
```

## Real-World Target State

An enterprise-ready Slack workflow would look like this:

```text
Business user runs /vendor-intake
-> Slack modal collects minimum necessary information
-> Lambda validates Slack signature
-> Backend validates intake schema
-> Risk engine applies versioned policy
-> Assessment record is stored
-> Security channel receives summary notification
-> Specialized reviewers are routed as needed
-> Human reviewer makes final decision
-> Decision and evidence are stored in the system of record
```

## Project Positioning

This prototype should be described as:

```text
An enterprise-inspired Slack intake and AWS serverless automation workflow for third-party risk triage.
```

It should not be described as:

```text
A production-ready TPRM platform.
```

The strongest portfolio message is:

```text
I built the core workflow, documented the lab shortcuts, identified sensitive data concerns, and described what enterprise hardening would require.
```
