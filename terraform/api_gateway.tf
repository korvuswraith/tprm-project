resource "aws_apigatewayv2_api" "intake" {
  name          = "${var.project_name}-${var.environment}-intake-api"
  protocol_type = "HTTP"

  tags = {
    Project     = var.project_name
    Environment = var.environment
    ManagedBy   = "terraform"
  }
}

resource "aws_apigatewayv2_integration" "intake_lambda" {
  api_id                 = aws_apigatewayv2_api.intake.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.intake.invoke_arn
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_route" "vendor_intake" {
  api_id    = aws_apigatewayv2_api.intake.id
  route_key = "POST /vendor-intake"
  target    = "integrations/${aws_apigatewayv2_integration.intake_lambda.id}"
}

resource "aws_apigatewayv2_route" "slack_intake" {
  api_id    = aws_apigatewayv2_api.intake.id
  route_key = "POST /slack/intake"
  target    = "integrations/${aws_apigatewayv2_integration.intake_lambda.id}"
}

resource "aws_apigatewayv2_stage" "dev" {
  api_id      = aws_apigatewayv2_api.intake.id
  name        = var.environment
  auto_deploy = true

  tags = {
    Project     = var.project_name
    Environment = var.environment
    ManagedBy   = "terraform"
  }
}

resource "aws_lambda_permission" "api_gateway_intake" {
  statement_id  = "AllowInvokeFromApiGateway"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.intake.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.intake.execution_arn}/*/*"
}
