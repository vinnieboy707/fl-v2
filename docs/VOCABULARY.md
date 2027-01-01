# Vocabulary — fl-v2

PURPOSE: Define the words this repository uses to claim a result, one meaning each.

A word without a definition here is not used to claim a result. Each term names its
source and the check that fails when the term stops being true.

## Term: complete
- Plain meaning: a project, component or item is complete only when its full check was run on the current code, exited 0, and showed every test passed, strict lint clean, strict TypeScript clean and strict Python clean (each where this project uses that language or tool). A check that was not run, was skipped, or did not exit 0 means not complete. A code change after the check makes the claim out of date until the check is run again.
- Source: AGENTS.md rule `complete-definition`; README.md "Status".
- Enforced by: `scripts/agents_rules.py` :: `complete-definition` and `tests/test_vocabulary.py` :: `test_complete_definition_requires_every_strict_clause`
