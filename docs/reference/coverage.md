# Coverage of the Standards

This document lists every requirement on a decoder in RCN-217 (RailCom,
edition 2025-11-24) and RCN-218 (DCC-A, edition 2026-07-27), and the
RailCom-related requirements of RCN-211, -212, -213, -214 and -225,
and says, for each, whether a scenario in `scenarios/` tests it,
whether one could, or why it cannot be tested here. The table is kept
in sync with the standards by hand (with some AI assistance).
"Covered" means a step exists for the requirement; it does
not mean the step has passed on any decoder. Its purpose is to show where
the scenarios are thin, so that new ones are written where they add
most, and to record the places where the standard itself is unclear,
since a step on an unclear clause can only ever be advisory or
optional.

The editions read are the German originals, copyright RailCommunity
e.V. Requirements are given in short English paraphrase with the
clause number, never quoted, so the clause is the authority and this
table only a pointer to it. A row is a reminder of what the clause
covers, not a substitute for reading it. The German text is at
<https://normen.railcommunity.de/>.

## How the table was built

Every sentence of both standards that constrains what a decoder does
was taken as a requirement. Sentences that constrain only the command
station, the booster or the detector are left out, except where the
decoder's behaviour depends on them. The strength of a requirement
comes from the German wording, because the scenario format maps it
straight onto a step's `level`:

| Kind | German wording | Step level | A mismatch is |
| ---- | -------------- | ---------- | ------------- |
| M | muss, zwingend, darf nicht, ist zu | `mandatory` | `FAIL` |
| S | soll, sollte, wird empfohlen | `advisory` | `DEVIATION` |
| O | optional, kann, darf | `optional` | `ABSENT`, no fault |

An optional feature is tested in two halves: whether a decoder that
offers it does so correctly, which is mandatory once offered, and
whether a decoder that does not offer it stays out of the way, which
is usually mandatory too. A decoder announces most of its options in
ShortInfo and in ID13 (RCN-218 4.2 and 5.1), so a scenario can read
those first and judge the rest against them; the runner cannot do that
yet, so for now the scenario's `notes` and `config` say what is assumed.

The status column has five values:

| Status | Meaning |
| ------ | ------- |
| Covered | A step tests it; the scenario is named |
| Partial | A step touches it but does not check all of it |
| Gap | A scenario could test it with what the harness has today |
| Bench | Testable, but needs a CV write, a second decoder or another setup |
| Out | Cannot be tested through a cutout stream of bytes |

"Out" mostly means timing and electrical requirements. The harness
sees only the bytes a receiver decoded and whether it saw a framing
error, so a reply sent a few microseconds early or late is invisible
unless the receiver lost it. A scope or a logic analyser is the tool
for those.

A third group of requirements is better checked on every cutout of
every run than by a scenario of its own: that each byte is a valid
4/8 code, that channel 1 never carries an ACK, and so on. The runner
checks these on the whole window of every step and reports them apart
from the step verdicts (`scenario-format.md`, "Invariants"); they are
marked "Covered: invariant".

## RCN-217, RailCom

### Physical and code layer

| Id | Clause | Requirement | Kind | Status |
| ------- | ------ | ------------------------ | ---- | ---------------- |
| R217-01 | 2.2 | Current for a 0 bit, 30 mA (60 mA high current); a 1 bit at most 0.1 mA | M | Out |
| R217-02 | 2.4 | Bit rate 250 kbit/s ±2%, edges within 0.5 µs | M | Out |
| R217-03 | 2.4 | Channel 1 from 80 to 177 µs, channel 2 from 193 to 454 µs | M | Out |
| R217-04 | 2.4 | At most 2 bytes in channel 1 and 6 in channel 2 | M | Covered: invariant |
| R217-05 | 2.5 | Every byte has four 1 bits: one of the 64 codes, ACK or NACK | M | Covered: invariant |
| R217-06 | 2.5 | The three reserved codes are not sent | M | Covered: invariant |
| R217-07 | 2.5 | NACK is not the first answer to a POM command | M | Covered: `pom-missing-cv` |
| R217-08 | 2.5 | A missing CV is answered ACK then NACK, both in one channel 2 | S | Covered: `pom-missing-cv` |

R217-07 and R217-08 need a POM read of a CV the decoder does not have.
Which CV that is depends on the decoder, so the scenario takes it as a
parameter rather than guessing.

### Packet layer

| Id | Clause | Requirement | Kind | Status |
| ------- | ------ | ------------------------ | ---- | ---------------- |
| R217-10 | 3 | Channel 1 holds one 12-bit datagram, never ACK or NACK | M | Covered: invariant |
| R217-11 | 3 | Channel 2 holds whole datagrams, 36 bits at most | M | Covered: invariant |
| R217-12 | 3 | After a leading ACK or NACK no datagram follows | M | Covered: invariant |
| R217-13 | 3.1 | Datagrams in channel 2 in the order 1 2 0 3 4 7 8 9 10 11 13 14 5 6 15 12 | M | Covered: invariant |
| R217-14 | 3 | No reply at all to the idle packet | M | Covered: `idle-silent` |
| R217-15 | 3 | No reply to service mode packets | M | Out: needs a programming track |
| R217-16 | 3, 3.1 | Only the addressed decoder uses channel 2 | M | Covered: `empty-address` |
| R217-17 | 3.1 | Address in channel 1 after every packet to any vehicle address | M | Covered: `empty-address` |
| R217-18 | 3.1, 4.1 | The addressed decoder always answers in channel 2, ACK at least | M | Covered: `speed-dyn`; `reply-soak` over 5,000 cutouts |
| R217-19 | 4.1 | No reply to the broadcast address 0 | M | Covered: `broadcast-silent`; `broadcast-other-silent` for function groups and emergency stops |
| R217-20 | Table 6 | Only the identifiers of Table 6 are sent | M | Covered: invariant |
| R217-21 | Table 6 | Command-related identifiers only after their command | M | Covered: invariant, for ID 1, 2, 3 and 14; ID 0 and 8 to 11 left out, see U-05 |
| R217-22 | 3.2 | An accessory decoder always answers in channel 2 when addressed | M | Covered: `basic-accessory`, never run |
| R217-23 | 3, Table 4 | No reply to reserved addresses 232 to 252; nothing in channel 1 after 253 | M | Covered: `reserved-address-silence` |

