# The Scenarios

Two rules shape every scenario. First, a mismatch is a `FAIL` only
where the clause is unambiguous. Where the standard allows other
replies, a mismatch is a `DEVIATION` and nothing more. Second, where
a clause can be read more than one way, no decoder reply can decide
which reading is right. The scenario records which reading one
decoder is consistent with. A reading (one way to understand an unclear clause)
is evidence for a question to the RailCommunity, never a
ruling on the standard.

One table per functional area, under the standard whose requirement
the area tests. The folder names the standard and the area; `depth`
and `status` are fields in the file (`docs/reference/scenario-format.md`,
"Folders" and "Depth and status"). In the tables, *triage* marks a
triage-depth scenario and *full* a full-depth one. *Tentative* marks
a scenario that records a reading, with its U id from
`docs/reference/coverage.md`. All others are light and firm.

## The areas

### `rcn-217/silence/` (6 scenarios)

Silence. No reply where the standard forbids one: broadcast, idle,
reserved and other addresses, and the empty address.

| Scenario | Checks |
| -------- | ------ |
| `broadcast-other-silent` | *triage* No reply to function group packets and emergency stops to address 0 |
| `broadcast-silent` | *triage* No reply to a speed packet to the broadcast address 0 |
| `empty-address` | *triage* Channel 2 silent for another address; own address still in channel 1 |
| `idle-silent` | *triage* No reply to the idle packet |
| `reserved-address-silence` | *triage* No reply to addresses 232, 252, 253 (channel 1) and 255 not idle |
| `silence-other-addresses` | Own address in the long form, accessory packets, global commands and the track search draw nothing |

### `rcn-217/channel-1/` (5 scenarios)

Channel 1. The address datagrams, their alternation, the dynamic use
with CV28 bit 2, the long address 0 and the track search.

| Scenario | Checks |
| -------- | ------ |
| `ch1-address-alternation` | *triage* ADR1 and ADR2 in alternate cutouts |
| `ch1-id3-info` | *triage* Whether ID 3 appears in channel 1, recorded with the CV28 bit 3 setting read first |
| `track-search` | *triage* XF2 off to address 0 after a 1.5 s power cut answered with the address and ID 14 |
| `ch1-dynamic-resume` | With CV28 bit 2 set, channel 1 stops after eight own packets and resumes after an address change; CV28 restored |
| `long-address-zero` | No reply at long address 0 when CV28 bit 4 is clear |

### `rcn-217/channel-2/` (5 scenarios)

Channel 2. A reply to every instruction to the decoder's own address,
and a long soak.

| Scenario | Checks |
| -------- | ------ |
| `instruction-coverage` | *triage* Acknowledgement request, 14/28-step speed, SDF, F29 to F68 and a long binary state all answered |
| `speed-dyn` | *triage* Address on channel 1 and an acknowledgement on channel 2 after a speed packet; DYN datagrams |
| `function-groups` | Function group packets F0 to F28 answered in both channels |
| `reserved-instructions` | Reserved instruction bytes and reserved XF numbers still acknowledged |
| `reply-soak` | *full* Every one of 5,000 own cutouts answered in channel 2; about a minute |

### `rcn-217/pom/` (15 scenarios)

POM, CV access on the main. Reads, writes, bit operations, single
copies, interrupted writes, the RailCom block and the missing-CV cases.

