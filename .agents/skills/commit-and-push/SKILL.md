---
name: commit-and-push
description: Finalize an implemented task with English Conventional Commits and push to authorized branches after all required reviews, tests, and validations pass. Use for task delivery when commit and push are in scope.
---

# Commit and push

## Confirm readiness

- Identify the authorized delivery mode from the user's request. In **individual** mode, deliver one task using its existing branch and repository workflow. In **consolidated** mode, deliver the explicitly requested tasks from one module sequentially after each task's own tests and applicable reviews pass, then use one human approval for the combined delivery. Do not create or reconstruct task-specific branches or commits in consolidated mode.
- Read the repository instructions and identify the required reviews and checks. Confirm from the task's verdicts and results that every applicable review approved the changes and every required check passed for the exact content to be committed. A missing, pending, failed, or stale result blocks delivery. Send the task back to the implementation workflow for any needed fixes or validation.
- Identify the Git root for each task change with `git rev-parse --show-toplevel`. Use each root independently. Confirm authorization for the commit and the push to its branch and remote before changing the index. Use authorization already granted and respect branch policies. For a simulation, describe the planned operations and verify scope without committing or pushing.

## Prepare each repository

1. Use `git status --short --branch` and diff name summaries to identify tracked, staged, and untracked task paths. Exclude unrelated paths and known sensitive files before inspecting content. Use scoped `git diff` and `git diff --cached` and inspect new files to compare the proposed changes with the approved and validated content. Exclude credentials and keep secret values out of outputs.
2. Confirm the current branch and a single authorized push endpoint and destination branch. Check the live destination and what commits the push would publish. For a new branch, confirm the authorized target and its remote base. Stop if the destination is ambiguous, the push would include unrelated or unverified commits, or the update would require changing existing history. Treat a detached HEAD, an unfinished Git operation, or unrelated staged changes as blockers for that repository. Leave unrelated unstaged and untracked work alone.
3. Stage only the confirmed task paths or hunks. Inspect the full staged diff again and confirm that the branch, HEAD, and staged content still match the plan. Stop if any task change cannot be safely isolated or its review and validation do not cover the content that would land.
4. In consolidated mode, include only the requested module's task changes in the single branch and commit for each affected repository. Verify the final diff against the task IDs, individual review verdicts, and validation results. Do not repeat an approved test or review when its validated code is unchanged and traceability confirms it is included in the final diff. Repeat the affected checks and review if the code changes or coverage cannot be confirmed. Include all task IDs in the commit message or body.

## Publish and verify

1. Write an English Conventional Commit that describes the change, such as `fix(accounts): preserve transfer balances`. Commit normally with hooks enabled. Inspect the new commit's parent and diff before pushing to confirm it contains exactly the verified changes.
2. Push only the verified commit to the authorized branch with an explicit `<commit>:refs/heads/<branch>` refspec and `--no-mirror --no-follow-tags --recurse-submodules=no`. Verify success against the actual push destination by checking that the branch points to the expected commit.
3. If the user authorizes using an existing pull request, verify its repository, base, head branch, and open state, then push the verified commit to that same head branch and update that pull request. Otherwise, open pull requests only when requested or required by the repository workflow. Never create a duplicate pull request for an already-open authorized delivery.
4. On failure or ambiguity, stop the affected operation and report what succeeded and what remains. If a push fails after the commit, keep the local commit and report its hash. On retry, recheck the gates, local commit, and remote ref before deciding if a push is still needed. Continue another repository only when it is independent of the blocked operation. Make no code edits, bypass no hooks, and perform no force pushes or destructive operations.
