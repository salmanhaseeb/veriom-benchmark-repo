# Benchmark

This directory is the home for controlled benchmark cases used to evaluate
architecture-review, code-quality, and security-audit tools against this
repository.

## Current state

The application in this repository (as of the initial commit) is a **clean
baseline**: it follows the layered architecture described in
[`docs/architecture.md`](../docs/architecture.md) and the security practices
described in [`docs/security.md`](../docs/security.md), with no intentionally
introduced defects. It exists so that tools being benchmarked have a known-good
reference point before any defects are introduced.

## What will be added here

Future work will introduce **isolated, documented benchmark cases** under
[`benchmark/cases/`](./cases). Each case will:

- Live in its own subdirectory (e.g. `benchmark/cases/0001-sql-injection/`).
- Apply a small, self-contained defect on top of the clean baseline — for
  example, a specific OWASP-style vulnerability, an architecture-layering
  violation (e.g. a controller querying the database directly), a broken
  authorization check, or a code-quality issue.
- Include a short `README.md` describing exactly what was changed, why, and
  what a correct review of that case should flag.
- Be reversible (e.g. via a diff/patch or a dedicated git branch) so the
  baseline can always be restored.

This lets a reviewing tool be pointed at a specific case and evaluated
against a known ground truth, rather than against an unstructured pile of
unrelated issues.

## What is intentionally not here yet

No vulnerabilities, architecture violations, hardcoded secrets, or other bad
practices have been introduced into the baseline application. `benchmark/cases/`
is currently empty on purpose.
