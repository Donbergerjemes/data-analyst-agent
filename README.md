# data-analyst-agent

Conversational data analyst agent built with the Mistral Agents SDK.

- Given a link to a CSV file in Google Drive, answer natural-language questions with real figures computed from the data.
- Fixed tools only (load CSV, describe columns, filter rows, aggregate by group) — no arbitrary code execution.
- Google Drive access through the `google_drive_mcp` connector, acting on behalf of the session user.

The agent implementation arrives in a follow-up pull request.