| Scenario | Checks |
| -------- | ------ |
| `cv-identity-read` | *triage* CV12 and CV28 read, so that each run records the power source and the RailCom configuration |
| `pom-missing-cv` | *triage* A missing CV: the first answer is not NACK; ACK then NACK if the decoder sends one |
| `pom-read-back-to-back` | *triage* Reads of CV7, CV8 and CV29 in quick succession each answered with their own value |
| `pom-read` | *triage* POM read: two ACKs allowed first, the value in a later cutout |
| `pom-bit-verify` | A POM bit verify answered with the whole byte |
| `pom-railcom-block` | The RailCom block through CV31 and CV32; the short-form pair write |
| `pom-short-form-single-copy` | One copy of the CV31/CV32 short form changes nothing |
| `pom-write-benign` | POM byte and bit write answered with the new value, on a CV that does not matter |
| `pom-write-interrupted` | Two copies with another packet to the decoder between them change nothing |
| `pom-write-single-copy` | One copy of a POM byte write changes nothing |
| `reserved-cv-forms` | Reserved CV-access forms draw no CV value |
| `pom-readonly-write` | *full* A write to the read-only RailCom version byte answered with the value that is there |
| `missing-cv` | *tentative* U-24: a missing CV answered ACK then NACK at once, the NACK later, as 0, or as another value |
| `pom-id0-late` | *tentative* U-05: the POM value in the cutout after the read itself, or after a later packet |
| `pom-on-id12` | *tentative* U-15: the capability page's "POM on ID 12" bit, and whether a POM read is answered on ID 0 or ID 12 |

### `rcn-217/xpom/` (4 scenarios)

XPOM. The four-byte CV access: reads, the queue, a benign write and the
block read.

| Scenario | Checks |
| -------- | ------ |
| `xpom-block` | *triage* The RailCom block through XPOM's linear address: byte 0 is CV8 for a short maker ID, the version recorded |
| `xpom-queue` | *triage* Four XPOM reads with sequence numbers 0 to 3 in turn, each answered with its own ID |
| `xpom-read` | *triage* XPOM read with sequence numbers 0 and 1 |
| `xpom-write-benign` | XPOM byte and bit write answered with the four values; one copy changes nothing |

### `rcn-217/dyn/` (2 scenarios)

DYN, the live values. Which DYN variables the decoder sends, at 1,000
and at 5,000 cutouts per variable.

| Scenario | Checks |
| -------- | ------ |
| `dyn-variables-lite` | *triage* Which DYN variables are sent, 1,000 cutouts per live value; the short form of `dyn-variables` in `rcn-217/dyn/` |
| `dyn-variables` | *full* Which DYN variables are sent, one step per live value, 5,000 cutouts each |

### `rcn-217/cv-auto/` (5 scenarios)

CV-Auto. The CV stream started by XF3, and the unclear points of its
encoding and identifier.

| Scenario | Checks |
| -------- | ------ |
| `xf3-cv-auto` | *triage* XF3 on and off each answered in channel 2 |
| `cv-auto-stream` | ID 12 datagrams after XF3 on; XF3 off answered |
| `cvauto-after-off` | *tentative* U-14: whether CV-Auto datagrams stop after XF3 off |
| `cvauto-id` | *tentative* U-02: CV-Auto on ID 12 (Table 6) or ID 4 (the 5.7 figure) |
| `xf3-encoding` | *tentative* U-01: whether DD 03 as printed or DD 83 by RCN-212 starts CV-Auto |

### `rcn-217/location/` (1 scenario)

Location. The XF1 location datagram.

| Scenario | Checks |
| -------- | ------ |
| `xf1-location` | *triage* XF1 off answered with an 18-bit ID 3 location |

### `rcn-217/accessory/` (1 scenario)

Accessory decoders. A basic accessory packet and its reply.

| Scenario | Checks |
| -------- | ------ |
| `basic-accessory` | *triage* Channel 2 acknowledgement from an accessory decoder; STAT1 |

### `rcn-218/logon/` (8 scenarios)

Logon. LOGON_ENABLE in its forms, the identity reply, bad CRC, foreign
UID, reserved commands and the sequence rules.

