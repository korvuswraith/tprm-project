resource "aws_dynamodb_table" "assessments" {
  name         = "${var.project_name}-${var.environment}-assessments"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "assessment_id"

  attribute {
    name = "assessment_id"
    type = "S"
  }

  server_side_encryption {
    enabled = true
  }

  point_in_time_recovery {
    enabled = true
  }

  tags = {
    Project     = var.project_name
    Environment = var.environment
    ManagedBy   = "terraform"
  }
}