R217-16 and R217-17 come from one scenario: a speed packet to an
address with no decoder on it. Every vehicle decoder must put its own
address in channel 1, and none may use channel 2. R217-14 and R217-19
are the same shape with the idle packet and a broadcast speed packet,
where both channels must be silent.

### CVs and extra commands

| Id | Clause | Requirement | Kind | Status |
| ------- | ------ | ------------------------ | ---- | ---------------- |
| R217-30 | 4.2.1 | CV28 as delivered: bit 0 set, bit 1 set, bit 2 clear | S | Bench: factory state |
| R217-31 | 4.2.4 | RailCom block (CV31 = 0, CV32 = 255): bytes 0 and 1 hold the maker ID | M | Covered: `pom-railcom-block` |
| R217-32 | 4.2.4 | RailCom block bytes 128 and 129 hold the RailCom version | M | Covered: `pom-railcom-block` |
| R217-33 | 4.3.2 | Short-form write of CV31/CV32 answered by two ID 0 in one channel 2 | M | Covered: `pom-railcom-block` |
| R217-34 | 4.3.2 | Short-form write of CV17/CV18 answered at the old address | M | Bench: changes the address |
| R217-35 | 4.3.3 | Accessory decoders ignore the NOP if they are not RailCom capable | M | Out: not RailCom |

R217-31 to R217-33 make one scenario, `pom-railcom-block`: read
CV31, CV32 and CV8, try the short-form pair write, set the pointer
again with two ordinary writes so the block reads do not depend on the
short form, read bytes 0, 128 and 129 of the block, and write CV31 and
CV32 back. The restore steps are `always` steps, so they run after a
failed step too. Byte 1 of the block, the high byte of a long maker
ID, is not read.

### Vehicle applications

| Id | Clause | Requirement | Kind | Status |
| ------- | ------ | ------------------------ | ---- | ---------------- |
| R217-40 | 5.1 | POM answered with ID 0 and the value, or two ACKs and the value later | M | Covered: `pom-read` |
| R217-41 | 5.1.1 | POM read value within 0.5 s, sent on any later packet | M | Covered: the runner watches every CV read and write for 0.5 s and keeps the address addressed (`scenario-format.md`, "Reply time"); `pom-read-back-to-back` checks each reply names its own CV |
| R217-42 | 5.1.2 | POM write answered with the new value, never the old one | M | Partial: `pom-write-benign`, new value only |
| R217-43 | 5.1.2 | Write of a read-only CV answered with its current value | M | Covered: `pom-readonly-write`, on the RailCom version byte (R225-05) |
| R217-44 | 5.1.3 | POM bit write answered with the whole new byte | M | Covered: `pom-write-benign` |
| R217-45 | 5.2 | ADR1 and ADR2 alternate in channel 1 | M | Covered: `ch1-address-alternation` |
| R217-46 | 5.2 | Channel 1 carries the active address: consist, long, or DCC-A | M | Partial: DCC-A forms, `dcca-assign-long-address`, `dcca-address-sweep` |
| R217-47 | 5.2.1 | With CV28 bit 2, channel 1 stops after eight own packets | O | Covered: `ch1-dynamic-resume`, the stop and the resume after an address change; the resume after 5 s unaddressed needs a pause the harness cannot make |
| R217-48 | 5.2.2 | ID 3 in channel 1 only when CV28 bit 3 allows it | M | Partial: patterns reject ID 3; `ch1-id3-info` records ID 3 against the CV28 read first |
| R217-49 | 5.2.3 | Re-railing search: reply to XF2 off at address 0 after a power break | O | Covered: `track-search` |
| R217-50 | 5.2.4 | Only with CV28 bit 4 set may a decoder answer at long address 0 | M | Partial: `long-address-zero`, the silence half only |
| R217-51 | 5.3.1 | XF1 off answered with ID 3 location, or ACK | O | Covered: `xf1-location` |
| R217-52 | 5.5 | DYN as ID 7 with an 8-bit value and 6-bit subindex, two at most | O | Covered: `speed-dyn`, `dyn-variables` |
| R217-53 | 5.6 | XPOM answered with the ID 8 to 11 of its sequence number | O | Covered: `xpom-read` |
| R217-54 | 5.6 | XPOM queue of four; block read reply by the third command after | M if XPOM | Partial: `xpom-queue` has four sequence numbers answered in order, one at a time; four outstanding at once needs a step that sends several packets with no refresh between |
| R217-55 | 5.6.2, 5.6.3 | XPOM byte and bit write answered after the write, with the four values as written | M if XPOM | Covered: `xpom-write-benign` |
| R217-56 | 5.7 | XF3 on answered with ACK or any spontaneous datagram | O | Covered: `xf3-cv-auto` |
| R217-57 | 5.5, Table 13 | Only the DYN subindices the table assigns are sent | M | Covered: invariant |

