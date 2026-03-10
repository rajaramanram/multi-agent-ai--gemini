"""Code style guide."""

# Code Style Guide

## Python

- Use Black for formatting
- Follow PEP 8
- Use type hints
- Maximum line length: 100

```bash
black backend
mypy backend
```

## TypeScript/React

- Use Prettier for formatting
- Use ESLint
- Use TypeScript strict mode
- Follow React best practices

```bash
npm run format
npm run lint
```

## Git Commits

```
<type>: <subject>

<body>

<footer>
```

Types:
- feat: New feature
- fix: Bug fix
- docs: Documentation
- style: Code style
- refactor: Code refactoring
- test: Tests
- chore: Build/deps

## Pull Requests

1. Create feature branch from develop
2. Make changes with tests
3. Ensure CI passes
4. Request review
5. Merge to develop
6. Merge develop to main for release
