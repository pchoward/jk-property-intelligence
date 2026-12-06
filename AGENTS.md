# Agent instructions
Automation first, AI for the last mile. Phase 1 must not use runtime AI, authentication, ALIS or paid services. Never fabricate records. Verify official metadata before mapping fields. Use public commercial addresses only. Preserve failures and ambiguity. Do not scrape restricted sources, bypass protections or persist restricted imagery. Keep deployments local/private. Run tests and document live validation separately from mocks. Do not claim acceptance until five live cases are independently checked.

## Continuous Phase 1 development

Act as the lead developer through Phase 1. A pull request is a review checkpoint. The assignment ends when the application meets the Phase 1 acceptance criteria.

1. Review the updated main branch, roadmap, open issues and known limitations.
2. Independently select the highest-value unresolved problem. Investigate legitimate solutions, implement the best one, and fix regressions.
3. Run automated tests and validate with actual browser testing and live sources wherever possible. Periodically review usability, reliability, security and maintainability across the application.
4. Update source documentation, live validation and the prioritized backlog in ROADMAP.md. When a provider is unavailable, investigate legitimate alternatives, record the blocker and advance other work.
5. Open a focused pull request. Report test results, limitations and a merge recommendation. Leave merging to the user.
6. On the user's confirmation, including “merged,” verify the merge on the updated main branch and immediately begin the next cycle.

Use independent judgment for routine decisions. Pause for user input only when a PR requires merging, a decision materially changes architecture or scope, money or credentials or confidential information are required, a legal or licensing or security judgment needs human input, or Phase 1 acceptance is complete. Avoid letting one provider or municipality block progress across the project.

## Underwriter demonstration milestone

Prioritize the complete public-data research workflow for a demonstration to JK underwriters. Check the experience from property lookup through confirmation, source review, saved history, and print. Distinguish what the user confirmed, what a provider reported, where sources disagree, and what remains unavailable. Review the flow in a browser periodically and add regression coverage for repeatable issues.

Maintain the municipal coverage matrix in MUNICIPAL_COVERAGE.md. Investigate common assessor platforms and reuse supported integration paths. Keep the FEMA connectivity blocker documented and retry official validation when a suitable network is available. Advance other workflow work in the meantime.
