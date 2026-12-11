# MatterLens Project Guidelines

## Git

- Confirm with a human before creating a commit.
- The exception is when a human explicitly asks the agent to complete a task and authorizes autonomous or intermediate commits.

## Language

- Write code comments and documentation in English.
- Keep documentation concise, clear, and easy to understand.

## Repository Hygiene

- Do not commit API keys, secrets, or hard-coded local filesystem paths.
- Keep machine- and environment-specific values in ignored configuration files or directories. Commit a safe example configuration when useful.
- If local coupling is difficult to avoid during research prototyping, keep the exception narrow and revisit it before publishing or sharing the code.