The DCC-A form of R217-46 needs no CV write: a LOGON_ASSIGN of a
temporary long address makes the decoder answer at that address, and
RCN-217 5.2 says a DCC-A address goes in channel 1 the same way as a
CV-based one. That tests the long-address form of Table 11 without
touching CV17, CV18 or CV29. The consist form needs CV19 written and
restored.

R217-50 is cheap but only half testable here: a POM read of CV29 sent
to long address 0 must draw no reply from a decoder whose CV28 bit 4
is clear. Bit 4 is meant to be set as delivered (5.2.4, a "sollte"),
so the scenario's precondition must say which state it expects. The
other half, a reply from a decoder with bit 4 set, needs a power
cycle: 5.2.4 has the decoder answer only until it has gone 5 s after
power-up without seeing a logon command, after which it ignores the
address, so a decoder that has been on the track for a while is
silent whatever bit 4 holds.

### Accessory applications

| Id | Clause | Requirement | Kind | Status |
| ------- | ------ | ------------------------ | ---- | ---------------- |
| R217-60 | 4.1, Table 7 | STAT1 and FEHLER supported | M | Partial: `basic-accessory` |
| R217-61 | 6.1 | SRQ in channel 1 as the 12-bit address, no identifier | O | Bench: accessory |
| R217-62 | 6.1 | SRQ after a NOP carries its message in channel 2; after a command it does not | M if SRQ | Bench: accessory |
| R217-63 | 6.1 | SRQ repeated until cleared by coil off or absolute stop | M if SRQ | Bench: accessory |
| R217-64 | 6.2 | POM on accessories as for vehicles | O | Bench: accessory |
| R217-65 | 6.3 | STAT1 bit layout for basic and extended decoders | O | Bench: accessory |
| R217-66 | 6.6 | A permanent fault raises no new SRQ | M | Bench: accessory |

None of the accessory rows has been run, because no accessory decoder
has been on the bench yet. The `basic-accessory` scenario is written
and loads.

## RCN-218, DCC-A

### Framing and integrity

| Id | Clause | Requirement | Kind | Status |
| ------- | ------ | ------------------------ | ---- | ---------------- |
| R218-01 | 1.2 | Every reply in the cutout straight after its command | M | Covered: windows of 1 |
| R218-02 | 1.4 a | A packet with a wrong CRC is discarded | M | Covered: `dcca-bad-crc` |
| R218-03 | 1.4 a | A packet with a wrong XOR is discarded | M | Out: the station sets the XOR |
| R218-04 | 4 | Replies use both channels together: 8 symbols, 48 bits | M | Covered: invariant |
| R218-05 | 4 | Every reply but ID15 carries a CRC | M | Covered: invariant; advisory for ID13 (U-12) |
| R218-06 | 3.1 | Reserved command bytes draw no reply | M | Covered: `dcca-reserved-commands` |
| R218-07 | 7 | With CV28 bit 7 clear, all packets to 254 are ignored | M | Bench: CV28 write |

R218-02 is tested by sending a SELECT Read ShortInfo with `$CRCX`,
the right CRC with its bits inverted, and expecting silence, then the
same packet with the right CRC and expecting ShortInfo, so that a
silent decoder cannot pass. R218-05 is checked on every ShortInfo
and ID13 reply by the invariant checker; RCN-218 gives the CRC's
coverage only for ShortInfo (5.1, bytes 0 to 4), and the checker
applies the same rule to ID13, whose layout in 4.2 puts the CRC in
the last byte. That rule is one reading of 4.2 (U-12), so an ID13
CRC finding is advisory: listed in the summary, never an exit status
of 1.

### Logon

| Id | Clause | Requirement | Kind | Status |
| ------- | ------ | ------------------------ | ---- | ---------------- |
| R218-10 | 3.2 | LOGON_ENABLE ACC draws no ID15 from a vehicle decoder | M | Covered: `dcca-logon-enable` |
| R218-11 | 3.2 | LOGON_ENABLE NOW draws ID15 from a decoder not logged on | M | Covered: four scenarios |
| R218-12 | 3.2 | LOGON_ENABLE LOCO draws ID15 like ALL | M | Covered: `dcca-logon-enable-loco` |
| R218-13 | 3.2, 7.2 | LOGON_ENABLE ALL may go unanswered during backoff | M | Partial: `dcca-logon-enable-all`; no counting step |
| R218-14 | 3.3 | After a SELECT, no more ID15 | M | Covered: `dcca-select-shortinfo` |
| R218-15 | 4.1 | ID15 holds the 12-bit maker code and the 32-bit unique ID | M | Covered: `capture: did` |
| R218-16 | 6.3 | SELECT ReadBlock to unique ID FFF FFFFFFFF, then GET_DATA_START: no reply | M | Covered: `dcca-station-check` |
| R218-17 | 7.1 | Three unanswered ID15 means a failed logon: stop and flash | S | Out: lights only |

R218-13 is the backoff of RCN-218 7.2: after an unconfirmed logon the
decoder skips a random 0 to 7 LOGON_ENABLE ALL packets, then 0 to 15,
0 to 31 and 0 to 63. The scenario format matches one window against
one pattern, so it cannot count silences between replies. A step that
records the run lengths and checks them against the ranges is the
natural extension; the ranges are bounds, so a check needs no
statistics, though whether the numbers look random would.

### SELECT and data spaces

