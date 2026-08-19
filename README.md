# Third-Party Risk Management Orchestrator

This project is a small serverless AWS prototype that automates the first pass of a third-party security review.

It takes vendor intake data, validates the request, calculates an explainable risk score, identifies required reviews and evidence, stores an assessment record in DynamoDB, and preserves human review for high-risk vendors.

## Architecture

Current flow:

```text
Business user in Slack
-> /vendor-intake modal
-> API Gateway
-> Lambda intake handler
-> Slack signature validation
-> risk engine
-> policy/risk_rules.json
-> DynamoDB assessment record
-> security review notification in #tprm-security-reviews
```

Core services:

- API Gateway HTTP API
- AWS Lambda with Python
- DynamoDB
- CloudWatch Logs
- IAM
- Terraform

## Key Files

```text
examples/high-risk-ai.json
examples/low-risk.json
policy/risk_rules.json
src/intake/handler.py
src/risk_engine/handler.py
terraform/api_gateway.tf
terraform/dynamodb.tf
terraform/iam.tf
terraform/lambda.tf
```

## Governance Logic

Risk scoring rules are stored outside the Python application code in:

```text
policy/risk_rules.json
```

This demonstrates a governance-as-configuration pattern. The Python risk engine reads the policy file and applies the rules, but the scoring values, risk drivers, required reviews, and required evidence are not hardcoded directly into the scoring loop.

High-risk assessments are marked:

```text
HUMAN_REVIEW_REQUIRED
```

This is intentional. The system supports risk decisions but does not automatically approve or reject material third-party risk.

## Lab Permissions Note

This project currently uses broad IAM permissions for the Terraform deployment user because it is a short learning lab.

The IAM user used for deployment was granted broad managed policies such as:

```text
AmazonDynamoDBFullAccess
AWSLambda_FullAccess
CloudWatchLogsFullAccess
IAMFullAccess
AmazonAPIGatewayAdministrator
```

An additional broad inline API Gateway policy was also used when API Gateway v2 stage creation was blocked:

```json
{
  "Effect": "Allow",
  "Action": "apigateway:*",
  "Resource": "*"
}
```

This is overpermissioned for enterprise use.

For a production or enterprise implementation, this should be replaced with a dedicated Terraform deployment role, scoped permissions, permission boundaries, and least-privilege policies limited to the specific project resources.

The Lambda execution role itself is more tightly scoped. It only needs to write assessment records to DynamoDB and write CloudWatch logs.

## Troubleshooting Notes

### AWS Profile Confusion

Terraform used whichever AWS CLI profile was active in the PowerShell terminal.

Fix:

```powershell
$env:AWS_PROFILE="tprm-project"
aws sts get-caller-identity
```

The `Arn` must show the intended lab IAM user before running Terraform.

### DynamoDB Permission Errors

Initial Terraform runs failed because the deployment user lacked permissions such as:

```text
dynamodb:CreateTable
dynamodb:DescribeTable
```

For the lab, `AmazonDynamoDBFullAccess` was attached.

Later, Slack modal idempotency added a runtime read-before-confirm pattern using DynamoDB `GetItem`. The Lambda execution role needed:

```text
dynamodb:GetItem
```

This remains least-privilege for the runtime role because it is scoped to the assessment table.

### Lambda Packaging Issue

The first Lambda deployment failed with:

```text
No module named 'yaml'
```

Root cause: the Lambda zip did not include the PyYAML dependency.

Security improvement: the project switched from YAML policy rules to JSON policy rules so the risk engine can use Python's built-in `json` library and avoid packaging a third-party dependency.

### Antivirus/Supply Chain Alert

Norton flagged one of the downloaded dependency package files during Lambda packaging.

Response:

- stopped using the downloaded dependency package
- deleted the old build artifacts
- switched from `risk_rules.yaml` to `risk_rules.json`
- rebuilt a clean Lambda zip containing only project source and policy files

This is a useful supply-chain security lesson: every dependency adds review burden.

### API Gateway Permission Errors

Terraform hit several API Gateway v2 permission errors, including:

```text
apigateway:POST
apigateway:GET
```

The AWS managed API Gateway policy did not fully unblock the lab workflow, so a broader temporary inline policy was added for the deployment user.

### Slack Slash Command Timeout

When testing `/vendor-intake`, Slack returned:

```text
/vendor-intake failed because the app did not respond.
```

Likely cause:

```text
Slack slash commands require a fast HTTP 200 response. The first failing version did not handle API Gateway's base64-encoded Slack form body correctly, so Slack did not receive a successful response.
```

Current fix:

```text
The handler decodes API Gateway base64 request bodies, verifies the Slack signature, opens the modal synchronously, and returns within Slack's response window.
```

Relevant code:

```text
src/intake/handler.py
```

If this issue returns, check:

```text
CloudWatch -> Log groups -> /aws/lambda/tprm-dev-intake -> latest log stream
```

Also verify:

```text
Socket Mode is disabled.
Slash command Request URL points to /dev/slack/intake.
Interactivity Request URL points to /dev/slack/intake.
The app was reinstalled after changing commands/scopes.
SLACK_SIGNING_SECRET matches the Slack app.
SLACK_BOT_TOKEN starts with xoxb- and belongs to the installed app.
```

### Malformed Slack Webhook Terraform Variable

CloudWatch showed:

```text
Slack notification failed: URL error: unknown url type: slack_webhook_url=https
```

Root cause:

```text
The Lambda environment variable contained the literal prefix slack_webhook_url= inside the value.
```

Correct Terraform syntax:

