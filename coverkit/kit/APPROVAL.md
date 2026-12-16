# Unattended mode | trust and decisions

An independent AI can clear routine work. Approval comes from the scheduler's independent session ledger, not from a field the generator writes. There is no always-on human review requirement. A technical cover PASS, a successful delivery test and a permission to publish are three distinct decisions.

## Two viewing moments

1. Before the build, the copy-and-fact session verifies sourcing, attribution, title, dates, numbers, certainty and rights against the revision. Store its event ID and time. Never accept an event from the generating session.
2. Before full render, a different session from the builder views the actual composed PNG, the 3:4 tile, the small preview, subject boxes and any diagnostics alongside approved source references and the cut plan. It must verify what is depicted, approve the exact still, and resolve every eligible REVIEW explicitly. This is the cover viewEvent, not a claim to have seen the final video. This step can be another task in the existing independent viewing session.
3. Only after a successful independent release and all pre-existing gates may the full renderer start. After encoding, run delivery.py and the newsroom's existing independent final viewing of the actual MP4. Bind that separate decision to the MP4 hash and the live revision before publishing. A still reviewer cannot sign off an unseen video. No release, no full render. No final viewing, no scheduling.

## Proof, not two names from the same job

The deployment adapter must obtain the active event record from an authenticated scheduler query using its own immutable story ID and revision, never taking an authority path or a session ID on faith from the job. Resolve aliases to canonical, globally unique session IDs. Keep the live snapshot and receipts outside generator-writable directories. The authority verifies event ownership, independence, timestamps, approving principal and revocation. Only the authority may record the exact receipt digest. The file interface is an adapter for a trusted service, not a cryptographic identity provider. A JSON file supplied by the generator proves nothing; if that is the only available input, hold. Use disjoint worker roles, read-only mounts, live recheck and queue idempotency in the real system.

The receipt and independently sourced ledger record must both contain the same nonempty strings for:

    storyId, revision, risk, generatorSession, copySession, judgeSession,
    copyEvent, buildEvent, viewEvent, judgePrincipal

The receipt additionally contains:

    {
      "kind": "independent-ai",
      "decision": "APPROVED",
      "reviewer": "<exact judgePrincipal>",
      "hashes": "<replace with the entire hashes OBJECT of the independently viewed report>",
      "viewedStill": "<same SHA-256 as hashes.still>",
      "cleared": {}
    }

Use a reason for each and only each REVIEW code, for example {"WORD_COUNT":"Two-word official title, full qualifier remains on line 2"}. Never manufacture reasons or copy a PASS automatically. The authority-only fields are:

    {
      "active": true, "copyApproved": true, "viewApproved": true,
      "receiptSha256": "<SHA-256 of exact receipt file bytes>",
      "copyAt": 100, "builtAt": 110, "viewedAt": 120, "expiresAt": 900
    }

The numbers illustrate order only. Supply actual Unix seconds, strictly ordered copyAt < builtAt < viewedAt ≤ now < expiresAt. Reject mismatched, blank, stale or revoked values. Copy and viewing sessions can coincide with one another but neither may equal the generator. All three event IDs must differ. The caller must also validate provenance and current authority for each event. Bind the live revision to inputs beyond the kit: source set, title and claim status, rights, imagery, timeline, audio, renderer and publication metadata. Never accept a previous revision or issue a new one merely to reset attempts.

## REVIEW policy

| Signal | Who can resolve it |
|---|---|
| WORD_COUNT, EYE_POSITION, FACE_BALANCE, LOW_CONFIDENCE | Independent judge, explicit evidence in cleared. All hard geometry still mandatory. |
| FACE_COUNT, UNEXPECTED_FACE, DETAIL_UNVERIFIED with no prior box | Independent judge must additionally supply receipt.subjectBoxes: one integer [x,y,w,h] per required subject, right first, ≥32 px each dimension, wholly within the corresponding approved region. Require semantic match and no lost subjects. Otherwise retry or quarantine. |
| FLAT_ART, DETAIL_FLAT, DETAIL_TOO_SMALL | Owner only, in addition to independent viewing. Require a separate owner event and explicit rationale. No automatic timeout override. |
| Existing stale detail approval, changed inputs, missing authority, unrecognised reasons | Not overridable. Fix the evidence, reapprove the correct inputs or escalate to the owner. |
| BLOCK, ERROR, demo assets, self-approval, failed delivery or failing existing gates | Neither an AI nor owner receipt can force these through. Correct and recheck. |

## Risk policy

- routine: autonomous if the above checks and independent viewing pass. An owner veto always holds.
- risky: confirm delivery and persist ownerNotifiedAt in Unix seconds for the incident. Keep existing 1,800-second minimum; a veto always holds. An explicit approval requires ownerDecision="APPROVED", ownerEvent and ownerAt after notification for this revision. Without a reply, require trusted timeoutRoute="report", notificationDelivered=true, inboxStatus="NO_REPLY", a fresh inboxCheckedAt (within 60 seconds, after timeout and viewing), reportCopyApproved=true and the exact تقرير badge. Check the report wording and attribution across all output surfaces. If missing, route for relabelling, fresh independent copy review, recomposition, new hashes and viewing. Never edit a released file. A later viewing may reuse the original clock only with sameIncident=true from the authority on the report path. Never use silence for an owner-only exception. Recheck live before enqueue; do not auto-clear missing evidence.
- exceptional: hold even if an automated judge approves. Requires the existing owner escalation flow and a newly authorised revision. No automatic downgrade.

The adapter supplies owner evidence from the protected ledger, never the builder or AI. For routine owner-only visual cases, ownerAt must be at or after viewedAt. On any veto, ambiguity, unverifiable independence or missing final video decision, isolate that story and keep the rest of the queue running.
