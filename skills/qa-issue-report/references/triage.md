# Evidence-based triage

## Layer questions

Run only checks that are authorized and practical. Validate the request inputs and applicable contract before attributing an incorrect API response to the backend; a wrong client request can produce a correctly handled but unexpected response.

| Question | Signal |
|---|---|
| Does the raw API response already contain the wrong value? | Backend or data |
| Does the server record differ from what the client displays? | App or portal |
| Does the behavior follow the account across devices? | Backend, data, or account configuration |
| Does it follow the device after another account signs in? | App, device, or environment |
| Does reinstalling or clearing local state remove it? | App or local state |
| Can another client reproduce against the same record? | Shared backend/data if yes; client-specific if no |

Use `environment` when deployment, configuration, service availability, or test infrastructure prevents correct behavior. Use `undetermined` when evidence remains mixed.

## Confidence

- **confirmed** — One decisive signal or direct ownership evidence
- **probable** — At least two independent signals agree
- **undetermined** — Fewer than two useful checks or conflicting evidence

## Severity calibration

Ask:

1. What user or business outcome is harmed?
2. How many users or tenants can encounter it?
3. Can affected users recover without support?
4. Can the action lose data, move money, expose access, or create an irreversible side effect?
5. Is there a safe workaround?

Use the highest concrete impact supported by evidence. Do not increase severity because the symptom looks dramatic or decrease it because the fix appears easy.

