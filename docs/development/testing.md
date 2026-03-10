"""Testing guide."""

# Testing Guide

## Backend Testing

```bash
cd backend
pytest                  # Run all tests
pytest -v              # Verbose output
pytest --cov           # Coverage report
pytest -k test_name    # Run specific test
```

### Test Structure

```python
@pytest.mark.asyncio
async def test_agent():
    """Test agent functionality."""
    # Arrange
    agent = LangChainAgent()
    
    # Act
    result = await agent.process("test query")
    
    # Assert
    assert result is not None
```

## Frontend Testing

```bash
cd frontend
npm test               # Run tests
npm test -- --coverage # Coverage report
```

### Test Structure

```typescript
import { render, screen } from '@testing-library/react'
import App from './App'

test('renders welcome message', () => {
  render(<App />)
  const element = screen.getByText(/Technology Agentic RAG/i)
  expect(element).toBeInTheDocument()
})
```

## Integration Tests

```bash
docker-compose up
# Run tests while services are running
make test
```

## Coverage Requirements

- Minimum 80% code coverage
- All public APIs tested
- Happy path and error cases
