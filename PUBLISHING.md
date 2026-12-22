# Research publishing protocol v1

## Conversation command

In any ChatGPT conversation with GitHub access, say: **Prepare a research website update for [project] from these findings.** The assistant should retrieve the current catalog and this protocol, construct a publication proposal, and show a preview. Explicitly say **Publish this approved update to my research site** after reviewing the proposed public content. Approval is scoped to that exact content and its artifacts. Do not push unapproved drafts to this public repository (including public branches and PRs).

## Required proposal (Markdown)

- Research area and project ID/title
- Research question and rationale
- Methodology and scope
- Findings and evidence (distinguish synthetic, live, experimental and independently reproduced)
- Artifacts (title, type, stable public URL, provenance, version/commit, license or permission)
- Relationships to existing projects
- Status and date
- Limitations, unresolved issues and public disclosure review

## JSON catalog

Read `docs/research.json` and `schema/research.schema.json`. Modify only the applicable records; existing IDs are stable. Each project belongs to a group; artifacts and publications reference the group ID. Add a timeline record only for a dated milestone backed by a public reference. The catalog is the presentation index; repositories, papers and public data publishers remain authoritative. Prefer full-commit GitHub links and DOI links, and label drafts and prototypes accurately. No private repository links as public evidence. Never copy credentials, private chat text, unpublished private data or employer-confidential material; confirm rights before adding any new file. Any public preview should disclose whether an artifact is synthetic, approximate or live.

## Approved workflow

1. Read current main and source evidence. Check visibility, licensing, provenance and link reachability. Prepare the proposal privately in the conversation; do not push until explicit owner approval.
2. On approval, update the JSON catalog plus any approved publicly redistributable assets. Validate with `python tests/check.py`. Preview with a local HTTP server and check desktop/mobile layout, filters, links and interactive artifacts.
3. Commit the approved changes to a branch of this public repository, open a PR against main, and merge only after successful checks and the approved scope is preserved. For a connector-only session, use GitHub file/commit/PR tools. Do not change source repositories. If branch/PR creation requires intervention, report it.
4. GitHub Pages publishes the main/docs branch. Check the Pages deployment and live URL, confirm the approved entries and artifact links, report commit and deployment status. Do not claim deployment if not observed.

A public GitHub branch is not private staging. Approval must happen before the first public write. If access to a private artifact is not established, omit it rather than creating dead links or publishing it without permission.
