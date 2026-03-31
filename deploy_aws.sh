#!/bin/bash
# AWS Deployment Script for Road Segmentation API

set -e

# Configuration
AWS_REGION="${AWS_REGION:-us-east-1}"
ECR_REPOSITORY="road-segmentation-api"
IMAGE_TAG="latest"
CLUSTER_NAME="road-segmentation-cluster"
SERVICE_NAME="road-segmentation-service"
STACK_NAME="road-segmentation-stack"

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${BLUE}=== Road Segmentation API - AWS Deployment ===${NC}\n"

# Check prerequisites
echo -e "${YELLOW}Checking prerequisites...${NC}"
command -v docker >/dev/null 2>&1 || { echo "Docker is required but not installed. Aborting." >&2; exit 1; }
command -v aws >/dev/null 2>&1 || { echo "AWS CLI is required but not installed. Aborting." >&2; exit 1; }

# Get AWS Account ID
echo -e "\n${BLUE}=== Getting AWS Account Information ===${NC}"
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo "AWS Account ID: $AWS_ACCOUNT_ID"
echo "AWS Region: $AWS_REGION"

# Build Docker image
echo -e "\n${BLUE}=== Building Docker Image ===${NC}"
docker build -t $ECR_REPOSITORY:$IMAGE_TAG .
echo -e "${GREEN}✓ Image built successfully${NC}"

# Create ECR repository if it doesn't exist
echo -e "\n${BLUE}=== Setting up ECR Repository ===${NC}"
if aws ecr describe-repositories --repository-names $ECR_REPOSITORY --region $AWS_REGION >/dev/null 2>&1; then
    echo "Repository $ECR_REPOSITORY already exists"
else
    aws ecr create-repository --repository-name $ECR_REPOSITORY --region $AWS_REGION
    echo -e "${GREEN}✓ Repository created${NC}"
fi

# Get ECR URI
ECR_URI="$AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/$ECR_REPOSITORY:$IMAGE_TAG"
echo "ECR URI: $ECR_URI"

# Login to ECR
echo -e "\n${BLUE}=== Logging into ECR ===${NC}"
aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin "$AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com"
echo -e "${GREEN}✓ Logged in successfully${NC}"

# Tag image
echo -e "\n${BLUE}=== Tagging Image ===${NC}"
docker tag $ECR_REPOSITORY:$IMAGE_TAG $ECR_URI
echo -e "${GREEN}✓ Image tagged${NC}"

# Push to ECR
echo -e "\n${BLUE}=== Pushing Image to ECR ===${NC}"
docker push $ECR_URI
echo -e "${GREEN}✓ Image pushed successfully${NC}"

# Create CloudWatch Log Group
echo -e "\n${BLUE}=== Setting up CloudWatch Logs ===${NC}"
if aws logs describe-log-groups --log-group-name-prefix /ecs/road-segmentation --region $AWS_REGION | grep -q /ecs/road-segmentation; then
    echo "Log group already exists"
else
    aws logs create-log-group --log-group-name /ecs/road-segmentation --region $AWS_REGION
    aws logs put-retention-policy --log-group-name /ecs/road-segmentation --retention-in-days 7 --region $AWS_REGION
    echo -e "${GREEN}✓ Log group created${NC}"
fi

echo -e "\n${GREEN}=== Deployment Complete ===${NC}"
echo -e "\n${BLUE}Image URI:${NC} $ECR_URI"
echo -e "\n${YELLOW}Next Steps:${NC}"
echo "1. Deploy using CloudFormation:"
echo "   aws cloudformation create-stack --stack-name $STACK_NAME \\"
echo "     --template-body file://cloudformation-template.yaml \\"
echo "     --parameters ParameterKey=ImageUri,ParameterValue=$ECR_URI \\"
echo "     --capabilities CAPABILITY_IAM \\"
echo "     --region $AWS_REGION"
echo ""
echo "2. Or update existing ECS service:"
echo "   aws ecs update-service --cluster $CLUSTER_NAME \\"
echo "     --service $SERVICE_NAME \\"
echo "     --force-new-deployment \\"
echo "     --region $AWS_REGION"
echo ""
echo "3. Check deployment status:"
echo "   aws cloudformation describe-stacks --stack-name $STACK_NAME --region $AWS_REGION"
echo ""
echo "4. Get API endpoint:"
echo "   aws cloudformation describe-stacks --stack-name $STACK_NAME \\"
echo "     --query 'Stacks[0].Outputs[?OutputKey==\`LoadBalancerURL\`].OutputValue' \\"
echo "     --output text --region $AWS_REGION"

