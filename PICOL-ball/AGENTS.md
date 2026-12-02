# Repository documentation

The user wants concise Markdown, report diagrams, and local HTML.

- Read the plan and current log before engineering changes.
- Log changes, evidence, decisions, open issues, and next actions.
- Keep bullets short; retain detailed evidence in the log.
- Update plan scope, status, dependencies, and acceptance criteria.
- Separate planned, implemented, simulated, and physically verified results.
- Preserve user-confirmed axes; physically verify future axis changes.
- Keep README and class-reference status consistent.
- Refresh weekly-report text and diagrams after relevant experiments.
- Treat Markdown as canonical; run python tools/build_docs.py afterward.
- Include generated notebook and weekly-report HTML with source changes.
- Keep HTML offline; publish only when the user requests hosting.
- Exclude credentials, firmware backups, and large captures from Git.
- Record relevant artifact paths and hashes in the log.

Current Y behavior has user-confirmed acceptance in two poses. Integration drift remains unresolved. Follow the user's current scope; these rules do not add approval requirements.