| Scenario | Checks |
| -------- | ------ |
| `dcca-logon-enable` | *triage* Address groups; ID15 in reply to LOGON_ENABLE NOW |
| `dcca-bad-crc` | A DCC-A packet with a wrong CRC is discarded |
| `dcca-foreign-uid` | SELECT and LOGON_ASSIGN for another unique ID are ignored |
| `dcca-logon-enable-all` | LOGON_ENABLE ALL draws an ID15 within the backoff |
| `dcca-logon-enable-loco` | LOGON_ENABLE LOCO draws an ID15, within the backoff |
| `dcca-reserved-commands` | No reply to reserved DCC-A command bytes |
| `dcca-sequence-rules` | GET_DATA, SET_DATA and SET_DATA_END out of sequence, and a reserved SELECT, draw nothing |
| `dcca-ack-code` | *tentative* U-08: the eight ACKs of a DCC-A confirmation all 0x0F, or with 0xF0 |

### `rcn-218/assign/` (8 scenarios)

Assign. LOGON_ASSIGN: the address forms, boundaries, reserved modes,
temporary assigns and the 127-address sweep.

| Scenario | Checks |
| -------- | ------ |
| `dcca-logon-assign` | *triage* ID13 after LOGON_ASSIGN; channel 1 at the assigned address |
| `dcca-assign-boundaries` | Temporary assigns to long 128, 10239 and long 3, each seen in channel 1 and answered to POM |
| `dcca-assign-long-address` | A temporary long address shows in channel 1 in the long form |
| `dcca-assign-reserved-mode` | LOGON_ASSIGN with a reserved mode is ignored |
| `dcca-assign-temporary-cvs` | A temporary assign moves the active address and leaves CV1, CV17, CV18 and CV29 unchanged |
| `dcca-park-address-zero` | Assigning short address 0 parks the decoder; it can be assigned again |
| `dcca-address-sweep` | *full* Temporary assigns to addresses 1 to 127, each seen in ADR2; the first cutout after each assign checked for the old address (U-27, advisory) |
| `dcca-assign-reserved` | *tentative* U-17: assigns to a reserved range, the update marker and an accessory address, refused or acted on |

### `rcn-218/select/` (6 scenarios)

SELECT and data spaces. SELECT SHORTINFO, the data spaces, unknown and
read-only spaces.

| Scenario | Checks |
| -------- | ------ |
| `dcca-select-shortinfo` | *triage* SELECT Read ShortInfo; no ID15 after a SELECT; Set decoder status |
| `dcca-unknown-data-space` | *triage* Eight NACKs for a data space the decoder does not know |
| `data-spaces-cv` | DCC-A data spaces 0 to 2 through their CV pages |
| `dcca-select-after-assign` | SELECT Read ShortInfo still answered once assigned |
| `dcca-writeblock-readonly` | WriteBlock to the read-only space 6 refused with eight NACKs |
| `select-reserved` | *tentative* U-10: a reserved SELECT sub-command draws silence, eight ACKs or eight NACKs |

### `rcn-218/state/` (5 scenarios)

Decoder state. The ID13 state word: changeflags, the station flag, the
station check and the changecount.

| Scenario | Checks |
| -------- | ------ |
| `dcca-changeflags` | Changeflags cleared, then reported clear by the next assign |
| `dcca-station-check` | No reply to the station's check before it enables DCC-A |
| `dcca-station-flag` | F0 set after a logon at a station other than the one that cleared |
| `dcca-changecount` | *tentative* U-22: whether the ID13 changecount rises after a write to a CV no changeflag covers |
| `dcca-clear-before-assign` | *tentative* U-13: a changeflags clear before any LOGON_ASSIGN from the station, answered or refused |

### `rcn-218/session/` (4 scenarios)

Sessions. Session and station IDs across restarts, the 20-station
series, the session wrap and the stored session.

| Scenario | Checks |
| -------- | ------ |
| `dcca-session-rules` | Same session silent; rise of 1; rise of 2 and new station ID force a re-logon |
| `dcca-station-series` | *full* Twenty station ID changes in one session, each a fresh logon |
| `session-wrap` | *tentative* U-20: a session wrap from 0xFF to 0x00, and a fall of 1 |
| `stored-session` | *tentative* U-06: after a 4 s power cut, the same station and session: silence or a new logon |

