# Cover views (blocker B, 17 Dec 2026)

A viewer that is not the story's generator writes one JSON file here per cover it judged:

    {"story": "<story id>", "rev": "<revision>", "verdict": "PASS" | "BLOCK", "viewer_session": "<its own session id>",
     "cover_sha256": "<sha256 of the cover file judged>", "reasons": ["..."]}

A push of such a file starts `.github/workflows/coverkit-view.yml` on the render server. That run asks GitHub for an
OIDC token (audience dxb-coverauth) and calls `authority.sign_review`, which checks the token against GitHub's keys and
reads the reviewer from it (the view workflow and its run id), never from the file. It refuses when the run is the one
that built the story or when `viewer_session` is the generator's session. A chat session cannot mint the token, so it
cannot sign a review of anything, its own cover included.

Shadow only: nothing here releases a render or a post until Mohammad switches enforcement on.
