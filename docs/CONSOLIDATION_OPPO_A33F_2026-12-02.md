# OPPO A33f branch consolidation — 2026-12-02

## Result

Created the new published branch `oppo-a33f` from the verified source baseline
`phase2/c7-sepolicy-integration` and applied the reviewed source/documentation/test
changes from the published Arena branch.

- Base branch: `phase2/c7-sepolicy-integration`
- Base commit: `ce37015e51f0aa679670d81449c042f1925b9b09`
- Arena source commit reviewed: `7c960520865514f35c7078ec59a061fa9ad22fcb`
- Consolidated branch before this report: `7ebeec770f579814eceee6ffb691eb20289a772b`
- Default branch remains `lineageos-17.1`; it was not changed.
- Original branches were preserved; no branch was deleted, force-pushed, reset, or rewritten.

## Branch reconciliation

The following published branches are ancestors/subsets of the C7 integration baseline
and their source changes are already included:

- `phase1/source-cleanup`
- `phase2/c4-p0-remediation`
- `phase2/c7-selinux-audit`

The C7 baseline was 40 commits ahead of `lineageos-17.1` at inspection.

`phase2/g0-verified-fixes` had one unique commit relative to C7. That commit only
changed `C7_SEPOLICY_AUDIT.md` (44 added lines). It was not copied verbatim because
the consolidated branch retains the newer, updated C7 audit from the Arena source
commit. `G0_RECONCILIATION.md` was checked and is identical to the Arena branch's
historical report. No G0-only device source code was omitted.

The Arena branch was not a descendant of C7 in Git history. Its source tree was
reviewed and its changes were applied onto the new C7-based branch as focused file
commits; this is a content integration, not a Git ancestry merge of the Arena commit.

## Integrated Arena changes

- Aligned `PRODUCT_DEVICE`, `PRODUCT_MODEL`, OTA assertion, local module gate,
  vendor paths and device checkout references to A33f.
- Retained `lineage_A33` / `lineage_A33-userdebug` as the existing build alias.
- Removed the three dangling `proc_touchpanel` allow rules from
  `sepolicy/system_server.te` and `sepolicy/vold.te`.
- Preserved enforcing SELinux configuration and
  `SELINUX_IGNORE_NEVERALLOWS := false`.
- Retained existing fstab, ZRAM/LZO, sensor HAL and WCNSS corrections.
- Removed duplicate product properties and duplicate sound-monitor assignment.
- Added the A33f remediation report, before/after source evidence, repository-state
  snapshot, host-only regression tests and their recorded output.
- Updated README and C7 audit documentation to distinguish source fixes from
  build/runtime verification.

## Validation evidence

- GitHub compare confirms `oppo-a33f` is 14 commits ahead of
  `phase2/c7-sepolicy-integration`, with no commits behind it.
- The branch contains the Arena source-contract test suite (13 tests).
- The Arena branch contains a recorded host test result: 13 tests passed on
  2026-12-02. This result is inherited evidence; the tests were not re-executed
  against the new branch during this GitHub-only operation.
- No GitHub Actions runs or commit status checks were returned for the consolidated
  branch tip.
- No Android ROM build, kernel build, SELinux policy compile, neverallow compiler
  validation, device boot, or runtime AVC test has been performed here.

## Remaining blockers

1. Re-run `python3 -m unittest discover -s tests -v` on the consolidated branch.
2. Sync a full LineageOS 17.1 / Android 10 workspace and verify all declared
   dependencies and the `device/oppo/A33f` checkout layout.
3. Compile the complete SELinux policy with neverallow enforcement enabled.
4. Resolve any real policy/build errors without permissive mode or neverallow bypass.
5. Build the ROM and kernel using the exact target configuration.
6. Verify board ID, vendor blobs, HAL compatibility and boot/runtime behaviour on
   the physical OPPO A33f. Flashing/booting still requires explicit user approval.

## Status

**FIXED-SOURCE:** consolidated source changes are present on `oppo-a33f`.

**NOT-TESTED:** the inherited 13-test result has not been reproduced on this new
branch in this session.

**BLOCKED:** full Android/SELinux build and physical-device validation require the
missing build workspace and handset.

This branch is a consolidated development baseline, not a verified flashable ROM.
