# Spec

**User:** a developer who gets a bug report for a project they don't know by heart.

## Acceptance criteria
1. Given a report and a project folder, it lists files with the most likely one first, with a chance and plain reasons for each.
2. It uses file names, dotted module names and error traces in the report, on Linux and Windows paths. A name that doesn't exist changes nothing.
3. It uses similar past commits when there is git history, and works without it.
4. It only reads. No project code is run, links are not followed, and test files and installed packages are left out.
5. On projects it was not fitted on, the share of reports with a right file in the first five is measured against the best simple rule found.
6. The demo runs offline and writes one self-contained page that works on a phone.

## Out of scope
Fixing the bug, naming the exact line, and reading screenshots.
