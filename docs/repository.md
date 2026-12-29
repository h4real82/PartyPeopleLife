# Repository playbook

## Work tracking

Use GitHub Issues as the source for work and pull requests as the record of changes. New issues get `status: needs triage`. During triage, clarify acceptance criteria, add the relevant labels, and remove the triage label once the next action is clear. Use `status: blocked` only with the blocker recorded. Milestones represent agreed outcomes. Add items to the linked Project once it exists and keep its status aligned with the issue.

## Patches and releases

Start from current `main`. Use a focused branch, link the issue in the pull request, and attach evidence for the affected behavior. Verify the check results and resolve discussions before merging. Squash merges preserve one commit per change. GitHub removes the source branch after merge. Preserve branches with unique work until their owner confirms disposition. Prune local remote-tracking references with `git fetch --prune`.

Publish releases only when the release scope and version are established. Include changes and known limitations in release notes.

## Automation and documentation

GitHub Actions checks repository hygiene and assigns the triage label. Keep action revisions pinned and grant each job the minimum repository permissions it needs. Extend the checks with the actual build, tests, and dependency review when the application stack lands.

Update README for changes to user-facing behavior or setup. Keep policies and technical instructions in versioned files. The wiki serves as a navigation entry point to those files.
