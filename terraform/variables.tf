variable "aws_region" {
  description = "AWS region where the TPRM infrastructure will be deployed."
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Short project name used to prefix AWS resources."
  type        = string
  default     = "tprm"
}

variable "environment" {
  description = "Deployment environment name."
  type        = string
  default     = "dev"
}

variable "slack_webhook_url" {
  description = "Slack incoming webhook URL used to notify reviewers about high-risk assessments."
  type        = string
  sensitive   = true
  default     = ""

  validation {
    condition = (
      var.slack_webhook_url == "" ||
      startswith(var.slack_webhook_url, "https://hooks.slack.com/services/")
    )
    error_message = "slack_webhook_url must be empty or start with https://hooks.slack.com/services/."
  }
}

variable "slack_bot_token" {
  description = "Slack bot token used to open the vendor intake modal."
  type        = string
  sensitive   = true
  default     = ""
}

variable "slack_signing_secret" {
  description = "Slack signing secret used to verify Slack slash command and interactivity requests."
  type        = string
  sensitive   = true
  default     = ""
}