```powershell
terraform apply `
  -var "slack_webhook_url=https://hooks.slack.com/services/..." `
  -var "slack_bot_token=xoxb-..." `
  -var "slack_signing_secret=..."
```

Incorrect Terraform syntax:

```powershell
terraform apply `
  -var "slack_webhook_url=slack_webhook_url=https://hooks.slack.com/services/..."
```

Terraform now validates that the Slack webhook value starts with:

```text
https://hooks.slack.com/services/
```

### CloudWatch CLI SSL Issue

While trying to fetch Lambda logs from PowerShell, the AWS CLI returned:

```text
SSL validation failed for https://logs.us-east-1.amazonaws.com/
certificate verify failed: unable to get local issuer certificate
```

This appears to be a local certificate trust issue with the AWS CLI environment, not an application failure.

Workaround used:

```text
Use the AWS Console to inspect CloudWatch logs.
```

Potential local fixes:

```text
Update AWS CLI / Python certificate bundle.
Check corporate or antivirus TLS inspection.
Configure AWS_CA_BUNDLE if a trusted local CA bundle is required.
```

### PowerShell JSON Quoting

AWS CLI commands with inline JSON can fail in PowerShell because quotes are stripped or escaped unexpectedly.

Working example:

```powershell
aws dynamodb get-item --table-name tprm-dev-assessments --key '{\"assessment_id\":{\"S\":\"ASSESSMENT_ID_HERE\"}}' --region us-east-1
```

Alternative: write JSON to a file and use `file://`.

### Malformed Lambda Test Event

A PowerShell-generated test event accidentally included file metadata such as:

```text
PSPath
PSProvider
ReadCount
```

instead of passing only the intake JSON body.

Fix: create an API Gateway-shaped event where `body` is a JSON string.

## Current Status

Completed:

- local risk engine
- configurable JSON risk policy
- intake validation
- DynamoDB table
- deployed Lambda
- Lambda writes assessment records to DynamoDB
- API Gateway Terraform resources
- HTTP POST endpoint tested successfully
- Slack high-risk notification tested successfully
- Slack modal intake tested successfully
- Business intake channel to security review channel flow tested successfully
- Slack modal submission idempotency added

Next:

- add concise threat model and controls documentation
- rotate exposed lab Slack webhook if it appeared in screenshots or terminal history

## Current AWS Inventory

Region:

```text
us-east-1
```

AWS account used during testing:

```text
ACCOUNT_ID
```

Terraform-managed resources currently enabled:

```text
DynamoDB table: tprm-dev-assessments
Lambda function: tprm-dev-intake
Lambda execution role: tprm-dev-intake-lambda-role
Lambda inline role policy: tprm-dev-intake-lambda-policy
CloudWatch log group: /aws/lambda/tprm-dev-intake
API Gateway HTTP API: tprm-dev-intake-api
API Gateway route: POST /vendor-intake
API Gateway route: POST /slack/intake
API Gateway stage: dev
Lambda permission: AllowInvokeFromApiGateway
```

Current API endpoint:

```text
https://xf8frkfrxe.execute-api.us-east-1.amazonaws.com/dev/vendor-intake
```

Current Slack intake endpoint:

```text
https://xf8frkfrxe.execute-api.us-east-1.amazonaws.com/dev/slack/intake
```

Slack notification secret:

```text
SLACK_WEBHOOK_URL is configured through the Terraform variable slack_webhook_url.
Do not commit the webhook URL to source control.
For this lab, pass it at apply time.
```

Deployment IAM user used from the local terminal:

```text
arn:aws:iam::ACCOUNT_ID:user/tprm-project
```

Broad lab permissions attached to the deployment IAM user:

```text
AmazonDynamoDBFullAccess
AWSLambda_FullAccess
CloudWatchLogsFullAccess
IAMFullAccess
AmazonAPIGatewayAdministrator
Inline policy: TPRMApiGatewayTerraformLabAccess or equivalent apigateway:* lab policy
```

These user permissions are for deployment convenience only. They should be removed or replaced with a scoped deployment role after the lab/demo.

## Cleanup Plan

To remove Terraform-managed AWS resources:

```powershell
cd G:\tprm-project\terraform
$env:AWS_PROFILE="tprm-project"
terraform destroy
```

Review the destroy plan, then type:

```text
yes
```

Expected Terraform-managed resources removed:

```text
tprm-dev-assessments
tprm-dev-intake
/aws/lambda/tprm-dev-intake
tprm-dev-intake-api
tprm-dev-intake-lambda-role
tprm-dev-intake-lambda-policy
API Gateway Lambda invoke permission
```

Manual cleanup after `terraform destroy`:

```text
Remove broad managed policies from IAM user tprm-project.
Remove the temporary inline apigateway:* lab policy.
Delete unused local AWS access keys if this IAM user is no longer needed.
Check CloudWatch Logs for any remaining log groups.
Check API Gateway, Lambda, and DynamoDB consoles for orphaned resources.
```

Do not delete the local `terraform.tfstate` file before cleanup. Terraform needs that state file to know what it created.

## Slack Webhook Configuration

Apply the Slack webhook URL without writing it into a tracked file:

```powershell
cd G:\tprm-project\terraform
terraform apply -var "slack_webhook_url=YOUR_WEBHOOK_URL"
```

The value is marked sensitive in Terraform output, but lab users should still treat Terraform state as sensitive because provider configuration and resource attributes can be stored there.

Enterprise implementation:

```text
Store the Slack webhook URL in AWS Secrets Manager or SSM Parameter Store.
Grant the Lambda execution role read access only to that specific secret.
Rotate the webhook if it is exposed.
```