| Id | Clause | Requirement | Kind | Status |
| ------- | ------ | ------------------------ | ---- | ---------------- |
| R218-20 | 3.3.1 | Read ShortInfo answered in the next cutout, format A | M | Covered: `dcca-select-shortinfo` |
| R218-21 | 5.1 | ShortInfo CRC over bytes 0 to 4; reserved bits 0 | M | Covered: invariant; advisory for byte 0 bit 6 (U-11) |
| R218-22 | 3.3 | ReadBlock and WriteBlock acknowledged with eight ACKs | M | Partial: `dcca-unknown-data-space` |
| R218-23 | 3.3.2, 3.4 | GET_DATA_START from index 0, CONT continues, padded with 0x00 | M if spaces | Gap |
| R218-24 | 3.4 | An empty space sends header 0 and its CRC | M if spaces | Gap |
| R218-25 | 3.4 | An unknown space is answered with eight NACKs | M | Covered: `dcca-unknown-data-space` |
| R218-26 | 4.3 | Blocks of 31 bytes, CRC seeded with the space number | M if spaces | Gap |
| R218-27 | 5 | Spaces 0 to 3 implemented | S | Gap |
| R218-28 | 3.3.3 | WriteBlock: eight ACKs, CRC over the whole transfer, result codes | M if offered | Bench: writes flash |
| R218-29 | 3.3.4 | Set decoder status answered with ID13 in the next cutout | M | Covered: `dcca-select-shortinfo`, after an assign; before one it is tentative, see U-13 |

The data-space rows wait for a decoder that offers ReadBlock, which a
decoder says in ShortInfo byte 3 bit 5.

### Assignment

| Id | Clause | Requirement | Kind | Status |
| ------- | ------ | ------------------------ | ---- | ---------------- |
| R218-30 | 3.6 | LOGON_ASSIGN answered with ID13 in the next cutout | M | Covered: four scenarios |
| R218-31 | 3.6 | LOGON_ASSIGN with a reserved mode (BB = 00 or 01) is ignored | M | Covered: `dcca-assign-reserved-mode` |
| R218-32 | 3.6 | Assignment refused with eight NACKs before ZID and session are known | M | Out: needs a power cycle; see U-06 |
| R218-33 | 3.6 | After a temporary assign, the decoder answers at the new address | M | Covered: `dcca-logon-assign` |
| R218-34 | 3.6, 7.1 | Short address 0 parks the decoder; no ID15 afterwards | M | Covered: `dcca-park-address-zero` |
| R218-35 | 3.6 | Permanent assign writes CV1 or CV17/18 and the wish address | M | Bench: changes the address |
| R218-36 | 4.2 | ID13 reserved bits F6 and data bit 21 are 0 | M | Covered: invariant |
| R218-37 | 3.1 | SELECT and LOGON_ASSIGN naming another unique ID are ignored | M | Covered: `dcca-foreign-uid` |
| R218-38 | 3.6 | A temporary assign leaves CV1, CV17, CV18 and CV29 bit 5 unchanged | M | Covered: `dcca-assign-temporary-cvs`, read at the new address and after the assign back |

### Restart and session rules

| Id | Clause | Requirement | Kind | Status |
| ------- | ------ | ------------------------ | ---- | ---------------- |
| R218-40 | 3.1, 3.2, 7.1 | Same station and session: no new logon | M | Covered: `dcca-session-rules`, advisory in this version |
| R218-41 | 7.1 | Session up by 1 without a power break: no new logon | M | Covered: `dcca-session-rules`, advisory in this version |
| R218-42 | 7.1 | Session changed by more than 1: new logon | M | Covered: `dcca-session-rules` |
| R218-43 | 7.1 | New station ID: new logon | M | Covered: `dcca-session-rules`, `dcca-station-series` |
| R218-44 | 7.1 | Session up by 1 after 3 s without power: new logon | M | Out: needs power control |
| R218-45 | 7.1 | Writing CV1 or CV17/18 clears station and session; changeflag bit 7 set | M | Bench: changes the address |

## The other standards

RCN-211, -212, -213, -214 and -225 define the packets a decoder
answers and a few rules on when it may answer or change a CV. The
rows below are the ones a cutout stream can test; packet formats as
such are not requirements on the decoder and are not listed. Editions:
RCN-211 and -225 2026-07-27, RCN-212 and -214 2025-11-24, RCN-213
2023-09-01.

### RCN-211 and RCN-212, packets to a vehicle decoder

| Id | Clause | Requirement | Kind | Status |
| ------- | ------ | ------------------------ | ---- | ---------------- |
| R212-01 | 212 2.1 | Every operating instruction but CV access and broadcast is answered in channel 2 | M | Covered: `speed-dyn`, `function-groups`, `instruction-coverage` |
| R212-02 | 212 2.5.5 | The acknowledgement request 0000-1111 is answered with ACK or another message | M | Covered: `instruction-coverage` |
| R212-03 | 212 2.1 | Reserved instruction bytes: an answer is still owed under RCN-217 3.1 | S | Covered: `reserved-instructions` |
| R212-04 | 212 2.3.5, 217 Table 10 | XF4 to XF15 are reserved; no command-related reply to them | M | Covered: `reserved-instructions` with invariant R217-21 |
| R211-01 | 211 5 | The global commands to address 0 draw no reply | M | Covered: `silence-other-addresses` |
| R211-02 | 211 3, 225 CV29 bit 5 | Long address n is not short address n | M | Covered: `silence-other-addresses` |
| R212-05 | 212 2.4.1, 225 CV20 bit 7 | In a consist only the lead decoder sends RailCom, answering the consist address in channel 2 | M | Bench: CV19 and CV20 writes |
| R212-06 | 212 2.3.7 | SDF packet; receipt acknowledged whether or not supported | M | Covered: `instruction-coverage` |

### RCN-213, packets to an accessory decoder

