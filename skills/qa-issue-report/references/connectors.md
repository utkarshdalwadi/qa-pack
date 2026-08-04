# Tracker connectors

Use any connected tracker that can search and create issues. Do not promise support for a named tracker until the matching tool is reachable.

## Safe workflow

1. Confirm the user asked to file or update an external issue.
2. Confirm the project, board, or list once for the current request.
3. Search for the stable issue ID and likely title variants.
4. Update the existing issue when it describes the same defect.
5. Show the proposed titles and severities before a bulk create.
6. Create new issues only after approval.

Never close an issue. Verification is evidence; closure is an ownership decision.

## Field mapping

| QA field | Tracker field |
|---|---|
| Stable ID | Title prefix or custom field |
| Title | Title |
| Severity | Body or severity field |
| Layer | Component or label |
| Surface | Component or body |
| Steps, expected, actual | Description |
| Evidence | Attachment |
| Build and environment | Custom fields, labels, or body |
| Reproducibility | Near the top of the body |

Severity is not priority. Preserve severity verbatim, propose priority separately, and state the reason for any mapping.

Upload evidence rather than linking local-only paths. Redact credentials, tokens, personal data, and customer-like test data before attaching or posting.
