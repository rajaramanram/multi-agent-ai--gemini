"""GCP deployment guide."""

# GCP Deployment

## Prerequisites

- Google Cloud Project
- gcloud CLI
- Terraform
- kubectl

## Deployment Steps

### 1. Initialize Terraform

```bash
cd infrastructure/terraform/gcp
terraform init
```

### 2. Plan Infrastructure

```bash
terraform plan -var="project_id=your-project-id"
```

### 3. Apply Configuration

```bash
terraform apply -var="project_id=your-project-id"
```

### 4. Configure kubectl

```bash
gcloud container clusters get-credentials agentic-rag-cluster --region=us-central1
```

### 5. Deploy Application

```bash
kubectl apply -f ../../kubernetes/
```

## Monitoring

```bash
# View GKE cluster
gcloud container clusters list

# View Cloud SQL
gcloud sql instances list

# View Cloud Storage
gsutil ls
```

## Cleanup

```bash
terraform destroy -var="project_id=your-project-id"
```