### `rcn-225/cv-page/` (3 scenarios)

The capability page. The RailCom CV page reached through CV31 and CV32,
by POM and by XPOM, and the paging window.

| Scenario | Checks |
| -------- | ------ |
| `capability-page-pom` | The capability page through the window by POM: the bytes recorded, a write refused |
| `capability-page` | Page CV31 = 0, CV32 = 254 through XPOM, the bytes recorded |
| `paging-window` | *tentative* U-23: whether CV257 on page 0, 0 reads as CV1 |

### `rcn-225/identity/` (1 scenario)

What the quick start learns before a run. Not a test of a
requirement: the values are the point.

| Scenario | Checks |
| -------- | ------ |
| `identify` | Reads CV8, CV7, CV1, CV17, CV18 and CV28, takes the DCC-A id from a LOGON_ENABLE, then cycles the track power; only CV8 is mandatory |

`silence-other-addresses` needs the decoder at a short address (1 to
127), because its
first step sends that address in the 14-bit form as a different
decoder's address.

## Scenarios that write CVs

Eleven scenarios write CVs. `dcca-assign-reserved-mode` and
`dcca-assign-temporary-cvs` read the address CVs before and after to
show that nothing was written.

| CVs written | Scenarios |
| ----------- | --------- |
| The profile's `benign_cv` (CV105 in the quick start) | `pom-write-benign`, `pom-write-single-copy`, `pom-write-interrupted`, `xpom-write-benign`, `dcca-changecount` |
| CV31 and CV32, the page pointer | `pom-railcom-block`, `pom-short-form-single-copy`, `pom-readonly-write`, `paging-window`, `capability-page-pom`; `pom-readonly-write` also rewrites one read-only block byte with its own value |
| CV28 bit 2 | `ch1-dynamic-resume`, which writes the byte back |

Each writing scenario reads the original values first and always
writes them back, even after a failed step. If an original cannot be
read, nothing is written. The single-copy scenarios send writes that
a decoder that follows RCN-214 ignores; their read-backs are the test.

## Tentative scenarios

The scenarios with `status` tentative record readings, not verdicts. Each is
built on a clause that can be read more than one way
(`docs/reference/coverage.md`, "Points where the standard is unclear"). Its
tentative steps say which reading a decoder's reply is consistent
with, and no such step can fail a run. The run summary lists the
readings observed by U id (`docs/reference/scenario-format.md`, "Tentative
scenarios"). A tentative scenario also has ordinary set-up steps,
such as a logon, and those steps are `mandatory`: a decoder that
cannot log on fails the set-up step, not the reading. The readings
are evidence for a clarification request to the RailCommunity, not a
ruling on what the clause means.

## Adding a scenario

The author is actively developing this package. In the first
instance, simply send a list of the tests you would like written.
To write a scenario yourself:

1. Check `docs/reference/coverage.md` first. The requirement may already have
   a scenario, and the table says where the gaps are.
2. Put the file in the folder of the standard and the area it
   tests, and set `depth` and `status`: `triage` writes no CV and
   runs in minutes; `light` tests each clause once; `full` holds the
   long sweeps; `tentative` is the status of a scenario on a clause
   with more than one reading.
3. Copy a neighbouring scenario as the template. Every step cites a
   clause with the edition listed in `docs/reference/scenario-format.md`,
   "Steps". `notes` is required.
4. Add the scenario to its area's table above and to its row in
   `docs/reference/coverage.md`, and raise the count in that table's heading;
   a test checks that the counts match the files.
5. Run `make generated` to regenerate `docs/reference/clause-index.md` and
   `docs/reference/catalogue.md`, then `make check` for the validator, the
   tests and the linters.

A driver for another command station follows `docs/reference/controllers.md`,
"Adding a driver".
