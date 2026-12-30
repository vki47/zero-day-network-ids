# Public release checklist

## Preparation completed locally

- [x] Add the proposed root MIT software license and scoped CC BY 4.0 manuscript notice.
- [x] Document dataset-specific rights and third-party software attribution.
- [x] Prepare citation metadata and version history.
- [x] Update the root README with citation and license scope, without claiming a DOI.
- [x] Preserve the existing v2.0.0 tag, frozen evidence and archive.
- [x] Both authors' consent to the original-software MIT and manuscript CC BY 4.0 licenses confirmed by Vignesh on 2026-12-30.
- [x] Verify the canonical repository `vki47/zero-day-network-ids` is private and contains the same preprint as the existing public mirror. All new repository maintenance is directed only to the canonical repository.
- [x] Validate `CITATION.cff` against the official CFF 1.2.0 JSON Schema; YAML and schema validation passed.
- [x] Generate `Release_Packages/Zenodo/NetFlow-reproducibility-v2.0.1-candidate.zip` with scoped license notices and outer manifest, without altering the original ZIP; prepare deposit metadata using `prepare_publication.py`.
- [x] Verify 158 frozen research files and all 168 outer-manifest entries; run `verify_v2.py` successfully in the checkout and extracted candidate using Python 3.14.6. These are aggregate checks, not independent model replication.

## Must complete before public distribution

- [ ] Confirm the author-name split used for machine-readable citations and any verified ORCIDs.
- [ ] Review the four UQ dataset records, including whether public distribution and commercial reuse of the data-derived aggregates are allowed.
- [ ] Review third-party provenance, full Git history and PDFs/notebooks for private or restricted content. A basic text-pattern scan is not a comprehensive disclosure audit.
- [ ] Keep the main research repository private until the disclosure and rights review is complete; exclude local release kits, credential files, raw traffic, flow-level scores and checkpoints.
- [ ] Update the preprint data-availability statement and rebuild the PDF from LaTeX. A draft replacement is below. The attempted offline build could not obtain the required Tectonic bundle, so the checked-in source and PDF have deliberately not been changed independently.
- [ ] Verify the rebuilt PDF, then synchronize any separate preprint repository and arXiv preparation package with the final manuscript.
- [ ] Approve the final archive after checking data rights. The prepared candidate includes the upstream Apache-2.0 license for attribution; its frozen evidence is intact and the original v2.0.0 ZIP remains unchanged. Do not simply relabel it as fully MIT.
- [ ] Create a new packaging/documentation release (proposed v2.0.1, not a new experiment), rather than moving an existing tag.
- [x] Publish the preprint and verification package together in one [Zenodo record](https://zenodo.org/records/25791171), DOI `10.5281/zenodo.25791171`, on 2026-12-30. Both files, both licenses, and file checksums were verified against the local release files; the published manuscript and archive remain unchanged. Add the DOI to README and citation metadata.

## Proposed data-availability replacement

The University of Queensland distributes the four original NetFlow V3 datasets under the terms of their respective records. The authors maintain analysis code and aggregate evidence at https://github.com/vki47/zero-day-network-ids, with a versioned verification package for the reported research edition. Where supporting artifacts are not yet accessible, they can be requested from the corresponding author. Raw traffic, individual predictions and model binaries are not included. A full refit requires obtaining the UQ archives separately. The authors checked the saved aggregates in their own environment. Independent replication remains pending.

Once the repo and archival deposit are published, replace the conditional availability wording with verified access details and the version-specific archive DOI. Retain the dataset citations and independent-replication limitation in the final manuscript.
