#!/usr/bin/env python3
"""PreToolUse guard that asks before a risky `git push`.

Permission patterns cannot express "no explicit destination", and a trailing `:*`
is read as a wildcard, so `git push origin :branch` cannot be matched either.
The guard only asks. It never approves: without output the normal rules apply.
"""

import json
import re
import shlex
import sys

PUNCTUATION = "();<>|&\n"
SHELLS = {"bash", "sh", "zsh"}
GIT_VALUE_OPTIONS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env"}
PUSH_VALUE_OPTIONS = {"--push-option", "--repo", "--receive-pack", "--exec", "--recurse-submodules"}


def strip_heredocs(command):
    """Drop heredoc bodies, which are data, so that text in them is not read as a command."""
    lines = command.split("\n")
    kept = []
    index = 0
    while index < len(lines):
        line = lines[index]
        kept.append(line)
        index += 1
        match = re.search(r"(?<!<)<<-?\s*\\?['\"]?([A-Za-z_]\w*)", line)
        if match:
            end = next((i for i in range(index, len(lines)) if lines[i].strip() == match.group(1)), None)
            if end is not None:
                index = end + 1
    return "\n".join(kept)


def strip_comments(command):
    """Drop shell comments: an unquoted `#` that starts a word, up to the end of its line."""
    kept = []
    quote = None
    escaped = comment = False
    word_start = True
    for char in command:
        if comment:
            if char != "\n":
                continue
            comment = False
        if escaped:
            escaped = False
            if char != "\n":  # a line continuation does not start or end a word
                word_start = False
        elif char == "\\" and quote != "'":
            escaped = True
        elif quote:
            if char == quote:
                quote = None
        elif char == "#" and word_start:
            comment = True
            continue
        else:
            if char in "'\"":
                quote = char
            word_start = char in " \t\r" or char in PUNCTUATION
        kept.append(char)
    return "".join(kept)


def segments(command):
    """Split a command line into the word lists of its simple commands."""
    code = strip_comments(strip_heredocs(command)).replace("\\\n", " ")
    lexer = shlex.shlex(code, posix=True, punctuation_chars=PUNCTUATION)
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    words = []
    redirect_target = False
    for token in lexer:
        if token and all(char in PUNCTUATION for char in token):
            if "<" in token or ">" in token:
                if words and words[-1].isdigit():
                    words.pop()
                redirect_target = True
                continue
            yield words
            words = []
        elif not redirect_target:
            words.append(token)
        redirect_target = False
    yield words


def check_push(args):
    """Return why the arguments of `git push` need confirmation, or None."""
    positionals = []
    index = 0
    while index < len(args):
        arg = args[index]
        if arg == "--":
            positionals += args[index + 1:]
            break
        if arg.startswith("--"):
            name = arg.split("=", 1)[0]
            if name in {"--delete", "--mirror", "--prune", "--all", "--branches"}:
                return f"`git push {name}` can delete or update several remote branches"
            if name.startswith("--force"):
                return "force push"
            if arg in PUSH_VALUE_OPTIONS:
                index += 1
        elif arg.startswith("-") and len(arg) > 1:
            flags = arg[1:].split("o", 1)[0]
            if "d" in flags:
                return "deletes a remote branch"
            if "f" in flags:
                return "force push"
            if arg.endswith("o"):
                index += 1
        else:
            positionals.append(arg)
        index += 1

    refspecs = positionals[1:]
    if not refspecs:
        return "no explicit destination branch"
    for refspec in refspecs:
        if refspec.startswith("+"):
            return "force push"
        if refspec.startswith(":"):
            return "deletes a remote branch or pushes all matching branches"
        destination = refspec.rsplit(":", 1)[-1]
        if destination in {"", "HEAD", "@"} or "*" in destination or "$" in destination:
            return "no explicit destination branch"
        if destination in {"main", "heads/main", "refs/heads/main"}:
            return "pushes to main"
    return None


def check_command(command):
    for words in segments(command):
        for index, word in enumerate(words):
            name = word.rsplit("/", 1)[-1]
            rest = words[index + 1:]
            if name in SHELLS:
                for position, option in enumerate(rest[:-1]):
                    if re.fullmatch(r"-[a-z]*c", option):
                        reason = check_command(rest[position + 1])
                        if reason:
                            return reason
                        break
            elif name == "git":
                start = 0
                while start < len(rest) and rest[start].startswith("-"):
                    start += 2 if rest[start] in GIT_VALUE_OPTIONS else 1
                if rest[start:start + 1] == ["push"]:
                    reason = check_push(rest[start + 1:])
                    if reason:
                        return reason
    return None


def main():
    command = json.load(sys.stdin).get("tool_input", {}).get("command", "")
    if "push" not in command:
        return
    try:
        reason = check_command(command)
    except ValueError:
        reason = "could not read a command that mentions push" if "git" in command else None
    if reason:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": f"git push needs confirmation: {reason}.",
        }}))


if __name__ == "__main__":
    main()
