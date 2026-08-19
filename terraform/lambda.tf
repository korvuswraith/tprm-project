resource "aws_cloudwatch_log_group" "intake_lambda" {
  name              = "/aws/lambda/${var.project_name}-${var.environment}-intake"
  retention_in_days = 14

  tags = {
    Project     = var.project_name
    Environment = var.environment
    ManagedBy   = "terraform"
  }
}

resource "aws_lambda_function" "intake" {
  function_name = "${var.project_name}-${var.environment}-intake"
  role          = aws_iam_role.intake_lambda.arn
  handler       = "src.intake.handler.lambda_handler"
  runtime       = "python3.11"
  timeout       = 10
  memory_size   = 128

  filename         = "${path.module}/../build/lambda.zip"
  source_code_hash = filebase64sha256("${path.module}/../build/lambda.zip")

  environment {
    variables = {
      ASSESSMENTS_TABLE_NAME = aws_dynamodb_table.assessments.name
      SLACK_WEBHOOK_URL      = var.slack_webhook_url
      SLACK_BOT_TOKEN        = var.slack_bot_token
      SLACK_SIGNING_SECRET   = var.slack_signing_secret
    }
  }

  depends_on = [
    aws_cloudwatch_log_group.intake_lambda
  ]

  tags = {
    Project     = var.project_name
    Environment = var.environment
    ManagedBy   = "terraform"
  }
}
