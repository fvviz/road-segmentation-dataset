# AWS Deployment Guide - Road Segmentation API

This guide will walk you through deploying the Road Segmentation API to AWS using ECS Fargate.

## Prerequisites

### Required Software
- **Docker**: [Install Docker](https://docs.docker.com/get-docker/)
- **AWS CLI**: [Install AWS CLI](https://aws.amazon.com/cli/)
- **AWS Account**: Active AWS account with billing enabled

### Required Permissions
Your AWS user/role needs:
- ECR (Elastic Container Registry) - Full access
- ECS (Elastic Container Service) - Full access
- IAM - Role creation and management
- CloudFormation - Stack management
- EC2 - VPC, Security Groups, Load Balancer
- CloudWatch - Logs access

## Deployment Options

We provide **3 deployment methods**:

1. **🚀 Quick Deploy (Automated)** - One script, complete setup
2. **☁️ CloudFormation (Recommended)** - Infrastructure as Code
3. **🔧 Manual Setup** - Step-by-step manual deployment

---

## Option 1: Quick Deploy (Automated) ⚡

### Step 1: Configure AWS CLI

```bash
aws configure
# Enter:
# AWS Access Key ID: YOUR_ACCESS_KEY
# AWS Secret Access Key: YOUR_SECRET_KEY
# Default region: us-east-1 (or your preferred region)
# Default output format: json
```

### Step 2: Run Deployment Script

```bash
# Make script executable (if not already)
chmod +x deploy_aws.sh

# Run deployment
./deploy_aws.sh
```

This script will:
- ✓ Build Docker image
- ✓ Create ECR repository
- ✓ Push image to ECR
- ✓ Setup CloudWatch logs
- ✓ Provide next steps

### Step 3: Deploy Infrastructure

After the script completes, it will provide a CloudFormation command. Run it:

```bash
aws cloudformation create-stack \
  --stack-name road-segmentation-stack \
  --template-body file://cloudformation-template.yaml \
  --parameters ParameterKey=ImageUri,ParameterValue=YOUR_ECR_URI \
               ParameterKey=VpcId,ParameterValue=YOUR_VPC_ID \
               ParameterKey=PublicSubnet1,ParameterValue=YOUR_SUBNET_1 \
               ParameterKey=PublicSubnet2,ParameterValue=YOUR_SUBNET_2 \
  --capabilities CAPABILITY_IAM \
  --region us-east-1
```

### Step 4: Get API Endpoint

```bash
# Wait for stack creation (5-10 minutes)
aws cloudformation wait stack-create-complete \
  --stack-name road-segmentation-stack

# Get API endpoint URL
aws cloudformation describe-stacks \
  --stack-name road-segmentation-stack \
  --query 'Stacks[0].Outputs[?OutputKey==`LoadBalancerURL`].OutputValue' \
  --output text
```

### Step 5: Test API

```bash
# Get endpoint
ENDPOINT=$(aws cloudformation describe-stacks \
  --stack-name road-segmentation-stack \
  --query 'Stacks[0].Outputs[?OutputKey==`LoadBalancerURL`].OutputValue' \
  --output text)

# Test health endpoint
curl http://$ENDPOINT/health

# Test segmentation
curl -X POST http://$ENDPOINT/segment \
  -F "image=@sentinel2_tiles/true_rgb/tile_x2048_y2048.png"
```

---

## Option 2: CloudFormation (Recommended) ☁️

### Step 1: Find Your VPC Information

```bash
# List VPCs
aws ec2 describe-vpcs --query 'Vpcs[*].[VpcId,Tags[?Key==`Name`].Value|[0]]' --output table

# List Subnets (use your VPC ID)
aws ec2 describe-subnets \
  --filters "Name=vpc-id,Values=YOUR_VPC_ID" \
  --query 'Subnets[*].[SubnetId,AvailabilityZone,MapPublicIpOnLaunch]' \
  --output table
```

### Step 2: Build and Push Image

```bash
./deploy_aws.sh
```

### Step 3: Create CloudFormation Parameters File

Create `cf-parameters.json`:

```json
[
  {
    "ParameterKey": "ImageUri",
    "ParameterValue": "YOUR_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/road-segmentation-api:latest"
  },
  {
    "ParameterKey": "VpcId",
    "ParameterValue": "vpc-xxxxxxxxx"
  },
  {
    "ParameterKey": "PublicSubnet1",
    "ParameterValue": "subnet-xxxxxxxxx"
  },
  {
    "ParameterKey": "PublicSubnet2",
    "ParameterValue": "subnet-yyyyyyyyy"
  }
]
```

### Step 4: Deploy Stack

```bash
aws cloudformation create-stack \
  --stack-name road-segmentation-stack \
  --template-body file://cloudformation-template.yaml \
  --parameters file://cf-parameters.json \
  --capabilities CAPABILITY_IAM \
  --region us-east-1
```

### Step 5: Monitor Deployment

```bash
# Watch stack creation
aws cloudformation describe-stack-events \
  --stack-name road-segmentation-stack \
  --query 'StackEvents[*].[Timestamp,ResourceStatus,ResourceType,LogicalResourceId]' \
  --output table

# Or use AWS Console
# https://console.aws.amazon.com/cloudformation
```

---

## Option 3: Manual Setup 🔧

### Step 1: Create ECR Repository

```bash
aws ecr create-repository --repository-name road-segmentation-api
```

### Step 2: Build and Push Docker Image

```bash
# Build
docker build -t road-segmentation-api:latest .

# Get login
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin \
  YOUR_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com

# Tag
docker tag road-segmentation-api:latest \
  YOUR_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/road-segmentation-api:latest

# Push
docker push YOUR_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/road-segmentation-api:latest
```

### Step 3: Create ECS Cluster

```bash
aws ecs create-cluster --cluster-name road-segmentation-cluster
```

### Step 4: Create IAM Roles

See `ecs-task-definition.json` for required roles. Create:
- Task Execution Role (for pulling images)
- Task Role (for application permissions)

### Step 5: Register Task Definition

Update `ecs-task-definition.json` with your image URI and role ARNs:

```bash
aws ecs register-task-definition --cli-input-json file://ecs-task-definition.json
```

### Step 6: Create Application Load Balancer

1. Go to EC2 Console → Load Balancers
2. Create Application Load Balancer
3. Configure:
   - Internet-facing
   - HTTP port 80
   - Select 2+ availability zones
4. Create Target Group:
   - Type: IP
   - Port: 5000
   - Health check: /health

### Step 7: Create ECS Service

```bash
aws ecs create-service \
  --cluster road-segmentation-cluster \
  --service-name road-segmentation-service \
  --task-definition road-segmentation-task \
  --desired-count 2 \
  --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-xxx,subnet-yyy],securityGroups=[sg-xxx],assignPublicIp=ENABLED}" \
  --load-balancers "targetGroupArn=arn:aws:elasticloadbalancing:...,containerName=road-segmentation-api,containerPort=5000"
```

---

## Post-Deployment

### Get API Endpoint

```bash
# CloudFormation deployment
aws cloudformation describe-stacks \
  --stack-name road-segmentation-stack \
  --query 'Stacks[0].Outputs[?OutputKey==`LoadBalancerURL`].OutputValue' \
  --output text

# Manual deployment
aws elbv2 describe-load-balancers \
  --names road-seg-alb \
  --query 'LoadBalancers[0].DNSName' \
  --output text
```

### Test API

```bash
ENDPOINT="your-alb-url.amazonaws.com"

# Health check
curl http://$ENDPOINT/health

# Segment image
curl -X POST http://$ENDPOINT/segment \
  -F "image=@sentinel2_tiles/true_rgb/tile_x2048_y2048.png" \
  -o result.json

# View results
cat result.json | python -m json.tool
```

### Monitor Logs

```bash
# List log streams
aws logs describe-log-streams \
  --log-group-name /ecs/road-segmentation

# Tail logs
aws logs tail /ecs/road-segmentation --follow
```

---

## Updating the Service

### Update with New Code

```bash
# 1. Build and push new image
./deploy_aws.sh

# 2. Force new deployment (CloudFormation)
aws ecs update-service \
  --cluster road-segmentation-cluster \
  --service road-segmentation-service \
  --force-new-deployment

# 3. Monitor deployment
aws ecs describe-services \
  --cluster road-segmentation-cluster \
  --services road-segmentation-service \
  --query 'services[0].deployments'
```

---

## Scaling

### Manual Scaling

```bash
# Scale to 5 tasks
aws ecs update-service \
  --cluster road-segmentation-cluster \
  --service road-segmentation-service \
  --desired-count 5
```

### Auto Scaling (Already configured in CloudFormation)
- Min: 2 tasks
- Max: 10 tasks
- Target: 70% CPU utilization
- Scale-out cooldown: 60 seconds
- Scale-in cooldown: 300 seconds

---

## Cost Estimation

### Fargate Costs (us-east-1)
- **vCPU**: $0.04048 per vCPU per hour
- **Memory**: $0.004445 per GB per hour

**Per task (1 vCPU, 2GB)**: ~$0.05/hour = ~$36/month
**2 tasks (minimum)**: ~$72/month
**10 tasks (maximum)**: ~$360/month

### Other Costs
- **ALB**: ~$16/month + $0.008/LCU-hour
- **ECR Storage**: $0.10/GB-month
- **Data Transfer**: $0.09/GB (out to internet)
- **CloudWatch Logs**: $0.50/GB ingested

**Estimated monthly cost**: $90-400 (depending on traffic)

---

## Cleanup

### Delete CloudFormation Stack

```bash
aws cloudformation delete-stack --stack-name road-segmentation-stack

# Wait for deletion
aws cloudformation wait stack-delete-complete --stack-name road-segmentation-stack
```

### Delete ECR Images

```bash
aws ecr delete-repository \
  --repository-name road-segmentation-api \
  --force
```

### Delete Log Groups

```bash
aws logs delete-log-group --log-group-name /ecs/road-segmentation
```

---

## Troubleshooting

### Issue: Task fails to start

**Check logs**:
```bash
aws logs tail /ecs/road-segmentation --follow
```

**Common causes**:
- Insufficient memory/CPU
- Image pull failure (check IAM permissions)
- Port conflicts

### Issue: Health check failing

**Debug**:
```bash
# Check task status
aws ecs describe-tasks \
  --cluster road-segmentation-cluster \
  --tasks TASK_ID

# Check target group health
aws elbv2 describe-target-health \
  --target-group-arn YOUR_TG_ARN
```

### Issue: High response times

**Solutions**:
- Increase task count
- Increase task CPU/memory
- Enable caching for repeat requests

### Issue: High costs

**Optimize**:
- Reduce minimum task count
- Lower scale-out threshold
- Implement request caching
- Use Spot capacity (for development)

---

## Security Best Practices

1. **Use HTTPS**: Add ACM certificate to ALB
2. **Enable WAF**: Protect against common attacks
3. **Restrict access**: Use security groups and NACLs
4. **Enable encryption**: For logs and EBS volumes
5. **Use secrets manager**: For sensitive configuration
6. **Enable VPC Flow Logs**: For network monitoring
7. **Implement rate limiting**: In API Gateway or application

---

## Production Recommendations

### High Availability
- Deploy across 3+ availability zones
- Use multi-region setup for critical workloads
- Implement circuit breakers

### Monitoring
- Set up CloudWatch Alarms for:
  - High CPU/memory usage
  - Task failures
  - High error rates
  - Response time degradation

### CI/CD Integration
```bash
# Example GitHub Actions workflow
on:
  push:
    branches: [main]
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Deploy to AWS
        run: ./deploy_aws.sh
```

---

## Support

For issues:
1. Check CloudWatch logs
2. Review CloudFormation events
3. Test locally with Docker first
4. Check AWS Service Health Dashboard

**API Documentation**: See `SEGMENTATION_API.md`
**Project README**: See `README.md`

