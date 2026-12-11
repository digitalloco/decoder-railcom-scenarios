# Clause Index

> **Machine-generated file -- do not edit.** Generated from the
> scenario JSON files under `scenarios/` by
> `python -m decoder_railcom.clause_index` (or `make generated`).
> Edit the scenario files and regenerate.

Every clause the scenarios cite, by standard, with the scenarios
that cite it. A number in brackets is how many steps of the
scenario cite the clause. The requirement table with the gaps is
`coverage.md`.

## RCN-211 2026-07-27

| Clause | Scenarios |
| ------ | ------------------------------------------ |
| 5.1 | `silence-other-addresses` |
| 5.2 | `silence-other-addresses` |
| 5.3 | `pom-on-id12`, `silence-other-addresses` |

## RCN-212 2025-11-24

| Clause | Scenarios |
| ------ | ------------------------------------------ |
| 2.1 | `instruction-coverage` (8), `reserved-cv-forms`, `reserved-instructions` (4) |
| 2.2.1 | `broadcast-other-silent`, `instruction-coverage` |
| 2.2.2 | `broadcast-other-silent` |
| 2.3.1 | `broadcast-other-silent` |
| 2.3.2 | `broadcast-other-silent` |
| 2.3.3 | `broadcast-other-silent` |
| 2.3.4 | `broadcast-other-silent` (2) |
| 2.3.5 | `xf3-encoding` |
| 2.3.6 | `instruction-coverage` |
| 2.3.7 | `instruction-coverage` |
| 2.5.5 | `instruction-coverage` |

## RCN-213 2023-09-01

| Clause | Scenarios |
| ------ | ------------------------------------------ |
| 2.1 | `basic-accessory` |
| 2.3 | `silence-other-addresses` |

## RCN-214 2025-11-24

| Clause | Scenarios |
| ------ | ------------------------------------------ |
| 2 | `ch1-dynamic-resume`, `pom-read-back-to-back` |
| 2.2 | `reserved-cv-forms` |
| 2.4 | `pom-write-interrupted` (4), `pom-write-single-copy` (2) |
| 3.2 | `pom-short-form-single-copy` (3), `reserved-cv-forms` (2) |
| 4 | `capability-page`, `reserved-cv-forms`, `xpom-block`, `xpom-queue`, `xpom-read`, `xpom-write-benign` (4) |

## RCN-217 2025-11-24