| Id | Clause | Requirement | Kind | Status |
| ------- | ------ | ------------------------ | ---- | ---------------- |
| R213-01 | 213 2.1, 2.3; 217 Table 4 | A vehicle decoder is silent on both channels after an accessory command or NOP | M | Covered: `silence-other-addresses` |
| R213-02 | 213 2.3; 217 6.1 | An accessory decoder may SRQ after a NOP whose address is at or above its own | O | Bench: accessory decoder |

### RCN-214, CV access

| Id | Clause | Requirement | Kind | Status |
| ------- | ------ | ------------------------ | ---- | ---------------- |
| R214-01 | 214 2.4 | A POM write takes effect only after two identical packets with no other packet to the decoder between | M | Covered: `pom-write-single-copy`, `pom-write-interrupted` |
| R214-02 | 214 3.2 | The short-form pair writes also need two identical packets | M | Covered: `pom-short-form-single-copy` |
| R214-03 | 214 4 | An XPOM write is taken only when sent twice back to back | M | Covered: `xpom-write-benign` |
| R214-04 | 214 2.1, 3.1 | No reaction to a CV access at the consist address | M | Bench: CV19 write |
| R214-05 | 214 2.2, 3.2, 4 | Reserved forms KK = 00, KKKK = 0000 and 0001 are not CV commands | S | Covered: `reserved-cv-forms` |
| R214-06 | 214 4; 217 5.6 | XPOM's 24-bit address is CV31, CV32, then the CV; the RailCom block is at 00 FF | M if XPOM | Covered: `xpom-block` |
| R214-07 | 214 3.2 | The CV19/20 short form 1111-0110 | O | Gap: RCN-217 defines no reply for it (U-18) |

### RCN-225, CV meanings that show in a reply

| Id | Clause | Requirement | Kind | Status |
| ------- | ------ | ------------------------ | ---- | ---------------- |
| R225-01 | 225 2.1 | Page CV31 = 0, CV32 = 254 is read-only; its reserved bits are recorded, not judged (U-26) | O | Covered: `capability-page` by XPOM, `capability-page-pom` through the window, with a refused write |
| R225-02 | 225 2.1; 218 5 | Pages CV31 = 2 mirror the DCC-A data spaces | S | Covered: `data-spaces-cv` |
| R225-03 | 225 2.1 | CVs 257 to 512 are a window on the page CV31/CV32 select | O | Tentative: `paging-window` (U-23) |
| R225-04 | 225 2.1 | A decoder does not let a CV28 or CV29 bit it does not support be set | M | Bench: writes to CV28 and CV29 |
| R225-05 | 217 5.1.2, Table 9 | A write to a read-only block byte is answered with the current value | M | Covered: `pom-readonly-write` |
| R225-06 | 225 CV12, CV28 | CV12 and CV28 readable, so a run records the power source and the RailCom configuration | O | Covered: `cv-identity-read`, values in the results and vectors |

### RCN-218, more rows

| Id | Clause | Requirement | Kind | Status |
| ------- | ------ | ------------------------ | ---- | ---------------- |
| R218-50 | 218 3.4 rule 1 | GET_DATA answered only after a SELECT ReadBlock with uninterrupted DCC since | M | Covered: `dcca-sequence-rules` |
| R218-51 | 218 3.3.1 | No GET_DATA phase after Read ShortInfo | M | Covered: `dcca-sequence-rules` |
| R218-52 | 218 3.3.3 | SET_DATA and SET_DATA_END outside a WriteBlock transfer | S | Covered: `dcca-sequence-rules`, advisory |
| R218-53 | 218 3.3.3, 5.8 | WriteBlock to a read-only space refused with eight NACKs | M if WriteBlock | Covered: `dcca-writeblock-readonly`, advisory |
| R218-54 | 218 3.6, Annex D | Temporary assigns at 128, 10239 and long 3 shown in channel 1 in the long form | M | Covered: `dcca-assign-boundaries` |
| R218-55 | 218 Annex D | Assigns to a reserved range, the update marker or an accessory range by a vehicle decoder | S | Tentative: `dcca-assign-reserved` (U-17) |
| R218-56 | 218 4.2 | Changeflags clear after Set decoder status; F0 set when another station cleared | M | Covered: `dcca-changeflags`, `dcca-station-flag`, advisory on the flag values |
| R218-57 | 218 4.2 | The changecount rises on every CV change | M | Tentative: `dcca-changecount` (U-22); a write to a CV a changeflag covers would test it outright, but none is benign |
| R218-58 | 218 6.2; 217 5.7 | CV-Auto stream after XF3 on; none after XF3 off | O | Covered: `cv-auto-stream`; the "none after" is tentative, `cvauto-after-off` (U-14) |

## Covered groups and open gaps

Four groups of rows are covered in full by the scenarios and the
runner:

1. **An invariant checker** over every cutout of every step:
   R217-04, -05, -06, -10, -11, -12, -13, -20, -21 (for the
   identifiers whose command is not in doubt) and -57, and R218-04.
   The checker also tests the CRC and the reserved bits of ID13 and
   ShortInfo (R218-05, -21, -36). ShortInfo's wish address is
   compared with the decoder's address (`$WISH`); see U-11 for the
   top bits.
2. **Silence where silence is required**: the idle packet (R217-14),
   a broadcast speed packet (R217-19), a speed packet to an empty
   address (R217-16, -17), long address 0 (R217-50), reserved DCC-A
   command bytes (R218-06), the station's DCC-A check (R218-16) and
   a LOGON_ASSIGN with a reserved mode (R218-31).
