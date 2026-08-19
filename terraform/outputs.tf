output "assessments_table_name" {
  description = "Name of the DynamoDB table used to store vendor assessment records."
  value       = aws_dynamodb_table.assessments.name
}

output "assessments_table_arn" {
  description = "ARN of the DynamoDB table used for least-privilege IAM policies."
  value       = aws_dynamodb_table.assessments.arn
}

output "intake_lambda_name" {
  description = "Name of the Lambda function that receives vendor intake requests."
  value       = aws_lambda_function.intake.function_name
}

output "intake_api_url" {
  description = "HTTP endpoint for vendor intake requests."
  value       = "${aws_apigatewayv2_stage.dev.invoke_url}/vendor-intake"
}

output "slack_intake_url" {
  description = "Slack slash command and interactivity request URL."
  value       = "${aws_apigatewayv2_stage.dev.invoke_url}/slack/intake"
}
