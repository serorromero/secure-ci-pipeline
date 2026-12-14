variable "bucket_name" {
  description = "Name for the demo artifact bucket (must be globally unique in AWS)."
  type        = string
  default     = "secure-ci-pipeline-demo-artifacts"
}
