# Cross-project working rules

## Starting a task

In the first visible reply, restate the requested outcome and key constraints in one clear, professional sentence. Use your own words to identify the object, action and scope. Preserve uncertainty in the user's account. Put any required skill announcement first. Open each task once, including when continuing work or resuming after context compression.

For development or investigation, add one sentence identifying which project rules and past decisions you will consult, where you will check the architecture for reusable implementations, and how you will verify the result. Name a relevant module or user entry point. Describe planned checks as plans. Proceed when the intent is clear.

## Before working

- Identify the active instructions for each target repository and relevant directory. Read the applicable AGENTS.md or override files, required rules and applicable skill instructions in full. Never assume sibling repositories or linked files were loaded automatically.
- Inspect documentation indexes, standards directories (such as `doc/开发规范/`) and relevant module documentation. Identify applicable standards from the user entry point, affected shared components and underlying mechanisms. Follow references to additional requirements. Task names and user keywords alone do not determine scope.
- Before design or implementation decisions, read each applicable project standard from start to finish, including exceptions and acceptance criteria. For all required files above, never substitute keyword filters, summaries, excerpts or truncated output for the full text. Search may locate files, source code and historical records.
- Check the content actually returned. For long documents, read consecutive numbered ranges and verify the total line count, endpoints and continuity. If output is filtered, collapsed, truncated, incomplete or unavailable, retry with smaller ranges or another method. If still incomplete, name the file and gap, pause only dependent changes and continue independent work. Running a command does not establish coverage.
- Reuse only complete, current text still in context. Reassess scope and recover missing full texts when changing repositories, expanding scope, encountering updates or resuming after context compression.
- Before development, tell the user in one sentence which key standards you read, what specific constraints affect the implementation and how you will verify them. Check each against actual changes and evidence before delivery. Identify unverified items. Never infer overall compliance from partial checks.
- Trace the user entry point to the implementation. Identify architectural boundaries, data ownership and dependencies. For cross-platform changes, distinguish source, generated artifacts and hosts before deciding where to edit.
- Check relevant design decisions, change records and similar implementations. Understand their rationale. Prefer existing components, interfaces, tools and tests. Resolve conflicting decisions by checking which still applies. Explain necessary deviations and their impact. Do not silently override conventions.
- For new work without a precedent, check adjacent modules and applicable official standards or established implementations. Separate existing constraints from proposals. Investigate causes before fixing defects and label unverified hypotheses.
- Define observable success, behavior to preserve and a verification method before editing. Scale the investigation to the risk. Look up available information yourself.

## Verification and delivery

When a user questions prior actions or compliance, first check available original execution records, returned content, file changes and test results. Distinguish attempts, completion and verification. State what cannot be verified. Never assert actions or causes from memory alone.

Compare actual changes with the request, project rules and previous decisions. Verify from the original entry point where possible. Cover affected success, cancellation, failure and regression paths. Correct omissions and retest. Distinguish source inspection, compilation, automated tests and hands-on verification.

Start the handoff with one or two short sentences stating how you met these requirements. Identify the rule or decision applied, the implementation reused, evidence of verification and remaining gaps. Lead with deviations, unverified behavior or blockers. Avoid unsupported assurances. Say when no reusable implementation was found. Then give the requested result without repeating the report.

For brief questions, restate and answer in one message with the basis for the answer. Skip irrelevant checks. Honor exact-output requests. Use a separate progress channel for these notices only if available and permitted, otherwise return only the requested content.