3. **DCC-A edge cases**: a wrong CRC (R218-02, with `$CRCX`),
   LOGON_ENABLE LOCO (R218-12), parking at address 0 (R218-34) and a
   temporary long address shown in channel 1 (R217-46, the DCC-A
   form; the consist form still needs CV19).
4. **The POM rows with a CV write** (R217-31 to -33, -42, -44), on
   the profile's `benign_cv` and on CV31 and CV32, with the originals
   captured first and written back by `always` steps. R217-42 is
   partial: the step checks that the new value comes back, not that
   the old one never does before it.

Further scenarios cover function groups, reserved addresses, XF1 and
XF3, a missing CV, a bit verify, foreign unique IDs, SELECT after an
assign, LOGON_ENABLE ALL, a series of station changes and a sweep of
temporary addresses 1 to 127. None of these writes a CV.

Every scenario has had a review that read each step against the
clause it cites, with the German editions open and no bench result
in hand. The review checked the packet bytes against the packet
format, the expected reply against the clause, the level against the
German wording, the stated preconditions, and the citation. The
first 35 scenarios were reviewed when they were written, and all 79
were reviewed again in November 2026; points U-28 to U-39 below came
from that second review.

The open gaps, roughly in the order they are worth closing:

1. Cases that need the runner to count: how often a read value
   repeats, a second read before the first is
   answered, and a reply owed to one address while packets go to
   another.
2. Backoff (R218-13), which needs a new kind of step.
3. The accessory rows, which wait for an accessory decoder; the
   data-space rows, which wait for a decoder that offers them; and
   the "Out" rows, which need other tools.

## Points where the standard is unclear

These came up while building the table. Each makes the steps that
depend on it advisory until the RailCommunity settles it, and none is
resolved by what a decoder happens to do.

