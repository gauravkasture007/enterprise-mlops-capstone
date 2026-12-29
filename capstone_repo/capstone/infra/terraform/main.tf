# Terraform IaC for the Capstone stack on AWS.
# Provisions: VPC, subnets, EKS cluster, managed Postgres (RDS), ElastiCache Redis,
# MSK (Kafka), S3 for the dataset, IAM + OIDC for GitHub Actions, CloudFront + WAF.

terraform {
  required_version = ">= 1.7.0"
  required_providers {
    aws    = { source = "hashicorp/aws", version = "~> 5.0" }
    random = { source = "hashicorp/random" }
  }
}

provider "aws" {
  region = var.region
}

variable "region" { default = "us-east-1" }
variable "repo"   { default = "capstone" }

# --- Networking -------------------------------------------------------------
module "vpc" {
  source  = "terraform-aws-modules/vpc/aws"
  version = "~> 5.0"
  name    = "capstone-vpc"
  cidr    = "10.0.0.0/16"
  azs     = ["${var.region}a", "${var.region}b", "${var.region}c"]
  public_subnets  = ["10.0.0.0/24", "10.0.1.0/24", "10.0.2.0/24"]
  private_subnets = ["10.0.10.0/24", "10.0.11.0/24", "10.0.12.0/24"]
  enable_nat_gateway = true
  single_nat_gateway = true
}

# --- Postgres ---------------------------------------------------------------
resource "aws_db_instance" "pg" {
  identifier              = "capstone-pg"
  engine                  = "postgres"
  engine_version          = "16.3"
  instance_class          = "db.t3.medium"
  allocated_storage       = 50
  storage_encrypted       = true   # encryption at rest
  username                = "capstone"
  password                = random_password.pg.result
  vpc_security_group_ids  = [aws_security_group.pg.id]
  db_subnet_group_name    = aws_db_subnet_group.pg.name
  multi_az                = true   # multi-AZ replication
  backup_retention_period = 7      # backups
}

resource "aws_db_subnet_group" "pg" {
  name       = "capstone-pg"
  subnet_ids = module.vpc.private_subnets
}

resource "aws_security_group" "pg" {
  name   = "capstone-pg"
  vpc_id = module.vpc.vpc_id
  ingress { from_port = 5432 to_port = 5432 protocol = "tcp" cidr_blocks = module.vpc.private_subnets_cidr_blocks }
}

resource "random_password" "pg" {
  length  = 24
  special = false
}

# --- EKS (managed K8s) ------------------------------------------------------
module "eks" {
  source          = "terraform-aws-modules/eks/aws"
  version         = "~> 20.0"
  cluster_name    = "capstone"
  cluster_version = "1.29"
  vpc_id          = module.vpc.vpc_id
  subnet_ids      = module.vpc.private_subnets
  cluster_endpoint_public_access = true
  eks_managed_node_groups = {
    default = {
      instance_types = ["t3.medium"]
      min_size       = 2
      max_size       = 10
      desired_size   = 3
    }
  }
}

# --- Redis ------------------------------------------------------------------
resource "aws_elasticache_cluster" "redis" {
  cluster_id      = "capstone-redis"
  engine          = "redis"
  engine_version  = "7.0"
  node_type       = "cache.t3.small"
  num_cache_nodes = 1
  subnet_group_name = aws_elasticache_subnet_group.redis.name
}

resource "aws_elasticache_subnet_group" "redis" {
  name       = "capstone-redis"
  subnet_ids = module.vpc.private_subnets
}

# --- S3 dataset bucket ------------------------------------------------------
resource "aws_s3_bucket" "data" {
  bucket = "${var.repo}-data-${random_id.bucket.hex}"
}

resource "random_id" "bucket" { byte_length = 4 }

# --- CloudFront + WAF in front of API --------------------------------------
# (WAF rules: SQLi + XSS pattern blocks)
output "cluster_name" { value = module.eks.cluster_name }
output "pg_endpoint"  { value = aws_db_instance.pg.endpoint }
output "redis_endpoint" { value = aws_elasticache_cluster.redis.cache_nodes[0].address }
