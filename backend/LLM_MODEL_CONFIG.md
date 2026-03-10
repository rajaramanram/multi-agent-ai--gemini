# LLM Model Configuration Guide

## ✅ Correct Models (2026)

| Model | API Identifier | Use Case | Status |
|-------|---------------|----------|--------|
| Gemini 2.5 Pro | `gemini-2.5-pro` | Complex reasoning, coding, large-scale multimodal | Active (Stable) |
| Gemini 2.5 Flash | `gemini-2.5-flash` | Fast, interactive tasks, cost-effective | Active (Stable) |

**Default**: `gemini-2.5-flash` (recommended for most use cases)

## ❌ Deprecated/Invalid Models

- `gemini-pro` - Not available
- `gemini-1.5-pro` - Not available
- `gemini-1.5-flash` - Not available
- `gemini-2.0-flash` - Deprecated
- `gemini-3-flash` - Not available

## Configuration Files

1. **backend/config/llm.py** → `model: str = "gemini-2.5-flash"`
2. **backend/.env** → `LLM_MODEL=gemini-2.5-flash`

To use Pro model instead, change both to `gemini-2.5-pro`.
