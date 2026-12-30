"""Run with: python3 .claude/hooks/test_guard_git_push.py"""

import json
import pathlib
import subprocess
import sys
import unittest

GUARD = pathlib.Path(__file__).with_name("guard_git_push.py")

ASK = [
    "git push",
    "git push origin",
    "git push -u origin",
    "git push --set-upstream origin",
    "git push --no-verify origin",
    "git push --tags",
    "git push 2>&1",
    "git push origin 2>&1",
    "git push origin > out.log",
    "git push origin HEAD",
    "git push -u origin HEAD",
    "git -C backend push",
    "git -C /tmp/work/tree push origin",
    "git -c push.default=current push origin",
    "cd backend && git push",
    "git commit -m 'x' && git push",
    "git commit -m 'x'\ngit push origin",
    "bash -c 'git push'",
    "echo $(git push)",
    "git push origin :old-branch",
    "git push origin :refs/heads/old-branch",
    "git push origin --delete old-branch",
    "git push -d origin old-branch",
    "git push --mirror origin",
    "git push --prune origin refs/heads/x",
    "git push --all origin",
    "git push origin main",
    "git push origin HEAD:main",
    "git push origin abc123:refs/heads/main",
    'git push origin "$branch"',
    "git push -uf origin feature/x",
    "git push origin +feature/x",
    "git -C /tmp/wt push --force origin feature/x",
    "git push origin 'unterminated",
    "git push origin # publish the current branch",
    "git push origin # to feature/x",
    "git push origin;# comment",
    "git push origin feature/x # note\ngit push",
    "git status # trailing backslash \\\ngit push",
    "git push --recurse-submodules on-demand origin",
    "git push --recurse-submodules check origin",
    "git push origin \\\n# note",
]

PASS = [
    "git status",
    "git push origin feature/x",
    "git push -u origin feature/x",
    "git push origin feature/x 2>&1 | tail -3",
    "git -C frontend push origin docs/main-page",
    'git push --no-follow-tags --recurse-submodules=no origin "$sha":refs/heads/docs/x',
    "git push origin abc123:refs/heads/chore/x && git ls-remote --heads origin chore/x",
    "git push origin refs/tags/v1.2.0",
    "git commit -m 'docs: explain git push' && git push origin feature/x",
    "git commit -q -m \"$(cat <<'EOF'\nbody\ngit push\nEOF\n)\"",
    "gh pr create --title 'x' --body 'run git push first'",
    "git log --grep push",
    "echo push",
    "git push origin feature/x # don't stop",
    "# git push\ngit status",
    "git push origin 'feature/#12'",
    "git push origin feature/a#1",
    "git commit -m 'fix # 12' && git push origin feature/x",
    "git commit -m \"title\n\n# heading\" && git push origin feature/x",
    "git push --recurse-submodules on-demand origin feature/x",
]


def decision(command):
    payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})
    result = subprocess.run(
        [sys.executable, "-I", str(GUARD)], input=payload, capture_output=True, text=True, check=True
    )
    if not result.stdout:
        return None
    return json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"]


class GuardGitPushTest(unittest.TestCase):
    def test_asks_before_risky_pushes(self):
        for command in ASK:
            with self.subTest(command=command):
                self.assertEqual(decision(command), "ask")

    def test_stays_silent_otherwise(self):
        for command in PASS:
            with self.subTest(command=command):
                self.assertIsNone(decision(command))


if __name__ == "__main__":
    unittest.main()
