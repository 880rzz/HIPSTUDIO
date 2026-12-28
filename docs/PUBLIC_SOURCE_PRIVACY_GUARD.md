# Public source privacy gate

HIPStudio's source repository is public. Store only explicitly reviewed public
website material here, including on branches and pull requests. Never commit
mail/CRM exports, private client records, unpublished source material, passwords,
credentials, raw correspondence, or unreviewed attachments. No confidential
documents belong in CI fixtures; use invented data only. Keep working research
and rights-held media outside this repository.

Before committing, stage only reviewed files and run:
```sh
python3 tools/test_public_source_privacy.py
python3 tools/check_public_source_privacy.py --working-tree
```
Before pushing, scan every newly publishable commit (not just the latest tree).
For a simple single new commit the pre-push command is:
```sh
python3 tools/check_public_source_privacy.py --source --git-ref HEAD
```
For a series of commits, invoke that command on each SHA from the reviewed
remote-base range, including branches/tags that will become public. Do not push
if any scan exits nonzero. Run the approved guard and policy from a trusted
checked-out version; this local pre-push procedure is not a remotely enforced
hook. No remote access/protection policy is changed by this gate.

The public deployment workflows independently scan immutable source and the actual
assembled upload directory, before uploading. Values and raw content are not
logged. Unknown file types and unapproved document/archive imports fail closed.
Four existing public-reference gzip JSON paths are allowed, decompressed and
scanned. No raw public document is currently approved. To allow a genuine public
PDF/contact export later, independently verify exact bytes, all pages, hidden
metadata, comments/revisions/sheets and rights, then add a narrow exact path,
SHA-256, public HTTPS source and review basis in the policy. Public business
contact details are not automatically treated as private customer records.

The held commercial-30 stable path/alias and three exact legacy web variants
are denied by identifier/digest. Do not re-encode or crop held images to avoid
this gate; review provenance and publication rights before any new visual.
The guard cannot recognize all renamed/transformed image variants, secrets,
private facts, image pixels, hidden metadata or obfuscated data. Approved
document exceptions are human review, not automated privacy certification.
No high-confidence findings is not a guarantee of no confidential information.
CI cannot undo a public push or remove previously published history or copies.
History remediation and protection changes are separate, explicitly authorized
operations.