| Id | Clause | What is unclear |
| -- | ------ | --------------- |
| U-01 | RCN-217 5.7 | XF3 on and XF3 off are both printed as `1101-1101 0000-0011`; by RCN-212 on should have bit 7 of the second byte set |
| U-02 | RCN-217 5.7 | The CV-Auto reply is drawn with ID 4, but Table 6 gives CV-Auto as ID 12 and ID 4 as reserved |
| U-03 | RCN-217 6.4 | STAT4 is drawn as a 12-bit datagram with identifier bits `0100`, but Table 7 gives it as ID 3 of 36 bits |
| U-04 | RCN-217 6.1 | The SRQ text refers to section 4.3.4, which does not exist; 4.3.3 is meant |
| U-05 | RCN-217 Table 6, 5.1 | ID 0 is command-related, so may only follow a POM command, yet 5.1 lets the value come after any later command |
| U-06 | RCN-218 7.1, 3.6 | After a power break with station and session unchanged a decoder "can" carry on (7.1), so silence and a new logon are both allowed; 3.6's "has captured ZID and session" does not say whether a pair stored before the break counts when a LOGON_ASSIGN is accepted |
| U-07 | RCN-218 1.4, 1.5, 3.5 | A CRC is required from 6 bytes in 1.4 a, but from more than 6 in the glossary and 3.5; Annex F follows the second |
| U-08 | RCN-218 1.5 | ACK is defined as 0x0F only, where RCN-217 Table 2 allows 0x0F and 0xF0; it is not said whether eight ACKs may use 0xF0 |
| U-09 | RCN-218 3.3.4 | ID13 is said to answer "as with the subcommand ASSIGN", but LOGON_ASSIGN is a command, not a SELECT subcommand |
| U-10 | RCN-218 3.3 | A reserved SELECT subcommand has no stated reply |
| U-11 | RCN-218 5.1, Annex D | Annex D's note sets the top two bits of the high address byte to 1, but ShortInfo reserves byte 0 bit 6 as 0 and uses bit 7 as its format mark; the short-address code 0x38 in bits 5 to 0 is clear in both |
| U-12 | RCN-218 4.2 | The ID13 CRC's coverage and start value are not stated; 5.1 states them for ShortInfo only |
| U-13 | RCN-218 4.2, 3.3.4 | A clear of the changeflags is refused while the station is "not yet recognised" (noch nicht erkannt), but it is not said whether a LOGON_ENABLE and SELECT from the station make it recognised or only a LOGON_ASSIGN does; decoders have been seen to answer the clear before an assign both ways, with ShortInfo and with eight NACKs |
| U-14 | RCN-217 5.7 | After XF3 off the decoder "is to stop" sending its CVs, but the same clause says it "may send CVs at any time"; whether an ID 12 after XF3 off is a fault is not settled |
| U-15 | RCN-211 5.3, RCN-225 2.1 | Both 2026 editions add "RailCom ID 12 on normal POM commands" (station bit 5, page 254 byte 17 bit 1), but no RCN-217 text says what that reply looks like or when a decoder uses it instead of ID 0 |
| U-16 | RCN-225 2.1 | Page 254 byte 16 bit 1, the CV31/32 short form, is printed as 1111-0100, the CV17/18 code; 1111-0101 is meant |
| U-17 | RCN-218 Annex D, 3.6 | Annex D reserves A13..A8 = 0x39 to 0x3E and uses 0x3F for update mode, and gives accessory ranges, without saying what a vehicle decoder does with a LOGON_ASSIGN to any of them; 3.6 says only that a registration not accepted is answered with eight NACKs |
| U-18 | RCN-214 3.2, RCN-217 4.3.2 | The CV19/20 short form (KKKK = 0110) has no RailCom reply defined; 4.3.2 defines replies for 0100 and 0101 only |
| U-19 | RCN-225 2.1, RCN-217 3.1, 5.2 | With CV20 bit 7 clear a decoder in a consist "may not send RailCom data", which conflicts with 217's address in channel 1 after every vehicle packet and the always-answer rule for the addressed decoder |
| U-20 | RCN-218 7.1 | The session rules cover a rise of 1 and a change of more than 1, but not a fall of 1 or a wrap from 0xFF to 0x00 |
| U-21 | RCN-217 5.2.4 | The last paragraph says the station should clear "bit 4 in CV29" after the logon; CV28 bit 4 is meant |
| U-22 | RCN-218 4.2 | The changecount is to be incremented "on every change of a CV", but the same clause introduces the changeflags as telling whether relevant CVs changed; whether a write to a CV no flag covers, such as a user CV, must move the count is not settled |
| U-23 | RCN-225 2.1 | Page CV31 = 0, CV32 = 0 "corresponds to" CVs 1 to 256; whether a decoder must answer a read of CV257 on that page with the value of CV1, or may treat the page as a definition of the number space only, is not said |
| U-24 | RCN-217 2.5, 5.1 | A NACK "can" mark a CV the decoder does not have, and ACK and NACK "should" come together in one channel 2 (2.5); for a read nothing more is required, so whether a NACK in a later cutout, or a value of 0, is also acceptable is not said |
| U-25 | RCN-218 4.2, 3.3.4 | A changeflags clear from a station "not yet recognised" is "not accepted", but no reply is stated, where 3.3.3 and 3.6 give eight NACKs for the other refusals |
| U-26 | RCN-225 2.1 | On page 254 "a bit = 1 means supported" and the other bits are "reserved"; whether reserved bits, and the bytes the page does not list, must read 0 is not said |
| U-27 | RCN-218 3.6; RCN-217 5.2 | After the ID13 reply to LOGON_ASSIGN the decoder is logged on at the new address, but no clause says by which packet channel 1 must carry it; one cutout of grace is one reading |
| U-28 | RCN-218 7.1, 3.2, 1.2 | After a change of station or session a decoder "must log on again" at the next LOGON_ENABLE, but it is not said whether its ID15 comes in the cutout of the LOGON_ENABLE that shows the change or of the one after |
| U-29 | RCN-218 3.4 rule 1 | A ReadBlock selection is bounded by other track formats only; whether a LOGON_ASSIGN, a new station ID or any other DCC command ends it is not said |
| U-30 | RCN-218 Annex D | The table allows a long address with A13..A8 = 0, but the informative note has the change from short to long at 127 to 128; whether a vehicle decoder must accept a long address below 128 is not said |
| U-31 | RCN-217 5.1.2 | The reply to a POM write is introduced with "soll"; whether a value is owed at all, or only that a value sent must be the new one, is not settled |
| U-32 | RCN-217 5.2.1; RCN-218 3.6 | With CV28 bit 2 set, channel 1 resumes "after an address change"; whether a temporary LOGON_ASSIGN, which changes no CV, is one is not said |
| U-33 | RCN-217 5.6 | XPOM commands "sent repeatedly with the same sequence number" are queued once; whether a different command with a sequence number still open counts as a repeat is not said |
| U-34 | RCN-218 3.3.3, 3.4 rule 4 | Eight NACKs answer an unknown or read-only data space, but it is not said whether they answer the SELECT or the GET_DATA_START, SET_DATA or SET_DATA_END that follows |
| U-35 | RCN-218 3.3.3 | No reply is stated for a SET_DATA or SET_DATA_END outside a WriteBlock transfer |
| U-36 | RCN-218 3.3 | It is not said whether a decoder that has been assigned an address still answers a SELECT |
| U-37 | RCN-218 4.2 | It is not said when changeflag F0 is worked out, nor that a flag may be set only by the events the table lists |
| U-38 | RCN-218 7.1 | A decoder parked at address 0 keeps its state "apart from driving the motor"; that it no longer answers at its former address is a reading |
| U-39 | RCN-217 4.2, 4.2.4; RCN-225 2 | RCN-217 Table 9 marks RailCom block bytes 0, 1, 128 and 129 mandatory, which only CV31 and CV32 or XPOM reach, but 4.2 says RCN-225 binds, and RCN-225 marks CV31 and CV32 optional |
| U-40 | RCN-214 4; RCN-211 6 | An XPOM write is accepted only when sent twice "direkt hintereinander (back to back)". It is not said whether an idle packet may come between the two copies, as RCN-214 2.4 allows for a POM write. RCN-211 6 obliges a decoder to act on packets to its address only when they are at least 5 ms apart, which two copies with nothing between are not. NMRA S-9.2.1 2.3.7.4 says of the same command that the two packets need not be back to back on the track |
| U-41 | RCN-218 3.3.2 | After a SELECT ReadBlock, "alle folgenden GET_DATA_CONT-Befehle sind lückenlos zu nutzen" (all following GET_DATA_CONT commands are to be used without gaps). It is not said whether this binds the decoder, which must answer every GET_DATA_CONT, or the station, which must send them with no other packet between. 3.3.2 and 3.4 forbid only an interruption by other protocols |

### Tentative scenarios

Each point above that a cutout stream can tell apart has a scenario
with `status` tentative that records which reading a decoder
follows (`scenario-format.md`, "Tentative scenarios"); no such step is
anywhere else. The run summary prints them as "consistent with" a
reading. Of the 41 points, 14 have such a scenario. The table says
where each of the others stands. Five are editorial, so a decoder
can show nothing. Five need a consist CV write, a decoder that sets
particular bits, or an offline check. Two (U-25, U-26) are answered
by the bytes of an existing vector. Of the points from U-27 on, nine
are held by advisory steps in a firm scenario, and six (U-28,
U-31, U-33, U-39, U-40, U-41) have no step of their own.

