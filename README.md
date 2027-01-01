# data-analyst-agent

Conversational data analyst agent built with the Mistral Agents SDK.

Given a link to a CSV file in Google Drive, it answers natural-language questions with real
figures computed from the data. Follow-up questions in the same conversation reuse the loaded
file and the whole context — no need to explain again.

## How it works

1. The agent uses the `google_drive_mcp` connector (acting on behalf of the session user) to
   locate and read the CSV file.
2. Four fixed tools, written in this repository, run the analysis with pandas:
   - `load_csv` — load the file and return its structure (rows, columns, dtypes, preview).
   - `describe_columns` — per-column type, missing values, and basic statistics.
   - `filter_rows` — filter rows with AND-combined conditions (=, !=, >, >=, <, <=, in, not in, contains).
   - `aggregate_by_group` — sum/mean/min/max/count/std per group.
3. The model only chooses which fixed tool to call: **no arbitrary code execution**, no sandbox.

## Development

```bash
uv sync
uv run pytest
```

## Deployment

Managed deployment on Mistral Cloud from this repository:

```bash
mistral agents deploy
```

The agent acts on behalf of the session user (OBO) through the Google Drive connector, so the
deployment is hardened automatically. The `google_drive_mcp` connector must be connected by each
session user in Mistral Studio.
