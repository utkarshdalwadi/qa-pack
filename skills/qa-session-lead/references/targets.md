# Testing across stacks

Identify the user-visible contract first. For each component, find its existing runner or an observable interface, the required environment, and a way to distinguish success from a skipped operation. Track each layer independently, even if they share a repository.

Run discovery on each relevant root, including subprojects missed by a truncated scan. Add repeatable `--test-glob '*.trace'` or `--manifest-glob 'boards/*.cfg'` for project conventions. Patterns are case-sensitive against slash-separated relative paths. A star can span directories. Discovery never executes a file. Check `unreadable_directories`, truncation flags and the project instructions. A PATH hit is only a hint. Check local wrappers, tools inside containers and remote agents separately.

| Surface | Useful observation | Scope |
| --- | --- | --- |
| .NET, JVM, Python, Ruby, PHP, Go, Rust, C/C++, JS or another library | Exercise the documented public call and invalid input using its existing runner | unit, contract, integration |
| REST, GraphQL, RPC, background services | Compare real responses, persisted state and repeated requests | api, service |
| Windows, macOS, Linux, games | Exercise window focus, save/reload and input with an OS driver or operator | desktop, game |
| Android, iOS, browser | Separate rendering from device lifecycle, permissions and actual assistive technology | mobile, browser, accessibility |
| SQL, queues and ETL | Use disposable data, replay, rollback and reconcile final counts | database, queue, pipeline |
| Infrastructure and ML | Compare sandbox health or evaluate a fixed dataset with declared thresholds | infrastructure, ml, performance |
| Embedded or physical systems | Record board, firmware, fixture and measurements. Obtain approval before flashing or actuating | hardware, embedded |
| Several systems | Follow one synthetic ID through all observable stages | cross-system, e2e |

For an unfamiliar surface, use `custom:<slug>` with a lowercase alphanumeric first character and up to 62 further lowercase letters, digits, dots, hyphens or underscores. Custom checks alone cannot establish product readiness. Include an applicable product journey with an explicit expected outcome. For example, a lab can pair a custom calibration check with a hardware measurement.

Use method `command` for a reviewed argument vector with an exit-code oracle. Map documented skip codes to `blocked_codes` and only proven assertion codes to `product_fail_codes`. Keep these disjoint from each other and the pass code. Other exits are inconclusive. If a runner exits successfully despite skipping all tests, use a result-aware adapter or import its individual JUnit cases. An exit alone cannot establish test counts.

Use `external` and assemble observations from tools or existing reports, or `directed` for operator steps. Missing tools, access and devices remain blocked. Keep reported CI results separate from fresh observations. Record the tested build and actual scope for each claim.
