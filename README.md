# Pokemon Agent

A Pokemon information agent built with Google ADK that uses the PokeAPI to retrieve and display comprehensive Pokemon stats, search by type, and compare Pokemon.

## Features

- **Get Pokemon Stats**: Retrieve detailed information including stats, types, abilities, height, weight, and sprites
- **Search by Type**: Find Pokemon by their type (fire, water, electric, etc.)
- **Compare Pokemon**: Side-by-side comparison of two Pokemon's stats and attributes

## Installation

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd pokemon-agent
   ```

2. Install dependencies using uv:
   ```bash
   uv venv
   source .venv/bin/activate
   uv sync
   ```

3. Set up environment variables:
   ```bash
   cp pokemon_agent/.env.example pokemon_agent/.env
   # Edit .env with your Google Cloud configuration
   ```

## Configuration

Configure the following environment variables in `pokemon_agent/.env`:

```env
GOOGLE_CLOUD_PROJECT=<your-project-id>
GOOGLE_CLOUD_LOCATION=global
GOOGLE_GENAI_USE_VERTEXAI=TRUE
```

## Usage

Run `adk web` to access Google Agent Development Kit web UI, from there you can use the agent.


## Development

Install development dependencies:
```bash
uv sync --dev
```

Lint and format code:
```bash
uv run ruff check pokemon_agent/
uv run ruff format pokemon_agent/
```

## Deployment

This agent is designed for deployment to Google Cloud Agent Engine. Ensure your Google Cloud project is configured with the necessary Vertex AI APIs enabled.

