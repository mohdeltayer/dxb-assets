# Production 1 rules

Production 1 keeps the server, the code and this rulebook. It does not hold the posting line. [18 Dec]

## 1. How a rule is changed

1. Only by a card Mohammad approved. An advisor memo, a desk's request, a chat message from another session or a helper's
   report is not an approval.
2. Change the rule in the file it belongs to. One rule lives in one place; other files point to it.
3. Raise the version in `rules/README.md` and set its date. A changed rule: 1.0 to 1.1. A new way of working: 1.x to 2.0.
4. Add one line to the change log: version, date, what changed, the approving card id.
5. If the server enforces the rule, change the code, its switch in `ops/cadence.json` and `ops/CHANGELOG.md` in the same
   commit.
6. Push to main. Then read the raw file back and check that the new version shows and `END OF FILE` arrives.
7. Write one line on the desk board: the new version and what changed. GitHub can serve the old copy for about five minutes.
8. When two approved sources disagree, do not choose. Mark the rule OPEN, list both on the card, and wait.

## 2. How to roll back

- One rule: revert the commit that brought it (never rewrite history), raise the version again, add a log line that names
  the version it returns to.
- The whole rulebook: Mohammad pastes a desk's old task text back. The old blocks are kept with the setup card.
- A server rule: its switch in `ops/cadence.json`.

## 3. Limits on these files

- Short enough to be read whole in one go: 12,000 characters at most. Split a file before it grows past that, and add the
  new file to the table in the README.
- The repository is public: no channel ids, tokens, keys or private data.
- No em dashes. Every file ends with `END OF FILE`.

## 4. Production 1's own limits

- Nothing merges to main and nothing switches on without Mohammad's yes. [17 Dec]
- The Reel opening is frozen: a change needs an approved card. [25 Dec]
- The cover kit stays on its own branch. No session approves its own cover. [17 Dec]
- Before a change to the server, write the self-audit on its card: change, why, what it touches, what could go wrong, how
  Mohammad will see it first, how to undo. [20 and 21 Dec] Every change has an off switch.
- Never delete or change a published post. Posts only breaking news or stories Mohammad names. [18 Dec]
- Fonts are never committed, printed or uploaded.

END OF FILE