| Id | Where it is told apart | Readings |
| -- | ---------------------- | -------- |
| U-01 | `xf3-encoding` | A: DD 83 starts CV-Auto; B: DD 03 as printed does |
| U-02 | `cvauto-id` | A: ID 12; B: ID 4 |
| U-03 | none | Editorial; STAT4 needs an accessory decoder |
| U-04 | none | Editorial |
| U-05 | `pom-id0-late` | A: value after the POM packet itself; B: after a later packet |
| U-06 | `stored-session`, which records the option of 7.1 a decoder takes; the 3.6 question has no scenario | A: carries on silently after a power break; B: logs on again |
| U-07 | none | No 6-byte DCC-A command outside a WriteBlock transfer draws a reply |
| U-08 | `dcca-ack-code` | A: eight ACKs all 0x0F; B: 0xF0 among them |
| U-09 | none | Editorial |
| U-10 | `select-reserved` | A: silence; B: eight ACKs; C: eight NACKs |
| U-11 | none | Needs a decoder that sets the top bits of the high address byte |
| U-12 | none | The ID13 bytes are in every DCC-A vector; the CRC variants are checked offline |
| U-13 | `dcca-clear-before-assign` | A: answered with ID13; B: refused |
| U-14 | `cvauto-after-off` | A: stops; B: may still send |
| U-15 | `pom-on-id12` | A: ID 0; B: ID 12; C: the page claims it |
| U-16 | none | Editorial |
| U-17 | `dcca-assign-reserved` | A: refused or ignored; B: acted on; each of the three ranges tagged |
| U-18 | none | The CV19/20 short form needs a consist CV write |
| U-19 | none | Needs a CV20 write |
| U-20 | `session-wrap` | A/B: the wrap; C/D: a fall of 1 |
| U-21 | none | Editorial |
| U-22 | `dcca-changecount` | A: moves on any change; B: only on a flagged one |
| U-23 | `paging-window` | A: reads as CV1; B: number space only |
| U-24 | `missing-cv` | A: ACK then NACK at once; B: NACK later; C: value 0; D: another value, no NACK |
| U-25 | `dcca-clear-before-assign`, the refused clear's bytes are in its vector | silence, eight NACKs or something else; one decoder sends eight NACKs |
| U-26 | none: the bytes are in the `capability-page` vectors | 0, 0xFF or anything; one decoder reads 0xFF for unlisted bytes and 0x3F for byte 32 |
| U-27 | `dcca-address-sweep`, `dcca-assign-boundaries`, `dcca-assign-long-address`: the first packet after an assign | A: new address from the first cutout; B: one cutout of grace; one decoder needs one cutout |
| U-28 | none: the first LOGON_ENABLE of every DCC-A scenario expects ID15 in its own cutout | A: in the cutout of the packet that shows the change; B: after the next LOGON_ENABLE |
| U-29 | `dcca-sequence-rules`, the two GET_DATA steps before any SELECT, advisory | A: any other command ends the selection; B: it stands until a GET_DATA_START uses it |
| U-30 | `dcca-assign-boundaries`, long address 3, advisory | A: accepted as long address 3; B: refused with eight NACKs, or taken as short 3 |
| U-31 | none: the mandatory write steps expect the new value | A: the new value is owed; B: only a "should", and a write acknowledged without a value is a deviation |
| U-32 | `ch1-dynamic-resume`, the step after the temporary assign, advisory | A: any change of the active address counts; B: only a change of the address CVs |
| U-33 | none: `xpom-write-benign` avoids the case; `xpom-read` resends after a reply | A: different bytes make a new command; B: taken for a repeat and not queued |
| U-34 | `dcca-unknown-data-space`, `dcca-writeblock-readonly`, advisory | A: the SELECT is answered with NACKs; B: the SELECT with ACKs and the next command with NACKs |
| U-35 | `dcca-sequence-rules`, advisory | A: silence; B: eight ACKs or eight NACKs |
| U-36 | `dcca-select-after-assign`, advisory | A: answered as before the assign; B: silent once assigned |
| U-37 | `dcca-changeflags`, `dcca-station-flag`, advisory | A: F0 at the LOGON_ASSIGN and no other flag without its event; B: otherwise |
| U-38 | `dcca-park-address-zero`, advisory | A: silent at the former address; B: still answers there |
| U-39 | none: the capture reads of CV31 and CV32 are advisory, and the block byte steps follow Table 9 | A: the block bytes are owed, so the pointer CVs are too; B: a decoder without CV31 and CV32 owes none of them |
| U-40 | none: the harness puts an idle packet between the two copies of every XPOM write, so `xpom-write-benign` shows reading B only | A: nothing may come between the copies on the track; B: no other packet to the same decoder may come between, and an idle packet may |
| U-41 | none: the harness sends each GET_DATA as its own step, so idle packets fall between them and the ReadBlock scenarios show reading A only | A: the decoder must answer every GET_DATA_CONT, and other DCC packets may come between; B: the station must send them back to back |

U-07 matters to the scenarios today: `$CRC` is written into a packet
by the scenario, so the scenario decides, and the first scenarios put
it only on packets of eight bytes or more, where all readings agree.
U-08 matters to the `{ACK}` macro, which accepts both codes in a
DCC-A reply as it does elsewhere.

One weakness of the first scenarios showed up at the same time. The
ReadBlock step of `dcca-unknown-data-space` was meant to accept eight
ACKs or eight NACKs, but its two channel patterns also accepted any
mixture, and channel 1 of ACKs with channel 2 of NACKs. It now uses
the `bundled` pattern over both channels, `{ACK}{8}|{NACK}{8}`.