| Clause | Scenarios |
| ------ | ------------------------------------------ |
| 2.5 | `missing-cv`, `pom-missing-cv` (2), `reserved-instructions` |
| 3 | `dcca-assign-long-address`, `dcca-bad-crc`, `dcca-foreign-uid`, `dcca-park-address-zero`, `empty-address`, `idle-silent`, `reserved-address-silence`, `silence-other-addresses`, `speed-dyn` |
| 3.1 | `cv-auto-stream`, `cvauto-after-off`, `dcca-assign-reserved`, `empty-address` (2), `function-groups` (5), `instruction-coverage`, `pom-write-interrupted`, `reply-soak`, `reserved-instructions` (6), `silence-other-addresses`, `speed-dyn` (2) |
| 3.2 | `basic-accessory` (2) |
| 3, Table 4 | `broadcast-silent`, `reserved-address-silence` (4) |
| 4.1 | `broadcast-other-silent` (7), `broadcast-silent`, `function-groups` (5), `reply-soak`, `silence-other-addresses` (6) |
| 4.2.4 | `pom-railcom-block` (3), `pom-readonly-write` (3), `xpom-block` (2) |
| 4.2.4, Table 9 | `pom-railcom-block`, `xpom-block` |
| 4.3.1 | `cv-auto-stream`, `cvauto-after-off`, `reserved-instructions` (2), `xf3-cv-auto` |
| 4.3.2 | `pom-railcom-block`, `pom-short-form-single-copy` |
| 5.1 | `ch1-dynamic-resume` (4), `ch1-id3-info` (2), `cv-identity-read` (2), `dcca-assign-long-address`, `dcca-assign-temporary-cvs` (8), `identify` (6), `pom-bit-verify`, `pom-read`, `pom-read-back-to-back` (10) |
| 5.1.1 | `capability-page-pom` (10), `dcca-assign-boundaries` (3), `dcca-assign-long-address`, `dcca-assign-reserved-mode` (8), `dcca-changecount` (2), `missing-cv` (4), `paging-window` (12), `pom-bit-verify`, `pom-id0-late` (3), `pom-on-id12`, `pom-railcom-block` (14), `pom-read` (5), `pom-readonly-write` (10), `pom-short-form-single-copy` (8), `pom-write-benign` (5), `pom-write-interrupted` (4), `pom-write-single-copy` (4), `xpom-block`, `xpom-write-benign` (4) |
| 5.1.2 | `capability-page-pom` (5), `ch1-dynamic-resume`, `dcca-changecount` (2), `paging-window` (4), `pom-railcom-block` (4), `pom-readonly-write` (6), `pom-short-form-single-copy` (2), `pom-write-benign` (2), `pom-write-interrupted` (2), `pom-write-single-copy` (2), `xpom-write-benign` |
| 5.1.3 | `ch1-dynamic-resume`, `pom-write-benign` |
| 5.2 | `ch1-address-alternation` (4), `ch1-dynamic-resume`, `dcca-address-sweep` (2), `dcca-assign-boundaries` (7), `dcca-assign-long-address` (2), `dcca-assign-reserved` (3), `dcca-assign-temporary-cvs`, `dcca-logon-assign`, `dcca-park-address-zero`, `identify`, `stored-session` |
| 5.2.1 | `ch1-dynamic-resume` (3) |
| 5.2.2 | `ch1-id3-info` |
| 5.2.2, Table 5 | `ch1-id3-info` |
| 5.2.3 | `silence-other-addresses`, `track-search` (4) |
| 5.2.4 | `long-address-zero` |
| 5.2, Table 11 | `dcca-address-sweep` (254), `dcca-assign-boundaries` (3), `dcca-assign-long-address` (3) |
| 5.3.1 | `xf1-location` |
| 5.5 | `dyn-variables` (7), `dyn-variables-lite` (7), `speed-dyn` |
| 5.5, Table 13 | `dyn-variables` (7), `dyn-variables-lite` (7) |
| 5.6 | `xpom-queue` (3), `xpom-read` (5), `xpom-write-benign` |
| 5.6.1 | `xpom-block` (2), `xpom-queue`, `xpom-read`, `xpom-write-benign` (2) |
| 5.6.2 | `xpom-write-benign` (2) |
| 5.6.3 | `xpom-write-benign` |
| 5.7 | `cv-auto-stream` (3), `cvauto-after-off` (4), `cvauto-id` (3), `xf3-cv-auto` (2), `xf3-encoding` (4) |
| 6.3 | `basic-accessory` |
| Table 2 | `dcca-ack-code` |
| Table 6 | `cvauto-id`, `pom-id0-late`, `xf1-location` |

## RCN-218 2026-07-27

