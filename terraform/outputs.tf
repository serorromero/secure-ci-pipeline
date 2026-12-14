output "artifact_bucket" {
  description = "Name of the hardened demo artifact bucket."
  value       = aws_s3_bucket.artifacts.bucket
}
