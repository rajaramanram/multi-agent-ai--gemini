"""CI/CD pipeline guide."""

# CI/CD Pipeline

## GitHub Actions

Automated workflows for testing and deployment.

### Workflows

1. **ci.yml** - Continuous Integration
   - Run linters
   - Run tests
   - Build artifacts

2. **cd.yml** - Continuous Deployment
   - Build Docker images
   - Push to registry
   - Deploy to Kubernetes

### Configuration

Set up secrets in GitHub:
- `DOCKER_USERNAME`
- `DOCKER_PASSWORD`
- `GCP_PROJECT_ID`
- `GCP_SA_KEY`

### Triggering Pipelines

Workflows run on:
- Push to main/develop branches
- Pull requests
- Manual dispatch

## Local Testing

```bash
# Test backend
cd backend
pytest

# Test frontend
cd frontend
npm test
```