| Clause | Scenarios |
| ------ | ------------------------------------------ |
| 1.4 a | `dcca-bad-crc` (3) |
| 1.5 | `dcca-ack-code` |
| 2.3 | `dcca-assign-boundaries` (3), `dcca-assign-long-address` (2) |
| 3.1 | `dcca-foreign-uid` (2), `dcca-reserved-commands` (7), `dcca-sequence-rules`, `dcca-session-rules`, `dcca-station-check` |
| 3.2 | `ch1-dynamic-resume`, `dcca-ack-code`, `dcca-address-sweep`, `dcca-assign-boundaries`, `dcca-assign-long-address`, `dcca-assign-reserved`, `dcca-assign-reserved-mode`, `dcca-assign-temporary-cvs`, `dcca-bad-crc`, `dcca-changecount`, `dcca-changeflags`, `dcca-clear-before-assign`, `dcca-foreign-uid`, `dcca-logon-assign`, `dcca-logon-enable` (2), `dcca-logon-enable-all`, `dcca-logon-enable-loco`, `dcca-park-address-zero`, `dcca-reserved-commands`, `dcca-select-after-assign`, `dcca-select-shortinfo`, `dcca-sequence-rules`, `dcca-session-rules` (2), `dcca-station-check`, `dcca-station-flag`, `dcca-station-series`, `dcca-unknown-data-space`, `dcca-writeblock-readonly`, `identify`, `select-reserved`, `session-wrap`, `stored-session` |
| 3.3 | `dcca-ack-code`, `dcca-select-shortinfo`, `dcca-sequence-rules`, `dcca-unknown-data-space`, `select-reserved` (2) |
| 3.3.1 | `dcca-bad-crc`, `dcca-clear-before-assign`, `dcca-select-after-assign`, `dcca-select-shortinfo`, `dcca-sequence-rules` (2) |
| 3.3.3 | `dcca-sequence-rules` (2), `dcca-writeblock-readonly`, `select-reserved` |
| 3.3.4 | `dcca-changeflags`, `dcca-clear-before-assign`, `dcca-select-shortinfo`, `dcca-station-flag` |
| 3.4 | `dcca-sequence-rules` (3), `dcca-unknown-data-space` (2) |
| 3.6 | `ch1-dynamic-resume` (2), `dcca-ack-code`, `dcca-address-sweep` (255), `dcca-assign-boundaries` (7), `dcca-assign-long-address` (4), `dcca-assign-reserved` (3), `dcca-assign-reserved-mode` (9), `dcca-assign-temporary-cvs` (11), `dcca-bad-crc`, `dcca-changecount` (2), `dcca-changeflags`, `dcca-clear-before-assign`, `dcca-foreign-uid`, `dcca-logon-assign` (2), `dcca-logon-enable`, `dcca-logon-enable-all`, `dcca-logon-enable-loco`, `dcca-park-address-zero` (5), `dcca-reserved-commands`, `dcca-select-after-assign`, `dcca-select-shortinfo`, `dcca-sequence-rules`, `dcca-session-rules` (3), `dcca-station-check`, `dcca-station-flag`, `dcca-station-series` (21), `dcca-unknown-data-space`, `dcca-writeblock-readonly`, `select-reserved`, `session-wrap` (3), `stored-session` (3) |
| 4.1 | `dcca-assign-long-address`, `dcca-bad-crc`, `dcca-clear-before-assign`, `dcca-logon-assign`, `dcca-logon-enable`, `dcca-park-address-zero`, `dcca-reserved-commands`, `dcca-select-shortinfo`, `dcca-session-rules`, `dcca-station-check`, `dcca-unknown-data-space` |
| 4.2 | `dcca-address-sweep`, `dcca-assign-long-address` (2), `dcca-assign-reserved-mode`, `dcca-bad-crc`, `dcca-changecount` (3), `dcca-changeflags` (4), `dcca-clear-before-assign`, `dcca-foreign-uid`, `dcca-logon-assign`, `dcca-logon-enable`, `dcca-logon-enable-all`, `dcca-logon-enable-loco`, `dcca-park-address-zero` (3), `dcca-reserved-commands`, `dcca-select-after-assign`, `dcca-select-shortinfo` (2), `dcca-session-rules` (3), `dcca-station-check`, `dcca-station-flag` (2), `dcca-station-series`, `dcca-unknown-data-space` |
| 5 | `data-spaces-cv` |
| 5.1 | `dcca-assign-reserved`, `dcca-clear-before-assign`, `dcca-select-shortinfo` (2) |
| 5.3 | `data-spaces-cv` |
| 5.4 | `data-spaces-cv` |
| 5.8 | `dcca-writeblock-readonly` |
| 6.2 | `data-spaces-cv` (3) |
| 6.3 | `dcca-station-check` (2) |
| 7.1 | `dcca-assign-temporary-cvs`, `dcca-park-address-zero` (2), `dcca-select-shortinfo`, `dcca-session-rules` (3), `dcca-station-flag`, `dcca-station-series` (20), `session-wrap` (2), `stored-session` (2) |
| 7.2 | `dcca-logon-enable-all`, `dcca-logon-enable-loco` |
| Annex D | `dcca-assign-boundaries` (3), `dcca-assign-reserved` (3) |

## RCN-225 2026-07-27

| Clause | Scenarios |
| ------ | ------------------------------------------ |
| 2.1 | `capability-page` (3), `capability-page-pom` (8), `data-spaces-cv`, `paging-window` (3), `pom-on-id12`, `pom-railcom-block` (2), `pom-readonly-write` (2), `silence-other-addresses` |
| 2, CV8 | `pom-railcom-block`, `xpom-block` |
| CV1 | `identify` |
| CV7 | `identify` |
| CV8 | `identify` |
| CV12 | `cv-identity-read` |
| CV17 | `identify` |
| CV18 | `identify` |
| CV28 | `ch1-dynamic-resume` (2), `ch1-id3-info`, `cv-identity-read`, `identify` |
