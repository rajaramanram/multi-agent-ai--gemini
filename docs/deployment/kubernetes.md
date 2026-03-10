"""Kubernetes deployment guide."""

# Kubernetes Deployment

## Prerequisites

- kubectl
- Kubernetes cluster (GKE, EKS, AKS, or local)
- Docker images built and pushed to registry

## Deployment

```bash
# Create namespace
kubectl apply -f infrastructure/kubernetes/namespace.yaml

# Create secrets
kubectl apply -f infrastructure/kubernetes/secrets.yaml

# Create config
kubectl apply -f infrastructure/kubernetes/configmap.yaml

# Deploy services
kubectl apply -f infrastructure/kubernetes/

# Verify deployment
kubectl get all -n agentic-rag
```

## Accessing Services

```bash
# Port forward backend
kubectl port-forward svc/backend-service 8000:8000 -n agentic-rag

# Port forward frontend
kubectl port-forward svc/frontend-service 3000:80 -n agentic-rag
```

## Scaling

```bash
# Scale backend
kubectl scale deployment backend --replicas=5 -n agentic-rag
```

## Monitoring

```bash
# View logs
kubectl logs -f deployment/backend -n agentic-rag

# Watch resources
kubectl top nodes
kubectl top pods -n agentic-rag
```
