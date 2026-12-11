# Scenario Catalogue

> **Machine-generated file -- do not edit.** Generated from the
> scenario JSON files under `scenarios/` by
> `python -m decoder_railcom.catalogue` (or `make generated`).
> Edit the scenario files and regenerate.

Every scenario, step by step: what the step sends, what reply it
expects, how strict the check is and which clause of the standard
it rests on.

How to read a step. `$A` in a packet is the decoder's address, and
the other `$` names are values the runner fills in or captured
from an earlier step (`reading-a-scenario.md`). The packet
is hex without the XOR byte. The expected reply is a pattern over
the RailCom bytes of channel 1 and channel 2, written with the
macros of `scenario-format.md`; "silent" means no byte in either
channel. The window is how many cutouts to the decoder the reply
may arrive in. A mandatory step gives FAIL on a mismatch, an
advisory step DEVIATION, an optional step ABSENT (`../verdicts.md`).
"always" marks a step that runs even after an earlier step failed,
to put a changed CV back.

## rcn-217/silence

### `broadcast-other-silent`

*triage, firm; for vehicle decoders.* Function group packets and
emergency stops to the broadcast address 0 draw no reply on either
channel, as broadcast-silent checks for a speed packet.

Assumes: Every vehicle decoder on the track acts on these packets: all
functions go off and the loco stops. The scenario does not put the
functions back, and the speed packets that the runner sends in later
steps restart the loco after the emergency stops, which come last.
RCN-217 3 and 4.1 allow no reply to address 0, whatever the instruction.
The time and capability packets to address 0 are in silence-other-
addresses and are not repeated here.

**broadcast-other-silent-01** function group F0 to F4 off to address 0:
both channels silent

- sends `00 80` x2; window 2; mandatory
- expects silent, in every cutout of the window
- RCN-212 2.3.1: function control F0 to F4, 100D-DDDD
- RCN-217 4.1: no reply to the broadcast address 0

**broadcast-other-silent-02** function group F5 to F8 off to address 0:
both channels silent

- sends `00 B0` x2; window 2; mandatory
- expects silent, in every cutout of the window
- RCN-212 2.3.2: function control F5 to F8, 1011-DDDD
- RCN-217 4.1: no reply to the broadcast address 0

**broadcast-other-silent-03** function group F9 to F12 off to address 0:
both channels silent

- sends `00 A0` x2; window 2; mandatory
- expects silent, in every cutout of the window
- RCN-212 2.3.3: function control F9 to F12, 1010-DDDD
- RCN-217 4.1: no reply to the broadcast address 0

**broadcast-other-silent-04** function group F13 to F20 off to address
0: both channels silent

- sends `00 DE 00` x2; window 2; mandatory
- expects silent, in every cutout of the window
- RCN-212 2.3.4: function control F13 to F20, 1101-1110 and a data byte
- RCN-217 4.1: no reply to the broadcast address 0

**broadcast-other-silent-05** function group F21 to F28 off to address
0: both channels silent

- sends `00 DF 00` x2; window 2; mandatory
- expects silent, in every cutout of the window
- RCN-212 2.3.4: function control F21 to F28, 1101-1111 and a data byte
- RCN-217 4.1: no reply to the broadcast address 0

**broadcast-other-silent-06** 128-step emergency stop to address 0: both
channels silent

- sends `00 3F 01` x2; window 2; mandatory
- expects silent, in every cutout of the window
- RCN-212 2.2.2: 128-step speed packet; a second byte of U000-0001 is
  the emergency stop
- RCN-217 4.1: no reply to the broadcast address 0

**broadcast-other-silent-07** 28-step emergency stop to address 0: both
channels silent

- sends `00 61` x2; window 2; mandatory
- expects silent, in every cutout of the window
- RCN-212 2.2.1: 14/28-step speed packet 01RG0-G4G3G2G1; speed code 0001
  is the emergency stop
- RCN-217 4.1: no reply to the broadcast address 0

### `broadcast-silent`

*triage, firm; for vehicle decoders.* A speed packet to the broadcast
address 0: no reply on either channel.

Assumes: Every vehicle decoder on the track receives the profile's speed
instruction ($SPD): by default speed 20 forward in 128 steps, or a stop.
The runner fills its windows with the same instruction, so the decoder
under test keeps the speed it already has; any other loco on the track
takes that speed and keeps it.

**broadcast-silent-01** broadcast speed packet: no reply on either
channel

- sends `00 $SPD` x2; window 2; mandatory
- expects silent, in every cutout of the window
- RCN-217 4.1: no reply to a command sent to the broadcast address 0
- RCN-217 3, Table 4: address 0: no data in channel 1

### `empty-address`

*triage, firm; for vehicle decoders.* A speed packet to a vehicle
address no decoder has: channel 2 stays silent, and the decoder under
test still puts its own address in channel 1.

Assumes: The decoder profile's empty_address must be a vehicle address
no decoder on the track uses. Channel 1 is only required while dynamic
channel 1 use (CV28 bit 2) is off, so the profile must say it is. CV28
bit 0 set (channel 1 on).

**empty-address-01** speed packet to the empty address: channel 2 silent

- sends `$E $SPD` x2; window 2; mandatory
- expects silent, in every cutout of the window
- RCN-217 3: only the addressed decoder may send in channel 2
- RCN-217 3.1: channel 2 is used only by the addressed decoder

**empty-address-02** speed packet to the empty address: own address in
channel 1

- sends `$E $SPD` x2; window 2; mandatory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`
- RCN-217 3.1: a vehicle decoder sends its address in channel 1 after
  every packet to any vehicle decoder

### `idle-silent`

*triage, firm; for vehicle decoders.* The idle packet: no decoder may
answer it, on either channel.

Assumes: A vehicle decoder on the track; any CV28 setting. The station
sends idle packets of its own too, and their cutouts count, which is
right: the rule is the same for every idle packet.

**idle-silent-01** idle packet: no reply on either channel

- sends `FF 00` x2; window 2; mandatory
- expects silent, in every cutout of the window
- RCN-217 3: decoders send no reply to the idle packet

### `reserved-address-silence`

*triage, firm; for vehicle decoders.* Packets to the reserved first
bytes 232 and 252, to 253 and to 255 when not idle: no vehicle decoder
answers them.

Assumes: A vehicle decoder that does not use RailComPlus or XDCC.

**reserved-address-silence-01** packet to reserved address 232: silent

- sends `E8 $SPD` x2; window 2; mandatory
- expects silent, in every cutout of the window
- RCN-217 3, Table 4: 232 to 252 are reserved, with no data in channel 1
- RCN-217 3: only the addressed decoder may send in channel 2

**reserved-address-silence-02** packet to reserved address 252: silent

- sends `FC $SPD` x2; window 2; mandatory
- expects silent, in every cutout of the window
- RCN-217 3, Table 4: 232 to 252 are reserved, with no data in channel 1

**reserved-address-silence-03** packet to address 253: channel 1 silent
(Channel 2 is not checked: replies to 253 belong to NMRA S-9.2.1.1.)

- sends `FD 00 00 00` x2; window 2; mandatory
- expects silent, in every cutout of the window
- RCN-217 3, Table 4: 253: no data in channel 1; replies follow
  S-9.2.1.1

**reserved-address-silence-04** packet to 255 that is not idle: silent
(Advisory: a decoder that speaks RailComPlus may answer with ID 14 or
15.)

- sends `FF 01 00 00` x2; window 2; advisory
- expects silent, in every cutout of the window
- RCN-217 3, Table 4: 255 with a first data byte other than 0 belongs to
  RailComPlus

### `silence-other-addresses`

*light, firm; for vehicle decoders.* Packets that are not to the decoder
and must draw nothing from it: its own short address written as a long
address, an accessory command and NOP, the three global commands to
address 0, and the track-search request with no power break before it.

Assumes: The run address must be a short address (1 to 127): the first
step sends it in the 14-bit form, which is a different address only
then. No accessory decoder at accessory address 1 (the deactivate
command and the NOP are harmless to one anyway). The decoder must have
been on the track for more than 30 s, so that the track-search request
is outside its reply window (RCN-217 5.2.3).

**silence-other-addresses-01** own short address in the long form:
channel 2 silent (Channel 1 is not checked: the packet is to a vehicle
address, so the decoder's own address belongs there (RCN-217 3.1).
Decoders built to the 2018 to 2024 editions of RCN-217 used long address
3 as the logon address and may answer a POM read there within 5 s of
power-up; a speed packet long after power-up is outside that.)

- sends `$AL $SPD` x2; window 2; mandatory
- expects silent, in every cutout of the window
- RCN-217 3.1: only the addressed decoder uses channel 2
- RCN-225 2.1: CV29 bit 5 selects short (CV1) or long (CV17/18) address;
  long n is not short n

**silence-other-addresses-02** basic accessory command, output off: both
channels silent

- sends `81 F1` x2; window 2; mandatory
- expects silent, in every cutout of the window
- RCN-217 3: Table 4: addresses 128 to 191 are the STAT command type;
  channel 1 after a vehicle packet only
- RCN-217 4.1: a decoder must never answer when it was not addressed

**silence-other-addresses-03** accessory NOP with the highest address:
both channels silent

- sends `BF 0E` x2; window 2; mandatory
- expects silent, in every cutout of the window
- RCN-213 2.3: NOP 10AA-AAAA 0AAA-1AAT for accessory decoders
- RCN-217 4.1: a decoder must never answer when it was not addressed

**silence-other-addresses-04** model time to address 0: both channels
silent (Monday 00:00 at real-time rate; a decoder that keeps a model
clock takes it, which changes nothing a scenario checks.)

- sends `00 C1 00 00 01` x2; window 2; mandatory
- expects silent, in every cutout of the window
- RCN-211 5.1: 1100-0001: model time, sent to the broadcast address
- RCN-217 4.1: no reply to a command to the broadcast address 0

**silence-other-addresses-05** system time to address 0: both channels
silent

- sends `00 C2 00 00` x2; window 2; mandatory
- expects silent, in every cutout of the window
- RCN-211 5.2: 1100-0010: system time in milliseconds
- RCN-217 4.1: no reply to a command to the broadcast address 0

**silence-other-addresses-06** station capability word to address 0:
both channels silent (The word says the station supports RailCom and POM
reads (bits 0 and 3); a decoder may read it but owes no reply. Bit 5, ID
12 on POM, is left clear: no text says what a decoder does once it is
set (U-15), and the POM steps of other scenarios accept ID 0 only.)

- sends `00 C3 FD 00 09` x2; window 2; mandatory
- expects silent, in every cutout of the window
- RCN-211 5.3: 1100-0011 1111-IIII: station capabilities; index 1101 is
  the RailCom group
- RCN-217 4.1: no reply to a command to the broadcast address 0

**silence-other-addresses-07** track-search request XF2 off to address
0, eight times, no power break: both channels silent (Eight copies, the
rate 5.2.3 recommends. A reply here would mean the decoder answers the
search outside its window, or had a contact break within the last 30 s,
which the note on preconditions rules out.)

- sends `00 DD 02` x8; window 8; mandatory
- expects silent, in every cutout of the window
- RCN-217 5.2.3: the decoder answers XF2 off at address 0 for at most 30
  s after power returns
- RCN-217 4.1: no reply to a command to the broadcast address 0

## rcn-217/channel-1

### `ch1-address-alternation`

*triage, firm; for vehicle decoders.* Channel 1 carries the active
address as ADR1 and ADR2 in turn, one half per cutout.

Assumes: One vehicle decoder on the track: channel 1 is a broadcast, so
a second one would collide. CV28 bit 2 (dynamic channel 1) clear, and
CV28 bit 3 (Info1) clear: with ID 3 enabled the cycle is ADR1, ADR2, ID
3 (RCN-217 5.2.2), and the strict alternation checked here would not
hold. The decoder profile must state cv28_bit2 and cv28_bit3.

**ch1-address-alternation-01** ADR1 (Every cutout after any vehicle
packet counts, as a decoder alternates over all of them; other locos the
station refreshes are therefore part of the sequence.)

- sends `$A $SPD` x2; window 4; mandatory
- expects ch1 `{SYM:1,$ADR1}`
- RCN-217 5.2: ADR1 (ID 1), Table 11

**ch1-address-alternation-02** ADR2 in the next cutout

- sends nothing; watches the cutouts that follow; window 1; mandatory
- expects ch1 `{SYM:2,$ADR2}`
- RCN-217 5.2: ADR1 and ADR2 must be sent alternately

**ch1-address-alternation-03** ADR1 again in the cutout after

- sends nothing; watches the cutouts that follow; window 1; mandatory
- expects ch1 `{SYM:1,$ADR1}`
- RCN-217 5.2: ADR1 and ADR2 must be sent alternately

**ch1-address-alternation-04** ADR2 again

- sends nothing; watches the cutouts that follow; window 1; mandatory
- expects ch1 `{SYM:2,$ADR2}`
- RCN-217 5.2: ADR1 and ADR2 must be sent alternately

### `ch1-dynamic-resume`

*light, firm; for vehicle decoders.* With CV28 bit 2 set, channel 1
carries the address for the first own packets and then stops; after a
temporary assign to another address it resumes at that address. CV28 is
read first, the bit set by a bit write, and the byte written back at the
end.

Assumes: CV28 bit 7 (automatic logon) set, so the address change can be
made by a temporary LOGON_ASSIGN; the decoder profile's long_address
must be free. CV28 is read twice and captured, bit 2 is set by a POM bit
write, and the captured byte is written back by always steps, whatever
happened. One vehicle decoder on the track. The station's own refresh
packets to the run address count as own packets, which only brings the
stop sooner. RCN-217 5.2.1 also has channel 1 resume after more than 5 s
without a packet to the decoder; the harness cannot leave the decoder
unaddressed that long (its refresh keeps running and a step sends at
most 15 copies), so that half is not here. The decoder profile's
cv28_bit2 fact describes the decoder outside this scenario; empty-
address relies on it being false. After the bit write CV28 is read back:
with bit 2 still clear the decoder does not support dynamic channel 1,
which the standard allows, and the stop and resume steps are not run
rather than failed.

**ch1-dynamic-resume-01** read CV28: its value before (Advisory: RCN-225
marks CV28 optional (type O). On a decoder without it the scenario stops
here and nothing is written.)

- sends `$A E4 1B 00`; window 10; advisory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:C28`
- RCN-225 CV28: bit 2: dynamic channel 1 use
- RCN-217 5.1: POM read answered with ID 0 and the value

**ch1-dynamic-resume-02** read CV28 again: the same value (Advisory:
RCN-225 marks CV28 optional (type O). On a decoder without it the
scenario stops here and nothing is written.)

- sends `$A E4 1B 00`; window 10; advisory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:C28`
- RCN-217 5.1: POM read answered with ID 0 and the value

**ch1-dynamic-resume-03** bit write CV28 bit 2 = 1: answered (The reply
carries the whole byte; whether bit 2 took is checked in step 12, as
optional, since a decoder may leave the bit clear.)

- sends `$A E8 1B FA` x2; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`
- RCN-214 2: POM bit write, KK = 10, data 1111-DBBB with D the value and
  BBB the bit
- RCN-217 5.1.3: a bit write answered with the whole new byte

**ch1-dynamic-resume-12** read CV28 back: bit 2 set (Dynamic channel 1
is optional (RCN-217 5.2.1): a decoder that leaves the bit clear does
not support it, and the steps that need the bit are then not run.)

- sends `$A E4 1B 00`; window 10; optional
- expects ch2 `{DG}*{SYM:0,*}{DG}*`, and pom bits_set 04
- RCN-225 CV28: bit 2: dynamic channel 1 use; a decoder does not let a
  bit it does not support be set
- RCN-217 5.1: POM read answered with ID 0 and the value

**ch1-dynamic-resume-04** eight speed packets: the first eight own
cutouts, whatever channel 1 holds (Takes the first eight own cutouts
whatever channel 1 holds, so that the next step's window starts after
them.)

- sends `$A $SPD` x8; window 8; mandatory
- expects ch1 `{DG}*`, in every cutout of the window
- RCN-217 5.2.1: with CV28 bit 2 set, channel 1 stops after the decoder
  has received its own address eight times, counted from a restart, an
  address change or 5 s unaddressed

**ch1-dynamic-resume-05** four more speed packets: channel 1 silent
after eight own packets

- sends `$A $SPD` x4; window 4; mandatory, needs `read CV28 back: bit 2
  set`
- expects silent, in every cutout of the window
- RCN-217 5.2.1: channel 1 stops after eight packets to the decoder's
  own address

**ch1-dynamic-resume-06** LOGON_ENABLE NOW: ID15

- sends `FE FF $ZID $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW answered with ID15 in the next cutout

**ch1-dynamic-resume-07** LOGON_ASSIGN temporary to the long address:
ID13

- sends `FE E$MH $ML $UID $LAT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: LOGON_ASSIGN with mode 11: the active address changes

**ch1-dynamic-resume-08** speed packets to the long address: channel 1
resumes with the new address (Advisory, U-32: 5.2.1 resumes channel 1
after an address change ("Adressänderung"). A temporary LOGON_ASSIGN
changes the active address and no CV (RCN-218 3.6); whether it counts is
not stated.)

- sends `$L $SPD` x2; window 4; advisory, needs `read CV28 back: bit 2
  set`
- expects ch1 `{SYM:1,$LADR1}|{SYM:2,$LADR2}`
- RCN-217 5.2.1: channel 1 resumes after an address change
- RCN-217 5.2: channel 1 carries the active address

**ch1-dynamic-resume-09** LOGON_ASSIGN temporary back to the run
address: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory, always
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: LOGON_ASSIGN answered with ID13

**ch1-dynamic-resume-10** write CV28 back to its original value:
answered with it

- sends `$A EC 1B $C28` x2; window 10; mandatory, always
- expects ch2 `{DG}*{SYM:0,$C28}{DG}*`
- RCN-217 5.1.2: POM write answered with the new value

**ch1-dynamic-resume-11** read CV28 back: the original value

- sends `$A E4 1B 00`; window 10; mandatory, always
- expects ch2 `{DG}*{SYM:0,$C28}{DG}*`
- RCN-217 5.1: POM read answered with ID 0 and the value

### `ch1-id3-info`

*triage, firm; for vehicle decoders.* Whether the decoder sends ID 3
(Info1) in channel 1 after a speed packet, recorded against its CV28 bit
3 setting: ID 3 in channel 1 is allowed only when that bit permits it.

Assumes: Read only. CV28 is read first and captured, so the results and
vectors record the bit 3 setting the decoder had during the run. RCN-217
5.2.2 allows ID 3 in channel 1 only with CV28 bit 3 set; with the bit
clear the channel carries ADR1 and ADR2 only. The last step is optional
because RCN-217 does not require ID 3: ABSENT records that ID 3 was not
seen. A PASS with CV28 bit 3 clear in the captured value is a deviation
to read off the results by hand; a pattern cannot be made to depend on a
captured value.

**ch1-id3-info-01** read CV28: the RailCom configuration, captured
(Optional: RCN-225 marks CV28 optional (type O).)

- sends `$A E4 1B 00`; window 10; optional
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:C28`
- RCN-225 CV28: RailCom configuration; bit 3 = Info1 (ID 3) in channel 1
- RCN-217 5.1: POM read answered with ID 0 and the value

**ch1-id3-info-02** read CV28 again: the same value (Optional: RCN-225
marks CV28 optional (type O).)

- sends `$A E4 1B 00`; window 10; optional
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:C28`
- RCN-217 5.1: POM read answered with ID 0 and the value

**ch1-id3-info-03** speed packets: ID 3 in channel 1 within twenty
cutouts (ABSENT: no ID 3, which is right with CV28 bit 3 clear. PASS: ID
3 seen; compare with the captured CV28.)

- sends `$A $SPD` x2; window 20; optional
- expects ch1 `{SYM:3,*}`
- RCN-217 5.2.2: with CV28 bit 3 set the channel 1 cycle is ADR1, ADR2,
  ID 3
- RCN-217 5.2.2, Table 5: ID 3, Info1, in channel 1

### `long-address-zero`

*light, firm; for vehicle decoders.* The logon command at long address 0
(a POM read of CV29): a decoder whose CV28 bit 4 is clear must not
answer it.

Assumes: The decoder profile must state cv28_bit4 = false. Channel 1 is
not checked: RCN-217 3.1 asks for the address after packets to long
addresses 1 to 10239, and long address 0 is outside that range. Silence
here is required of a decoder with bit 4 clear, but it is weak evidence
on its own: RCN-217 5.2.4 has a decoder with bit 4 set answer only until
it has gone 5 s after power-up without a logon command, so a decoder
long on the track is silent either way. The positive half of the rule
needs a power cycle just before the packet.

**long-address-zero-01** POM read CV29 at long address 0: channel 2
silent

- sends `C0 00 E4 1C 00` x2; window 3; mandatory
- expects silent, in every cutout of the window
- RCN-217 5.2.4: the logon command is a POM read of CV29 at long address
  0; only decoders with CV28 bit 4 set may answer it

### `track-search`

*triage, firm; for vehicle decoders.* Track search: XF2 off to address 0
after a power cut, answered in channel 2 with the address and ID 14, the
time since power returned.

Assumes: Cuts the track power, so the decoder loses any DCC-A session; a
later scenario logs on again.

**track-search-04** speed packets to the decoder after a 1.5 s power
cut: not judged (Not judged. On a layout the station keeps sending to
each vehicle after a power break, so the XF2 bursts that follow come
after packets to the decoder's own address, not after idle packets
alone. One decoder answered no XF2 off when only idle packets came
before it; RCN-217 5.2.3 sets no such condition.)

- sends `$A $SPD`, after 1500 ms with track power off; window 10;
  optional
- expects ch2 `{DG}*`
- RCN-217 5.2.3: the vehicle is cut off from the track voltage for at
  least 1 s

**track-search-01** XF2 off after the power cut: address and ID 14 in
channel 2 (The search is optional, and a decoder answers only some of
the packets, about one in eight on one decoder, so each burst may draw
nothing; three bursts of 15 put 45 packets inside the 30 s after power
returns. A pass in any burst shows the feature. The pattern does not
check which address came back.)

- sends `00 DD 02` x15; window 15; optional
- expects ch2 `{SYM:1,*}{SYM:2,*}{SYM:14,*}`
- RCN-217 5.2.3: after a power break, some XF2 off packets to address 0
  are answered with the address and the time

**track-search-02** XF2 off, second burst: address and ID 14 in channel
2

- sends `00 DD 02` x15; window 15; optional
- expects ch2 `{SYM:1,*}{SYM:2,*}{SYM:14,*}`
- RCN-217 5.2.3: after a power break, some XF2 off packets to address 0
  are answered with the address and the time

**track-search-03** XF2 off, third burst: address and ID 14 in channel 2

- sends `00 DD 02` x15; window 15; optional
- expects ch2 `{SYM:1,*}{SYM:2,*}{SYM:14,*}`
- RCN-217 5.2.3: after a power break, some XF2 off packets to address 0
  are answered with the address and the time

## rcn-217/channel-2

### `function-groups`

*light, firm; for vehicle decoders.* Function group packets F0 to F28:
the address in channel 1 and an answer in channel 2 after each.

Assumes: Every function is switched off, which may turn off the loco's
lights. CV28 bits 0 and 1 set (both channels on) and bit 2 clear (no
dynamic channel 1 use); the decoder profile must state cv28_bit2.

**function-groups-01** function group, F0 to F4 off: address in channel
1, channel 2 answered

- sends `$A 80` x2; window 2; mandatory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`, ch2 `{DG}+`
- RCN-217 3.1: a vehicle decoder sends its address in channel 1 after
  every packet to a vehicle decoder
- RCN-217 4.1: the addressed decoder always answers in channel 2

**function-groups-02** function group, F5 to F8 off: address in channel
1, channel 2 answered

- sends `$A B0` x2; window 2; mandatory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`, ch2 `{DG}+`
- RCN-217 3.1: a vehicle decoder sends its address in channel 1 after
  every packet to a vehicle decoder
- RCN-217 4.1: the addressed decoder always answers in channel 2

**function-groups-03** function group, F9 to F12 off: address in channel
1, channel 2 answered

- sends `$A A0` x2; window 2; mandatory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`, ch2 `{DG}+`
- RCN-217 3.1: a vehicle decoder sends its address in channel 1 after
  every packet to a vehicle decoder
- RCN-217 4.1: the addressed decoder always answers in channel 2

**function-groups-04** function group, F13 to F20 off: address in
channel 1, channel 2 answered

- sends `$A DE 00` x2; window 2; mandatory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`, ch2 `{DG}+`
- RCN-217 3.1: a vehicle decoder sends its address in channel 1 after
  every packet to a vehicle decoder
- RCN-217 4.1: the addressed decoder always answers in channel 2

**function-groups-05** function group, F21 to F28 off: address in
channel 1, channel 2 answered

- sends `$A DF 00` x2; window 2; mandatory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`, ch2 `{DG}+`
- RCN-217 3.1: a vehicle decoder sends its address in channel 1 after
  every packet to a vehicle decoder
- RCN-217 4.1: the addressed decoder always answers in channel 2

### `instruction-coverage`

*triage, firm; for vehicle decoders.* Instructions other than the speed
and function-group packets the other scenarios use: the decoder
acknowledgement request, a 14/28-step speed packet, the speed-direction-
functions packet, the function groups F29 to F68 and a long-form binary
state. Each must put the address in channel 1 and an acknowledgement in
channel 2.

Assumes: The 14/28-step and the speed-direction-functions packets carry
speed 0, so the loco stops until the station's next refresh; F0 to F7
and F29 to F68 are switched off, which may turn off the lights. Binary
state 157 (C0 1D 01: 1 x 128 + 29) is used for the long form because
RCN-212 2.3.6 reserves the long form for states above 127. CV28 bits 0
and 1 set (both channels on) and bit 2 clear (no dynamic channel 1 use);
the decoder profile must state cv28_bit2.

**instruction-coverage-01** decoder acknowledgement request: address in
channel 1, channel 2 answered

- sends `$A 0F` x2; window 2; mandatory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`, ch2 `{DG}+`
- RCN-212 2.5.5: 0000-1111: a RailCom ACK or another channel 2 message
  is expected
- RCN-217 3.1: the addressed decoder must always answer in channel 2

**instruction-coverage-02** 14/28-step speed packet, forward, stop:
channel 2 answered

- sends `$A 60` x2; window 2; mandatory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`, ch2 `{DG}+`
- RCN-212 2.2.1: basic speed and direction packet 01RG-GGGG
- RCN-212 2.1: every operating instruction but CV access and broadcast
  is answered with ACK or another channel 2 message

**instruction-coverage-03** speed, direction and functions packet (SDF),
stop, F0 to F7 off: channel 2 answered (A decoder that does not support
the SDF packet must still acknowledge receipt (RCN-217 3.1: receipt, not
execution); ID13 capability bit 19 says whether it supports it.)

- sends `$A 3C 80 00` x2; window 2; mandatory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`, ch2 `{DG}+`
- RCN-212 2.3.7: 0011-1100 RGGG-GGGG DDDD-DDDD: speed, direction and F0
  to F7
- RCN-212 2.1: every operating instruction but CV access and broadcast
  is answered with ACK or another channel 2 message

**instruction-coverage-04** function group F29 to F36 off: channel 2
answered

- sends `$A D8 00` x2; window 2; mandatory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`, ch2 `{DG}+`
- RCN-212 2.1: 1101-1000 function control F29 to F36; answered with ACK
  or another channel 2 message

**instruction-coverage-05** function group F37 to F44 off: channel 2
answered

- sends `$A D9 00` x2; window 2; mandatory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`, ch2 `{DG}+`
- RCN-212 2.1: 1101-1001 function control F37 to F44; answered with ACK
  or another channel 2 message

**instruction-coverage-06** function group F45 to F52 off: channel 2
answered

- sends `$A DA 00` x2; window 2; mandatory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`, ch2 `{DG}+`
- RCN-212 2.1: 1101-1010 function control F45 to F52; answered with ACK
  or another channel 2 message

**instruction-coverage-07** function group F53 to F60 off: channel 2
answered

- sends `$A DB 00` x2; window 2; mandatory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`, ch2 `{DG}+`
- RCN-212 2.1: 1101-1011 function control F53 to F60; answered with ACK
  or another channel 2 message

**instruction-coverage-08** function group F61 to F68 off: channel 2
answered

- sends `$A DC 00` x2; window 2; mandatory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`, ch2 `{DG}+`
- RCN-212 2.1: 1101-1100 function control F61 to F68; answered with ACK
  or another channel 2 message

**instruction-coverage-09** long-form binary state 157 off: channel 2
answered (ID13 capability bit 18 says whether the decoder supports the
long form; receipt must be acknowledged either way.)

- sends `$A C0 1D 01` x2; window 2; mandatory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`, ch2 `{DG}+`
- RCN-212 2.3.6: 1100-0000 DLLL-LLLL HHHH-HHHH: binary state control,
  long form
- RCN-212 2.1: every operating instruction but CV access and broadcast
  is answered with ACK or another channel 2 message

### `reply-soak`

*full, firm, slow; for vehicle decoders.* Five thousand cutouts after
packets to the decoder's own address, every one carrying something in
channel 2: a soak of the rule that the addressed decoder always answers.

Assumes: One step, 5,000 cutouts, about a minute on the bench. The
runner keeps sending speed packets to the decoder's address, each with
an idle packet before it, so the window fills; the step counts only
cutouts after packets to that address. Every such cutout must hold at
least one datagram or an acknowledgement in channel 2 (RCN-217 3.1 and
4.1); one silent cutout fails the step and its position is in the detail
line. The vectors file keeps all 5,000 cutouts. A full-layer run is the
place for this; the triage scenario speed-dyn checks the same rule on
two cutouts. CV28 bit 1 set (channel 2 on).

**reply-soak-01** speed packets: channel 2 answered in every one of
5,000 own cutouts

- sends `$A $SPD`; window 5000; mandatory
- expects ch2 `{DG}+`, in every cutout of the window
- RCN-217 3.1: the addressed decoder answers in channel 2
- RCN-217 4.1: every packet to the decoder's address answered, an ACK at
  least

### `reserved-instructions`

*light, firm; for vehicle decoders.* Reserved instruction bytes and
reserved XF numbers sent to the decoder: each should still be
acknowledged in channel 2 (ACK, NACK or any datagram), and none may draw
a reply reserved for another command.

Assumes: The reserved instructions are sent with the length RCN-212 2.1
gives their group. Nothing is expected to change in the decoder. A reply
of ID 1, 2, 3 or 14 to a reserved XF would be reported by the invariant
checker (R217-21).

**reserved-instructions-01** reserved instruction 0000-0100: channel 2
answered (Advisory: 3.1 asks for an answer to every packet addressed to
the decoder, but a reserved byte is arguably not a command, and RCN-212
2.1 lists the ACK rule under its instruction list.)

- sends `$A 04` x2; window 2; advisory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`, ch2 `{DG}+`
- RCN-217 3.1: the addressed decoder must always answer in channel 2 to
  confirm error-free receipt
- RCN-217 2.5: NACK may mark an unsupported command, judged on its first
  byte
- RCN-212 2.1: 0000-010x reserved

**reserved-instructions-02** reserved instruction 0000-1110: channel 2
answered

- sends `$A 0E` x2; window 2; advisory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`, ch2 `{DG}+`
- RCN-217 3.1: the addressed decoder must always answer in channel 2 to
  confirm error-free receipt
- RCN-212 2.1: 0000-1110 reserved

**reserved-instructions-03** reserved consist instruction 0001-0100:
channel 2 answered

- sends `$A 14 00` x2; window 2; advisory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`, ch2 `{DG}+`
- RCN-217 3.1: the addressed decoder must always answer in channel 2 to
  confirm error-free receipt
- RCN-212 2.1: 0001-0100 to 0001-1111 reserved, two bytes

**reserved-instructions-04** reserved extended instruction 0010-0000:
channel 2 answered

- sends `$A 20 00` x2; window 2; advisory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`, ch2 `{DG}+`
- RCN-217 3.1: the addressed decoder must always answer in channel 2 to
  confirm error-free receipt
- RCN-212 2.1: 0010-0000 to 0011-1010 reserved, two to six bytes

**reserved-instructions-05** reserved XF4 off: channel 2 answered, no
command-related reply

- sends `$A DD 04` x2; window 2; advisory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`, ch2 `{DG}+`
- RCN-217 4.3.1: Table 10: XF4 to XF15 reserved for RailCom
- RCN-217 3.1: the addressed decoder must always answer in channel 2

**reserved-instructions-06** reserved XF15 off: channel 2 answered, no
command-related reply

- sends `$A DD 0F` x2; window 2; advisory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`, ch2 `{DG}+`
- RCN-217 4.3.1: Table 10: XF4 to XF15 reserved for RailCom
- RCN-217 3.1: the addressed decoder must always answer in channel 2

### `speed-dyn`

*triage, firm; for vehicle decoders.* A speed command to the vehicle
decoder: its address on channel 1, an acknowledgement on channel 2, and
dynamic variables if it sends them.

Assumes: CV28 bits 0 and 1 set (channels 1 and 2 enabled); CV28 bit 2
(dynamic channel 1) clear. The decoder profile must state cv28_bit2.

**speed-dyn-01** speed packet: address on channel 1, channel 2
acknowledged (A non-command-related datagram counts as the
acknowledgement (Table 6, "command related"), so any whole datagrams, or
ACKs, pass; {DG}+ matches datagram by datagram, so a cut-short one does
not.)

- sends `$A $SPD` x2; window 3; mandatory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`, ch2 `{DG}+`
- RCN-217 3.1: address in channel 1 after every packet to a vehicle
  decoder
- RCN-217 3.1: the addressed decoder must always acknowledge in channel
  2

**speed-dyn-02** dynamic variables in channel 2 (DYN is optional for
vehicle decoders (Table 6), so its absence is ABSENT, no fault. ACK fill
after the datagrams is allowed by section 3.)

- sends nothing; watches the cutouts that follow; window 10; optional
- expects ch2 `(?:{DYN:*}){1,2}{ACK}*`
- RCN-217 5.5: DYN, one or two 18-bit datagrams; the decoder chooses
  which
- RCN-217 3: the data channel may be filled up to 36 bits with ACK

## rcn-217/pom

### `cv-identity-read`

*triage, firm; for vehicle decoders.* POM reads of CV12 and CV28, so
that every run records the decoder's power-source setting and its
RailCom configuration beside the version and maker that pom-read reads.

Assumes: Read only; the values are the point. CV28 says which RailCom
options the decoder had on during the run (channel 1 use, ID 3, logon at
long address 0, automatic logon) and CV12 which power source it is set
for; both change how other scenarios read. There is no profile record in
the harness: the results file and the vectors are the record, one line
per read. The steps are optional because neither CV need exist on every
decoder; a missing CV answers as pom-missing-cv describes.

**cv-identity-read-01** read CV12: permitted operating modes

- sends `$A E4 0B 00`; window 10; optional
- expects ch2 `{DG}*{SYM:0,*}{DG}*`
- RCN-225 CV12: permitted operating modes (Zulässige Betriebsarten)
- RCN-217 5.1: POM read answered with ID 0 and the value

**cv-identity-read-02** read CV28: RailCom configuration

- sends `$A E4 1B 00`; window 10; optional
- expects ch2 `{DG}*{SYM:0,*}{DG}*`
- RCN-225 CV28: RailCom configuration bits
- RCN-217 5.1: POM read answered with ID 0 and the value

### `missing-cv`

*light, tentative; for vehicle decoders.* Tentative, U-24: how a POM
read of a CV the decoder does not have is answered. RCN-217 2.5 says a
NACK can mark a CV that does not exist ("kann"), and that ACK and NACK
should come together in one channel 2 ("sollten"). Reading A: ACK then
NACK in the first cutout. Reading B: ACKs first, the NACK in a later
cutout. Reading C: a value of 0. Reading D: a value other than 0, with
no NACK.

Assumes: Reads the profile's missing_cv four times; nothing is written.
The second read expects only ACKs in its own cutout and the watch after
it looks for the NACK in the cutouts of the packets the station sends
next. The last two reads tell a value of 0 from any other value.

**missing-cv-01** read the missing CV: ACK then NACK in the first cutout

- sends `$A $XRD 00`; window 1; optional, reading U-24
- expects ch2 `{ACK}+{NACK}+`
- RCN-217 2.5: a CV that is not supported is answered with ACK followed
  by NACK in one RailCom message

**missing-cv-02** read the missing CV again: only ACKs in the first
cutout (Sets up the watch that follows; its own outcome is not a
reading.)

- sends `$A $XRD 00`; window 1; optional
- expects ch2 `{ACK}+`, in every cutout of the window
- RCN-217 5.1.1: two ACKs while the value is not yet read

**missing-cv-03** the next cutouts to the address: the NACK later

- sends nothing; watches the cutouts that follow; window 5; optional,
  reading U-24
- expects ch2 `{ACK}*{NACK}+`
- RCN-217 5.1.1: the reply to a POM read may come in a later cutout

**missing-cv-04** read the missing CV once more: a value of 0

- sends `$A $XRD 00`; window 10; optional, reading U-24
- expects ch2 `{DG}*{SYM:0,00}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value

**missing-cv-05** read the missing CV a fourth time: any value on ID 0
(One decoder answered a read of CV1024 with ID 0 and 0xFF and no NACK at
all. If the CV exists on the decoder the profile's missing_cv is wrong
and this step passes for that reason.)

- sends `$A $XRD 00`; window 10; optional, reading U-24
- expects ch2 `{DG}*{SYM:0,*}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value

### `pom-bit-verify`

*light, firm; for vehicle decoders.* A POM bit verify of CV8 bit 0 is
answered with the whole byte.

Assumes: Nothing is written: a verify only compares.

**pom-bit-verify-01** read CV8: its value

- sends `$A E4 07 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:M`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-bit-verify-02** bit verify CV8 bit 0 = 1: the whole byte
(Advisory: 5.1.3 calls a bit read uninteresting for RailCom, as the
whole byte comes back, without saying a verify must be answered.)

- sends `$A E8 07 E8` x2; window 10; advisory
- expects ch2 `{DG}*{SYM:0,$M}{DG}*`
- RCN-217 5.1: every POM command is answered with ID 0 and the value of
  the CV

### `pom-id0-late`

*light, tentative; for vehicle decoders.* Tentative, U-05: when the ID 0
value of a POM read comes. Reading A: in the cutout after the POM packet
itself. Reading B: in the cutout after a later packet to the address, as
5.1.1 allows and Table 6's command-related rule does not.

Assumes: Reads CV8 three times; nothing is written. The second read
expects no value in its own cutout and the watch after it looks for the
value in the cutouts of the speed packets that the runner sends next to
fill the window. A decoder that answers in the first cutout every time
gives reading A twice and no B; one that always answers late gives A
absent and B.

**pom-id0-late-01** POM read CV8: the value in the cutout after the read
itself

- sends `$A E4 07 00`; window 1; optional, reading U-05
- expects ch2 `{DG}*{SYM:0,*}{DG}*`
- RCN-217 Table 6: ID 0 is command-related: sent only after its command
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-id0-late-02** POM read CV8 again: no value in the cutout after the
read itself (Sets up the watch that follows; its own outcome is not a
reading.)

- sends `$A E4 07 00`; window 1; optional
- expects ch2 `(?:(?!{SYM:0,*}){DG})*`, in every cutout of the window
- RCN-217 5.1.1: two ACKs or another message while the value is not yet
  read

**pom-id0-late-03** the next cutouts to the address: the value after a
later packet

- sends nothing; watches the cutouts that follow; window 10; optional,
  reading U-05
- expects ch2 `{DG}*{SYM:0,*}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

### `pom-missing-cv`

*triage, firm; for vehicle decoders.* A POM read of a CV the decoder
does not have: the first answer is not NACK, and the answer may be ACK
then NACK.

Assumes: The decoder profile's missing_cv must be a CV this decoder does
not have.

**pom-missing-cv-01** read the missing CV: the first answer is not NACK

- sends `$A $XRD 00`; window 1; mandatory
- expects ch2 `(?!{NACK}).*`
- RCN-217 2.5: a NACK must not be the first answer to a POM command

**pom-missing-cv-02** read the missing CV again: ACK then NACK
(Optional: for a read the NACK is a "can" (2.5, Table 2); only its place
beside the ACK is a "should". Within 20 cutouts, as 5.1.1 allows 2 s for
the SUSI range 897 to 1024.)

- sends `$A $XRD 00`; window 20; optional
- expects ch2 `{ACK}+{NACK}+`
- RCN-217 2.5: with POM a NACK can also mark a CV that does not exist;
  ACK and NACK should come together in one channel 2

### `pom-on-id12`

*light, tentative; for vehicle decoders.* Tentative, U-15: "POM on ID
12", which the 2026 editions of RCN-211 and RCN-225 name without RCN-217
saying what it is. Whether the capability page claims it, and whether a
POM read is answered with ID 0 or with an ID 12 datagram.

Assumes: Reads page 254 byte 17 by XPOM, then CV8 by POM twice, once per
reading. Nothing is written. A decoder without XPOM gives no reading on
the page; the two POM reads stand on their own.

**pom-on-id12-01** XPOM read page 254 byte 17: bit 1, POM on ID 12 (Page
byte n is CV257+n, so byte 17 is CV274, XPOM low address byte 0x11; the
first of the four bytes returned is byte 17.)

- sends `$A E4 00 FE 11`; window 10; optional, reading U-15
- expects ch2 `{DG}*{SYM:8,*}{CODE}{4}{DG}*`, and xpom0 bits_set 02
- RCN-225 2.1: page CV31 = 0, CV32 = 254, byte 17 bit 1: support of POM
  on ID 12

**pom-on-id12-02** POM read CV8: answered with ID 0

- sends `$A E4 07 00`; window 10; optional, reading U-15
- expects ch2 `{DG}*{SYM:0,*}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-on-id12-03** POM read CV8 again: answered with a 36-bit ID 12
datagram

- sends `$A E4 07 00`; window 10; optional, reading U-15
- expects ch2 `{DG}*{SYM:12,*}{CODE}{4}{DG}*`
- RCN-211 5.3: bit 5: RailCom ID 12 on normal POM commands

### `pom-railcom-block`

*light, firm; for vehicle decoders.* Read the RailCom block (CV31 = 0,
CV32 = 255): byte 0 holds the maker ID as CV8 does, bytes 128 and 129
the RailCom version. Also the short-form write of CV31 and CV32. CV31
and CV32 are put back.

Assumes: CV31 and CV32 are read first and written back, even after a
failed step, unless the second of two reads just before the write shows
the original value still there; if either cannot be read, nothing is
written. The pointer is set twice, by the short form and by two ordinary
POM writes, so that the block reads do not depend on the short form,
which a decoder need not offer.

**pom-railcom-block-01** read CV31: its original value (Advisory:
RCN-225 marks CV31 and CV32 optional (type O), though RCN-217 4.2.4
marks RailCom block bytes mandatory that only they or XPOM reach (U-39).
On a decoder without the CV the scenario stops here and nothing is
written.)

- sends `$A E4 1E 00`; window 10; advisory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:P31`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-railcom-block-02** read CV31 again: the same value (Advisory:
RCN-225 marks CV31 and CV32 optional (type O), though RCN-217 4.2.4
marks RailCom block bytes mandatory that only they or XPOM reach (U-39).
On a decoder without the CV the scenario stops here and nothing is
written.)

- sends `$A E4 1E 00`; window 10; advisory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:P31`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-railcom-block-03** read CV32: its original value (Advisory:
RCN-225 marks CV31 and CV32 optional (type O), though RCN-217 4.2.4
marks RailCom block bytes mandatory that only they or XPOM reach (U-39).
On a decoder without the CV the scenario stops here and nothing is
written.)

- sends `$A E4 1F 00`; window 10; advisory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:P32`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-railcom-block-04** read CV32 again: the same value (Advisory:
RCN-225 marks CV31 and CV32 optional (type O), though RCN-217 4.2.4
marks RailCom block bytes mandatory that only they or XPOM reach (U-39).
On a decoder without the CV the scenario stops here and nothing is
written.)

- sends `$A E4 1F 00`; window 10; advisory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:P32`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-railcom-block-05** read CV8: the maker ID

- sends `$A E4 07 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:M`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-railcom-block-06** short-form write CV31 = 0, CV32 = 255: two ID 0
in one channel 2 (Optional: a decoder need not offer the short form;
ID13 capability bit 20 says whether it does.)

- sends `$A F5 00 FF` x2; window 10; optional
- expects ch2 `{DG}*{SYM:0,00}{SYM:0,FF}{DG}*`
- RCN-217 4.3.2: the short-form write of CV31 and CV32 is answered with
  two ID 0 datagrams, CV31 first, in one channel 2

**pom-railcom-block-07** POM write CV31 = 0: answered with 0 (Optional:
RCN-225 2.1 lets a decoder that needs only one block of 256 bytes fix
CV31 and CV32 and make them read-only, and such a decoder refuses this
write. The read-back steps after the pointer writes decide whether the
page the decoder holds is the page this scenario needs.)

- sends `$A EC 1E 00` x2; window 10; optional
- expects ch2 `{DG}*{SYM:0,00}{DG}*`
- RCN-217 5.1.2: a POM write is answered with the value after the write,
  and only with the new value
- RCN-225 2.1: a decoder that needs only one block of 256 bytes has CV31
  and CV32 set to fixed values and read-only

**pom-railcom-block-08** POM write CV32 = 255: answered with 255
(Optional: RCN-225 2.1 lets a decoder that needs only one block of 256
bytes fix CV31 and CV32 and make them read-only, and such a decoder
refuses this write. The read-back steps after the pointer writes decide
whether the page the decoder holds is the page this scenario needs.)

- sends `$A EC 1F FF` x2; window 10; optional
- expects ch2 `{DG}*{SYM:0,FF}{DG}*`
- RCN-217 5.1.2: a POM write is answered with the value after the write,
  and only with the new value
- RCN-225 2.1: a decoder that needs only one block of 256 bytes has CV31
  and CV32 set to fixed values and read-only

**pom-railcom-block-15** read CV31 back: the pointer holds 0 (Optional:
a decoder with a fixed page pointer (RCN-225 2.1) may hold another page;
the steps that go through the page are then not run.)

- sends `$A E4 1E 00`; window 10; optional
- expects ch2 `{DG}*{SYM:0,00}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-railcom-block-16** read CV32 back: the pointer holds 255
(Optional: a decoder with a fixed page pointer (RCN-225 2.1) may hold
another page; the steps that go through the page are then not run.)

- sends `$A E4 1F 00`; window 10; optional, needs `read CV31 back: the
  pointer holds 0`
- expects ch2 `{DG}*{SYM:0,FF}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-railcom-block-14** CV8 is not 238: the maker ID is the short one
(A guard for the compare of block byte 0. With a long maker ID (CV8 =
238, RCN-225) byte 0 is CV108, not CV8 (RCN-217 Table 9), and the
compare is not run.)

- sends `$A E4 07 00`; window 10; optional, needs `read CV32 back: the
  pointer holds 255`
- expects ch2 `{DG}*{SYM:0,!EE}{DG}*`
- RCN-225 2, CV8: CV8 = 238 marks a long maker ID, held in CV107 and
  CV108
- RCN-217 4.2.4, Table 9: byte 0 corresponds to CV8, or to CV108 with a
  long maker ID

**pom-railcom-block-09** block byte 0 (CV257): the maker ID, as CV8 for
a short maker ID

- sends `$A E5 00 00`; window 10; mandatory, needs `CV8 is not 238: the
  maker ID is the short one`
- expects ch2 `{DG}*{SYM:0,$M}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout
- RCN-217 4.2.4: the RailCom block, CV31 = 0 and CV32 = 255: bytes 0 and
  1 hold the maker ID, little endian, so byte 0 is CV8

**pom-railcom-block-10** block byte 128 (CV385): RailCom version before
the point (The value is recorded, not judged: Table 9 says only that the
byte holds the version before the point. A decoder without the block
answers ACK then NACK (RCN-217 2.5) and fails this step, since byte 128
is mandatory (4.2.4).)

- sends `$A E5 80 00`; window 10; mandatory, needs `read CV32 back: the
  pointer holds 255`
- expects ch2 `{DG}*{SYM:0,*}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout
- RCN-217 4.2.4: the RailCom block, CV31 = 0 and CV32 = 255: byte 128,
  the RailCom version before the point, is mandatory

**pom-railcom-block-11** block byte 129 (CV386): RailCom version after
the point

- sends `$A E5 81 00`; window 10; mandatory, needs `read CV32 back: the
  pointer holds 255`
- expects ch2 `{DG}*{SYM:0,*}{DG}*|{ACK}+{NACK}`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout
- RCN-217 4.2.4: the RailCom block, CV31 = 0 and CV32 = 255: byte 129,
  the RailCom version after the point, is mandatory

**pom-railcom-block-17** CV31 before the restore: a first read, to take
in a late reply (Not judged. A POM value may come late, in the window of
the next read. This read takes in a late value of an earlier read, so
that the read after it can only show this CV.)

- sends `$A E4 1E 00`; window 10; optional, always
- expects ch2 `{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-railcom-block-19** CV31 before the restore, read again: still its
original value (The read before this one is of the same CV, so the value
seen here is this CV's, late or not. When it is the original value the
write back is not sent, which is the case on a decoder with a fixed page
pointer (RCN-225 2.1). In every other case, another value, ACK then NACK
or no reply, the write back is sent.)

- sends `$A E4 1E 00`; window 10; optional, always
- expects ch2 `{DG}*{SYM:0,$P31}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-railcom-block-12** write CV31 back: answered with its original
value

- sends `$A EC 1E $P31` x2; window 10; mandatory, always, unless `CV31
  before the restore, read again: still its original value`
- expects ch2 `{DG}*{SYM:0,$P31}{DG}*`
- RCN-217 5.1.2: a POM write is answered with the value after the write,
  and only with the new value

**pom-railcom-block-18** CV32 before the restore: a first read, to take
in a late reply (Not judged. A POM value may come late, in the window of
the next read. This read takes in a late value of an earlier read, so
that the read after it can only show this CV.)

- sends `$A E4 1F 00`; window 10; optional, always
- expects ch2 `{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-railcom-block-20** CV32 before the restore, read again: still its
original value (The read before this one is of the same CV, so the value
seen here is this CV's, late or not. When it is the original value the
write back is not sent, which is the case on a decoder with a fixed page
pointer (RCN-225 2.1). In every other case, another value, ACK then NACK
or no reply, the write back is sent.)

- sends `$A E4 1F 00`; window 10; optional, always
- expects ch2 `{DG}*{SYM:0,$P32}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-railcom-block-13** write CV32 back: answered with its original
value

- sends `$A EC 1F $P32` x2; window 10; mandatory, always, unless `CV32
  before the restore, read again: still its original value`
- expects ch2 `{DG}*{SYM:0,$P32}{DG}*`
- RCN-217 5.1.2: a POM write is answered with the value after the write,
  and only with the new value

### `pom-read`

*triage, firm; for vehicle decoders.* POM read of CV8, CV7, CV17, CV18
and CV29, each sent once: the first reply may be two ACKs, the value (ID
0) must follow in a later cutout to the same address.

Assumes: The decoder must keep being addressed for a late reply to
arrive (RCN-217 5.1.1); the controller's own refresh of the loco does
that, or the watching steps' packets. Read only; no CV is written.

**pom-read-01** read CV8: value in channel 2 (The standard's limit is
0.5 s, not a cutout count; ten cutouts to one running loco is of that
order on the bench station. Version 1 does not time it. {DG} matches the
datagrams around it whole, so the ID is not found inside another
datagram.)

- sends `$A E4 07 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`
- RCN-217 5.1.1: ID 0 with the CV value, possibly in a later cutout,
  within 0.5 s

**pom-read-02** read CV7: the value, perhaps after two ACKs

- sends `$A E4 06 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout
- RCN-217 5.1: two ACKs may come first, the value after any later
  command

**pom-read-03** read CV17: long address, high byte (Advisory: RCN-217
5.1.1 has a decoder answer a read of any CV it has, and RCN-225 marks
this CV mandatory (type M); the step is advisory in this version. Read
here, outside any DCC-A scenario, so that a missing answer does not stop
the steps after it. {DG} matches the datagrams around it whole, so the
ID is not found inside another datagram.)

- sends `$A E4 10 00`; window 10; advisory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-read-04** read CV18: long address, low byte (Advisory: RCN-217
5.1.1 has a decoder answer a read of any CV it has, and RCN-225 marks
this CV mandatory (type M); the step is advisory in this version. Read
here, outside any DCC-A scenario, so that a missing answer does not stop
the steps after it. {DG} matches the datagrams around it whole, so the
ID is not found inside another datagram.)

- sends `$A E4 11 00`; window 10; advisory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-read-05** read CV29: configuration, whose bit 5 says whether CV17
and CV18 are in use (Advisory: RCN-217 5.1.1 has a decoder answer a read
of any CV it has, and RCN-225 marks this CV mandatory (type M); the step
is advisory in this version. Read here, outside any DCC-A scenario, so
that a missing answer does not stop the steps after it. {DG} matches the
datagrams around it whole, so the ID is not found inside another
datagram.)

- sends `$A E4 1C 00`; window 10; advisory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

### `pom-read-back-to-back`

*triage, firm; for vehicle decoders.* POM reads of CV7, CV8 and CV29
sent in quick succession, two copies each: every reply carries the value
of the CV its own command named, never the value of the command before
it.

Assumes: Read only. The first six steps read each CV slowly, twice, and
capture the values; the last four read the same CVs one straight after
another, two copies each with an idle packet between the copies (RCN-211
6), and expect each reply to match its own CV. A reply that lags one
command behind would carry the previous CV's value. CV7 (version), CV8
(maker) and CV29 (configuration) differ from one another on almost every
decoder; if two of the captured values happen to be equal, a lag between
those two reads would not show, which the captured values make plain.

**pom-read-back-to-back-01** read CV7 slowly: captured

- sends `$A E4 06 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:V7`
- RCN-217 5.1: POM read answered with ID 0 and the value

**pom-read-back-to-back-02** read CV8 slowly: captured

- sends `$A E4 07 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:V8`
- RCN-217 5.1: POM read answered with ID 0 and the value

**pom-read-back-to-back-03** read CV29 slowly: captured

- sends `$A E4 1C 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:V29`
- RCN-217 5.1: POM read answered with ID 0 and the value

**pom-read-back-to-back-04** read CV7 again: the same value

- sends `$A E4 06 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:V7`
- RCN-217 5.1: POM read answered with ID 0 and the value

**pom-read-back-to-back-05** read CV8 again: the same value

- sends `$A E4 07 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:V8`
- RCN-217 5.1: POM read answered with ID 0 and the value

**pom-read-back-to-back-06** read CV29 again: the same value

- sends `$A E4 1C 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:V29`
- RCN-217 5.1: POM read answered with ID 0 and the value

**pom-read-back-to-back-07** read CV7, two copies, straight after: CV7's
value

- sends `$A E4 06 00` x2; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,$V7}{DG}*`
- RCN-214 2: the CV named by the command is the one read
- RCN-217 5.1: POM read answered with ID 0 and the value of that CV

**pom-read-back-to-back-08** read CV8, two copies, straight after: CV8's
value in the window

- sends `$A E4 07 00` x2; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,$V8}{DG}*`
- RCN-217 5.1: POM read answered with ID 0 and the value of that CV

**pom-read-back-to-back-09** read CV29, two copies, straight after:
CV29's value in the window

- sends `$A E4 1C 00` x2; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,$V29}{DG}*`
- RCN-217 5.1: POM read answered with ID 0 and the value of that CV

**pom-read-back-to-back-10** read CV7 once more, two copies: CV7's value
in the window

- sends `$A E4 06 00` x2; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,$V7}{DG}*`
- RCN-217 5.1: POM read answered with ID 0 and the value of that CV

### `pom-readonly-write`

*full, firm; for vehicle decoders.* A POM write to a read-only byte of
the RailCom block, the version number before the point, is answered with
the value that is there, and the value stays. CV31, CV32 and the byte
are read first and written back, CV31 and CV32 only if they no longer
hold their original values.

Assumes: Writes 0 to block byte 128 (CV385 with CV31 = 0, CV32 = 255),
which Table 9 marks read-only and mandatory, and whose value 0 would be
no version. A decoder that follows Table 9 leaves it; the original is
captured first and always written back, which repairs a decoder that did
take the write. CV31 and CV32 are read twice first and restored with two
POM writes each unless the second of two reads just before the write
shows the original value still there; if either cannot be read, nothing
is written.

**pom-readonly-write-01** read CV31: its original value (Advisory:
RCN-225 marks CV31 and CV32 optional (type O), though RCN-217 4.2.4
marks RailCom block bytes mandatory that only they or XPOM reach (U-39).
On a decoder without the CV the scenario stops here and nothing is
written.)

- sends `$A E4 1E 00`; window 10; advisory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:P31`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-readonly-write-02** read CV31 again: the same value (Advisory:
RCN-225 marks CV31 and CV32 optional (type O), though RCN-217 4.2.4
marks RailCom block bytes mandatory that only they or XPOM reach (U-39).
On a decoder without the CV the scenario stops here and nothing is
written.)

- sends `$A E4 1E 00`; window 10; advisory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:P31`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-readonly-write-03** read CV32: its original value (Advisory:
RCN-225 marks CV31 and CV32 optional (type O), though RCN-217 4.2.4
marks RailCom block bytes mandatory that only they or XPOM reach (U-39).
On a decoder without the CV the scenario stops here and nothing is
written.)

- sends `$A E4 1F 00`; window 10; advisory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:P32`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-readonly-write-04** read CV32 again: the same value (Advisory:
RCN-225 marks CV31 and CV32 optional (type O), though RCN-217 4.2.4
marks RailCom block bytes mandatory that only they or XPOM reach (U-39).
On a decoder without the CV the scenario stops here and nothing is
written.)

- sends `$A E4 1F 00`; window 10; advisory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:P32`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-readonly-write-05** POM write CV31 = 0: answered with 0 (Optional:
RCN-225 2.1 lets a decoder that needs only one block of 256 bytes fix
CV31 and CV32 and make them read-only, and such a decoder refuses this
write. The read-back steps after the pointer writes decide whether the
page the decoder holds is the page this scenario needs.)

- sends `$A EC 1E 00` x2; window 10; optional
- expects ch2 `{DG}*{SYM:0,00}{DG}*`
- RCN-217 5.1.2: a POM write is answered with the value after the write,
  and only with the new value
- RCN-225 2.1: a decoder that needs only one block of 256 bytes has CV31
  and CV32 set to fixed values and read-only

**pom-readonly-write-06** POM write CV32 = 255: answered with 255
(Optional: RCN-225 2.1 lets a decoder that needs only one block of 256
bytes fix CV31 and CV32 and make them read-only, and such a decoder
refuses this write. The read-back steps after the pointer writes decide
whether the page the decoder holds is the page this scenario needs.)

- sends `$A EC 1F FF` x2; window 10; optional
- expects ch2 `{DG}*{SYM:0,FF}{DG}*`
- RCN-217 5.1.2: a POM write is answered with the value after the write,
  and only with the new value
- RCN-225 2.1: a decoder that needs only one block of 256 bytes has CV31
  and CV32 set to fixed values and read-only

**pom-readonly-write-13** read CV31 back: the pointer holds 0 (Optional:
a decoder with a fixed page pointer (RCN-225 2.1) may hold another page;
the steps that go through the page are then not run.)

- sends `$A E4 1E 00`; window 10; optional
- expects ch2 `{DG}*{SYM:0,00}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-readonly-write-14** read CV32 back: the pointer holds 255
(Optional: a decoder with a fixed page pointer (RCN-225 2.1) may hold
another page; the steps that go through the page are then not run.)

- sends `$A E4 1F 00`; window 10; optional, needs `read CV31 back: the
  pointer holds 0`
- expects ch2 `{DG}*{SYM:0,FF}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-readonly-write-07** block byte 128 (CV385): the RailCom version
before the point (A decoder without the block stops here: nothing more
is written and the pointer is still restored.)

- sends `$A E5 80 00`; window 10; mandatory, needs `read CV32 back: the
  pointer holds 255`
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:R128`
- RCN-217 4.2.4: RailCom block byte 128, version, mandatory and read-
  only

**pom-readonly-write-08** POM write 0 to block byte 128: answered with
the value that is there

- sends `$A ED 80 00` x2; window 10; mandatory, needs `read CV32 back:
  the pointer holds 255`
- expects ch2 `{DG}*{SYM:0,$R128}{DG}*`
- RCN-217 5.1.2: the reply carries the CV value after the write, not the
  value sent
- RCN-217 4.2.4: Table 9: byte 128 is R, read-only

**pom-readonly-write-09** block byte 128 read back: unchanged

- sends `$A E5 80 00`; window 10; mandatory, needs `read CV32 back: the
  pointer holds 255`
- expects ch2 `{DG}*{SYM:0,$R128}{DG}*`
- RCN-217 4.2.4: Table 9: byte 128 is R, read-only

**pom-readonly-write-10** write the version byte back: answered with it
(A rewrite of the value that is there on a decoder that left the byte
alone; a repair on one that took the write of 0.)

- sends `$A ED 80 $R128` x2; window 10; mandatory, always
- expects ch2 `{DG}*{SYM:0,$R128}{DG}*`
- RCN-217 5.1.2: a POM write is answered with the value in the CV after
  the operation

**pom-readonly-write-15** CV31 before the restore: a first read, to take
in a late reply (Not judged. A POM value may come late, in the window of
the next read. This read takes in a late value of an earlier read, so
that the read after it can only show this CV.)

- sends `$A E4 1E 00`; window 10; optional, always
- expects ch2 `{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-readonly-write-17** CV31 before the restore, read again: still its
original value (The read before this one is of the same CV, so the value
seen here is this CV's, late or not. When it is the original value the
write back is not sent, which is the case on a decoder with a fixed page
pointer (RCN-225 2.1). In every other case, another value, ACK then NACK
or no reply, the write back is sent.)

- sends `$A E4 1E 00`; window 10; optional, always
- expects ch2 `{DG}*{SYM:0,$P31}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-readonly-write-11** write CV31 back: answered with its original
value

- sends `$A EC 1E $P31` x2; window 10; mandatory, always, unless `CV31
  before the restore, read again: still its original value`
- expects ch2 `{DG}*{SYM:0,$P31}{DG}*`
- RCN-217 5.1.2: a POM write is answered with the value after the write,
  and only with the new value

**pom-readonly-write-16** CV32 before the restore: a first read, to take
in a late reply (Not judged. A POM value may come late, in the window of
the next read. This read takes in a late value of an earlier read, so
that the read after it can only show this CV.)

- sends `$A E4 1F 00`; window 10; optional, always
- expects ch2 `{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-readonly-write-18** CV32 before the restore, read again: still its
original value (The read before this one is of the same CV, so the value
seen here is this CV's, late or not. When it is the original value the
write back is not sent, which is the case on a decoder with a fixed page
pointer (RCN-225 2.1). In every other case, another value, ACK then NACK
or no reply, the write back is sent.)

- sends `$A E4 1F 00`; window 10; optional, always
- expects ch2 `{DG}*{SYM:0,$P32}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-readonly-write-12** write CV32 back: answered with its original
value

- sends `$A EC 1F $P32` x2; window 10; mandatory, always, unless `CV32
  before the restore, read again: still its original value`
- expects ch2 `{DG}*{SYM:0,$P32}{DG}*`
- RCN-217 5.1.2: a POM write is answered with the value after the write,
  and only with the new value

### `pom-short-form-single-copy`

*light, firm; for vehicle decoders.* One copy of the short-form write of
CV31 and CV32 must not change them: RCN-214 says the pair writes need
two identical packets like the long form. CV31 and CV32 are read before
and after and written back unless they still hold their original values.

Assumes: The single copy writes CV31 = 0, CV32 = 254, the capability
page pointer, which is harmless if it did take. If the pointer already
holds 0 and 254 the vector proves nothing. CV31 and CV32 are read twice
first and written back with two ordinary POM writes, even after a failed
step, unless the second of two reads just before the write shows the
original value still there; if either cannot be read, nothing is
written.

**pom-short-form-single-copy-01** read CV31: its original value
(Advisory: RCN-225 marks CV31 and CV32 optional (type O), though RCN-217
4.2.4 marks RailCom block bytes mandatory that only they or XPOM reach
(U-39). On a decoder without the CV the scenario stops here and nothing
is written.)

- sends `$A E4 1E 00`; window 10; advisory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:P31`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-short-form-single-copy-02** read CV31 again: the same value
(Advisory: RCN-225 marks CV31 and CV32 optional (type O), though RCN-217
4.2.4 marks RailCom block bytes mandatory that only they or XPOM reach
(U-39). On a decoder without the CV the scenario stops here and nothing
is written.)

- sends `$A E4 1E 00`; window 10; advisory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:P31`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-short-form-single-copy-03** read CV32: its original value
(Advisory: RCN-225 marks CV31 and CV32 optional (type O), though RCN-217
4.2.4 marks RailCom block bytes mandatory that only they or XPOM reach
(U-39). On a decoder without the CV the scenario stops here and nothing
is written.)

- sends `$A E4 1F 00`; window 10; advisory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:P32`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-short-form-single-copy-04** read CV32 again: the same value
(Advisory: RCN-225 marks CV31 and CV32 optional (type O), though RCN-217
4.2.4 marks RailCom block bytes mandatory that only they or XPOM reach
(U-39). On a decoder without the CV the scenario stops here and nothing
is written.)

- sends `$A E4 1F 00`; window 10; advisory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:P32`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-short-form-single-copy-05** one copy of short-form write CV31 = 0,
CV32 = 254: not answered with the pair (Advisory: the short form is
optional, and a decoder that offers it may answer a first copy with the
old pair as 5.1.2 tolerates for the long form. Only the new pair here
would show one copy was acted on; the reads that follow are the proof.)

- sends `$A F5 00 FE`; window 5; advisory
- expects ch2 `(?:(?!{SYM:0,00}{SYM:0,FE}){DG})*`, in every cutout of
  the window
- RCN-214 3.2: short form CV31/CV32 also needs two identical packets
- RCN-217 4.3.2: the short-form write of CV31 and CV32 is answered with
  two ID 0 datagrams, CV31 first, in one channel 2

**pom-short-form-single-copy-06** read CV31: still the original value

- sends `$A E4 1E 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,$P31}{DG}*`
- RCN-214 3.2: KKKK = 0101: two identical packets are required before
  the decoder may replace the CVs

**pom-short-form-single-copy-07** read CV32: still the original value

- sends `$A E4 1F 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,$P32}{DG}*`
- RCN-214 3.2: KKKK = 0101: two identical packets are required before
  the decoder may replace the CVs

**pom-short-form-single-copy-10** CV31 before the restore: a first read,
to take in a late reply (Not judged. A POM value may come late, in the
window of the next read. This read takes in a late value of an earlier
read, so that the read after it can only show this CV.)

- sends `$A E4 1E 00`; window 10; optional, always
- expects ch2 `{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-short-form-single-copy-12** CV31 before the restore, read again:
still its original value (The read before this one is of the same CV, so
the value seen here is this CV's, late or not. When it is the original
value the write back is not sent, which is the case on a decoder with a
fixed page pointer (RCN-225 2.1). In every other case, another value,
ACK then NACK or no reply, the write back is sent.)

- sends `$A E4 1E 00`; window 10; optional, always
- expects ch2 `{DG}*{SYM:0,$P31}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-short-form-single-copy-08** write CV31 back: answered with its
original value

- sends `$A EC 1E $P31` x2; window 10; mandatory, always, unless `CV31
  before the restore, read again: still its original value`
- expects ch2 `{DG}*{SYM:0,$P31}{DG}*`
- RCN-217 5.1.2: a POM write is answered with the value after the write,
  and only with the new value

**pom-short-form-single-copy-11** CV32 before the restore: a first read,
to take in a late reply (Not judged. A POM value may come late, in the
window of the next read. This read takes in a late value of an earlier
read, so that the read after it can only show this CV.)

- sends `$A E4 1F 00`; window 10; optional, always
- expects ch2 `{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-short-form-single-copy-13** CV32 before the restore, read again:
still its original value (The read before this one is of the same CV, so
the value seen here is this CV's, late or not. When it is the original
value the write back is not sent, which is the case on a decoder with a
fixed page pointer (RCN-225 2.1). In every other case, another value,
ACK then NACK or no reply, the write back is sent.)

- sends `$A E4 1F 00`; window 10; optional, always
- expects ch2 `{DG}*{SYM:0,$P32}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-short-form-single-copy-09** write CV32 back: answered with its
original value

- sends `$A EC 1F $P32` x2; window 10; mandatory, always, unless `CV32
  before the restore, read again: still its original value`
- expects ch2 `{DG}*{SYM:0,$P32}{DG}*`
- RCN-217 5.1.2: a POM write is answered with the value after the write,
  and only with the new value

### `pom-write-benign`

*light, firm; for vehicle decoders.* POM byte write and bit write on a
CV whose value does not matter, each answered with the value after the
write; the original value is put back.

Assumes: The decoder profile's benign_cv must accept any value from 0 to
255 and its value must change nothing the decoder does, such as a user
identification CV. The scenario writes 0x55, then clears bit 0, and
always writes the original back, even after a failed step; if the
original cannot be read, nothing is written.

**pom-write-benign-01** read the benign CV: its original value

- sends `$A $BRD 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:V`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-write-benign-02** read the benign CV again: the same value

- sends `$A $BRD 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:V`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-write-benign-03** byte write 0x55: answered with 0x55

- sends `$A $BWR 55` x2; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,55}{DG}*`
- RCN-217 5.1.2: a POM write is answered with the value after the write,
  and only with the new value

**pom-write-benign-04** read back: 0x55

- sends `$A $BRD 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,55}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-write-benign-05** bit write, clear bit 0: answered with the whole
byte, 0x54

- sends `$A $BBIT F0` x2; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,54}{DG}*`
- RCN-217 5.1.3: a POM bit write is answered with the whole byte after
  the write

**pom-write-benign-06** read back: 0x54

- sends `$A $BRD 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,54}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-write-benign-07** write the original value back: answered with it

- sends `$A $BWR $V` x2; window 10; mandatory, always
- expects ch2 `{DG}*{SYM:0,$V}{DG}*`
- RCN-217 5.1.2: a POM write is answered with the value after the write,
  and only with the new value

**pom-write-benign-08** read back: the original value

- sends `$A $BRD 00`; window 10; mandatory, always
- expects ch2 `{DG}*{SYM:0,$V}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

### `pom-write-interrupted`

*light, firm; for vehicle decoders.* Two copies of a POM byte write with
another packet to the decoder between them must not change the CV:
RCN-214 says any other packet to the same decoder before the second copy
cancels the write. The benign CV is read before and after; the original
is always written back.

Assumes: The decoder profile's benign_cv must accept any value from 0 to
255 and its value must change nothing the decoder does. The copies write
0x55; if the CV already holds 0x55 the vector proves nothing. The
interrupting packet is an acknowledgement request to the run address,
sent by the scenario itself so that the vector does not depend on what
else the station sends between steps. CV28 bits 0 and 1 set (both
channels on) and bit 2 clear (no dynamic channel 1 use); the decoder
profile must state cv28_bit2.

**pom-write-interrupted-01** read the benign CV: its original value

- sends `$A $BRD 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:V`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-write-interrupted-02** read the benign CV again: the same value

- sends `$A $BRD 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:V`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-write-interrupted-03** first copy of byte write 0x55: not answered
with 0x55 (Advisory for the reason given in pom-write-single-copy: the
old value after a first copy is tolerated by 5.1.2; the read after the
second copy is the proof.)

- sends `$A $BWR 55`; window 5; advisory
- expects ch2 `(?:(?!{SYM:0,55}){DG})*`, in every cutout of the window
- RCN-214 2.4: two identical packets are required before the decoder may
  change a CV
- RCN-217 5.1.2: before the write takes effect: ACKs or an unrelated
  message

**pom-write-interrupted-04** acknowledgement request between the copies:
answered

- sends `$A 0F`; window 2; mandatory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`, ch2 `{DG}+`
- RCN-214 2.4: any other packet to the same decoder before the second
  identical packet makes the write invalid
- RCN-217 3.1: the addressed decoder answers in channel 2

**pom-write-interrupted-05** second copy of byte write 0x55 after the
interruption: not answered with 0x55 (Advisory for the same reason as
the first copy. A value of 0x55 here means the decoder counted the two
copies across the interrupting packet.)

- sends `$A $BWR 55`; window 5; advisory
- expects ch2 `(?:(?!{SYM:0,55}){DG})*`, in every cutout of the window
- RCN-214 2.4: any other packet to the same decoder before the second
  identical packet makes the write invalid

**pom-write-interrupted-06** read back: still the original value

- sends `$A $BRD 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,$V}{DG}*`
- RCN-214 2.4: any other packet to the same decoder before the second
  identical packet makes the write invalid
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-write-interrupted-07** write the original value back: answered
with it

- sends `$A $BWR $V` x2; window 10; mandatory, always
- expects ch2 `{DG}*{SYM:0,$V}{DG}*`
- RCN-217 5.1.2: a POM write is answered with the value after the write,
  and only with the new value

**pom-write-interrupted-08** read back: the original value

- sends `$A $BRD 00`; window 10; mandatory, always
- expects ch2 `{DG}*{SYM:0,$V}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

### `pom-write-single-copy`

*light, firm; for vehicle decoders.* One copy of a POM byte write must
not change the CV: RCN-214 needs two identical packets before the
decoder may write. The benign CV is read before and after; the original
is always written back.

Assumes: The decoder profile's benign_cv must accept any value from 0 to
255 and its value must change nothing the decoder does. The single copy
writes 0x55; if the CV already holds 0x55 the vector proves nothing, so
choose a benign CV that does not. The restore write is a harmless
rewrite of the original when nothing changed.

**pom-write-single-copy-01** read the benign CV: its original value

- sends `$A $BRD 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:V`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-write-single-copy-02** read the benign CV again: the same value

- sends `$A $BRD 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:V`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-write-single-copy-03** one copy of byte write 0x55: not answered
with 0x55 (Advisory: 5.1.2 itself notes decoders that answer the first
copy with the old value, and the receiver is told to discard any value
after a first write. Only 0x55 here would show that one copy was acted
on; the read in the next step is the proof either way.)

- sends `$A $BWR 55`; window 5; advisory
- expects ch2 `(?:(?!{SYM:0,55}){DG})*`, in every cutout of the window
- RCN-214 2.4: two identical packets are required before the decoder may
  change a CV
- RCN-217 5.1.2: before the write takes effect: ACKs or an unrelated
  message, never the old value

**pom-write-single-copy-04** read back: still the original value

- sends `$A $BRD 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,$V}{DG}*`
- RCN-214 2.4: two identical packets are required before the decoder may
  change a CV
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**pom-write-single-copy-05** write the original value back: answered
with it

- sends `$A $BWR $V` x2; window 10; mandatory, always
- expects ch2 `{DG}*{SYM:0,$V}{DG}*`
- RCN-217 5.1.2: a POM write is answered with the value after the write,
  and only with the new value

**pom-write-single-copy-06** read back: the original value

- sends `$A $BRD 00`; window 10; mandatory, always
- expects ch2 `{DG}*{SYM:0,$V}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

### `reserved-cv-forms`

*light, firm; for vehicle decoders.* Reserved forms of the CV access
instructions: the long form and XPOM with KK = 00, and the short form
with KKKK = 0000 and 0001. None may be answered with a CV value (ID 0).

Assumes: Whether anything was written cannot be checked, since a
reserved form names no CV in any defined way; the check is only that no
ID 0 value comes back. CV access instructions are exempt from the
acknowledgement rule of RCN-212 2.1, so silence passes too.

**reserved-cv-forms-01** long form KK = 00 on CV8: no ID 0 reply
(Advisory: the standard says what KK = 00 is not, not what a decoder
does with it. An ID 0 value would mean the decoder read the instruction
as a POM. RCN-214 1.2 has decoders ignore every command they do not
support; the step is advisory in this version.)

- sends `$A E0 07 00` x2; window 3; advisory
- expects ch2 `(?:(?!{SYM:0,*}){DG})*`, in every cutout of the window
- RCN-214 2.2: KK = 00 reserved
- RCN-212 2.1: CV access instructions are excepted from the
  acknowledgement rule

**reserved-cv-forms-02** XPOM KK = 00 on CV8: no ID 0 or XPOM reply
(RCN-214 1.2 has decoders ignore every command they do not support; the
step is advisory in this version.)

- sends `$A E0 00 00 07` x2; window 3; advisory
- expects the pattern below (ch2), in every cutout of the window
- RCN-214 4: XPOM KK = 00 reserved

  ```text
  (?:(?!{SYM:0,*}|{SYM:8,*}|{SYM:9,*}|{SYM:10,*}|{SYM:11,*}){DG})*
  ```

**reserved-cv-forms-03** short form KKKK = 0000: no ID 0 reply (RCN-214
1.2 has decoders ignore every command they do not support; the step is
advisory in this version.)

- sends `$A F0 00` x2; window 3; advisory
- expects ch2 `(?:(?!{SYM:0,*}){DG})*`, in every cutout of the window
- RCN-214 3.2: KKKK = 0000 must not be used

**reserved-cv-forms-04** short form KKKK = 0001: no ID 0 reply (RCN-214
1.2 has decoders ignore every command they do not support; the step is
advisory in this version.)

- sends `$A F1 00` x2; window 3; advisory
- expects ch2 `(?:(?!{SYM:0,*}){DG})*`, in every cutout of the window
- RCN-214 3.2: the remaining KKKK values are reserved

## rcn-217/xpom

### `xpom-block`

*triage, firm; for vehicle decoders.* The RailCom block read through
XPOM's linear 24-bit address, without touching CV31 and CV32: byte 0
must equal CV8 and byte 128, the RailCom version before the point, must
not be 0.

Assumes: Read only. The XPOM address bytes are CV31, CV32 and the
offset, so 00 FF 00 is byte 0 of the block that CV31 = 0, CV32 = 255
selects (RCN-214 4, RCN-217 4.2.4). Two different sequence numbers are
used so that the second read is not taken for a repeat of the first
(RCN-217 5.6).

**xpom-block-01** read CV8: the maker ID

- sends `$A E4 07 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:M`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**xpom-block-04** CV8 is not 238: the maker ID is the short one (A guard
for the compare of block byte 0. With a long maker ID (CV8 = 238,
RCN-225) byte 0 is CV108, not CV8 (RCN-217 Table 9), and the compare is
not run.)

- sends `$A E4 07 00`; window 10; optional
- expects ch2 `{DG}*{SYM:0,!EE}{DG}*`
- RCN-225 2, CV8: CV8 = 238 marks a long maker ID, held in CV107 and
  CV108
- RCN-217 4.2.4, Table 9: byte 0 corresponds to CV8, or to CV108 with a
  long maker ID

**xpom-block-02** XPOM read block bytes 0 to 3, SS = 0: byte 0 is the
maker ID, as CV8 for a short maker ID (Optional because XPOM is (RCN-217
Table 6). The first of the four bytes is in the 12-bit head of the
datagram, which {SYM:8,$M} matches against the CV8 value captured
above.)

- sends `$A E4 00 FF 00`; window 10; optional, needs `CV8 is not 238:
  the maker ID is the short one`
- expects ch2 `{DG}*{SYM:8,$M}{CODE}{4}{DG}*`
- RCN-214 4: XPOM 24-bit address: CV31, CV32, then the CV within the
  page
- RCN-217 4.2.4: Table 9: block bytes 0 and 1 hold the maker ID, little
  endian
- RCN-217 5.6.1: the reply is ID 8 to 11 by sequence number with the
  four CV values

**xpom-block-03** XPOM read block bytes 128 to 131, SS = 1: the RailCom
version (Bytes 128 and 129, the version before and after the point, are
the first two bytes of the reply. They are recorded, not judged: Table 9
says only what the bytes hold.)

- sends `$A E5 00 FF 80`; window 10; optional
- expects ch2 `{DG}*{SYM:9,*}{CODE}{4}{DG}*`
- RCN-217 4.2.4: Table 9: byte 128 is the RailCom version before the
  point, mandatory
- RCN-217 5.6.1: the reply is ID 8 to 11 by sequence number with the
  four CV values

### `xpom-queue`

*triage, firm; for vehicle decoders.* Four XPOM reads with sequence
numbers 0 to 3 in turn, each answered with the ID of its own sequence
number within three cutouts, before the next is sent: the decoder serves
distinct sequence numbers in order.

Assumes: XPOM is optional (RCN-217 Table 6), so every step is optional
and nothing here can fail a run. Read only. RCN-217 5.6 makes the
decoder keep a queue of four XPOM commands, serve them in order, and
answer the first no later than the cutout of the third command. The
harness cannot test that queue: a step sends one packet and the
station's refresh packets fall between steps, and a reply landing in one
of those cutouts is not seen by the step that follows. So each read here
waits for its own reply, which tests that four distinct sequence numbers
are answered in order with the right ID, not that four can be
outstanding at once. The window of three covers the decoder that answers
in the cutout of the next packet to its address. Sequence numbers start
at 0 after power-up; the first step's result can depend on the decoder's
earlier XPOM traffic.

**xpom-queue-01** XPOM read CV1 to CV4, SS = 0: reply ID 8 (RCN-217 5.6
sets the deadline by commands, not cutouts: the reply to the first XPOM
read comes no later than the cutout of the third. With one read sent the
text gives no limit; the window of three cutouts is this scenario's
choice.)

- sends `$A E4 00 00 00`; window 3; optional
- expects ch2 `{DG}*{SYM:8,*}{CODE}{4}{DG}*`
- RCN-214 4: XPOM read, KK = 01, 24-bit CV address
- RCN-217 5.6: a queue for four XPOM commands, processed in order

**xpom-queue-02** XPOM read CV5 to CV8, SS = 1: reply ID 9

- sends `$A E5 00 00 04`; window 3; optional
- expects ch2 `{DG}*{SYM:9,*}{CODE}{4}{DG}*`
- RCN-217 5.6: a queue for four XPOM commands, processed in order

**xpom-queue-03** XPOM read CV9 to CV12, SS = 2: reply ID 10

- sends `$A E6 00 00 08`; window 3; optional
- expects ch2 `{DG}*{SYM:10,*}{CODE}{4}{DG}*`
- RCN-217 5.6: a queue for four XPOM commands, processed in order

**xpom-queue-04** XPOM read CV13 to CV16, SS = 3: reply ID 11

- sends `$A E7 00 00 0C`; window 3; optional
- expects ch2 `{DG}*{SYM:11,*}{CODE}{4}{DG}*`
- RCN-217 5.6.1: 36-bit reply, ID 11 for SS = 11, four CV values

### `xpom-read`

*triage, firm; for vehicle decoders.* XPOM read of four CVs with each
sequence number in turn: a 36-bit reply with ID 8 to 11 carrying the
four values, and the first read resent with the same sequence number as
the standard asks when no reply comes.

Assumes: XPOM is optional (RCN-217 Table 6), so every step is optional.
Read only. RCN-217 5.6 has the decoder queue a command once per sequence
number and the station resend the last command with the same sequence
number when no reply comes, so a single send is not the whole test. The
first step's result can depend on the decoder's earlier XPOM traffic: to
see its behaviour from power-up, switch the track off and on before the
run.

**xpom-read-01** XPOM read CV1 to CV4, SS = 0, first send: reply ID 8
(The first XPOM command of the run. {DG} matches the datagrams around it
whole, so the ID is not found inside another datagram.)

- sends `$A E4 00 00 00`; window 10; optional
- expects ch2 `{DG}*{SYM:8,*}{CODE}{4}{DG}*`
- RCN-214 4: XPOM read, KK = 01, 24-bit CV address
- RCN-217 5.6.1: 36-bit reply, ID 8 for SS = 00, four CV values

**xpom-read-02** XPOM read CV1 to CV4, SS = 0, resent: reply ID 8 (The
resend the standard asks of the station when no reply came. RCN-217 5.6
also says the reply datagram completes the operation and releases its
queue entry, which reads as: after a reply to the first send, the same
command again is queued anew and should be answered too. After no reply,
an answer here shows the decoder took the resend. {DG} matches the
datagrams around it whole, so the ID is not found inside another
datagram. (U-33))

- sends `$A E4 00 00 00`; window 10; optional
- expects ch2 `{DG}*{SYM:8,*}{CODE}{4}{DG}*`
- RCN-217 5.6: four-command queue; a repeat with the same SS is queued
  once

**xpom-read-03** XPOM read CV5 to CV8, SS = 1: reply ID 9 ({DG} matches
the datagrams around it whole, so the ID is not found inside another
datagram.)

- sends `$A E5 00 00 04`; window 10; optional
- expects ch2 `{DG}*{SYM:9,*}{CODE}{4}{DG}*`
- RCN-217 5.6: ID 9 for SS = 01

**xpom-read-04** XPOM read CV1 to CV4, SS = 2: reply ID 10 ({DG} matches
the datagrams around it whole, so the ID is not found inside another
datagram.)

- sends `$A E6 00 00 00`; window 10; optional
- expects ch2 `{DG}*{SYM:10,*}{CODE}{4}{DG}*`
- RCN-217 5.6: ID 10 for SS = 10

**xpom-read-05** XPOM read CV5 to CV8, SS = 3: reply ID 11 ({DG} matches
the datagrams around it whole, so the ID is not found inside another
datagram.)

- sends `$A E7 00 00 04`; window 10; optional
- expects ch2 `{DG}*{SYM:11,*}{CODE}{4}{DG}*`
- RCN-217 5.6: ID 11 for SS = 11

**xpom-read-06** XPOM read CV5 to CV8, SS = 0 again: reply ID 8 (SS
wraps back to 0 with a different CV range, so it is a new command, not a
repeat. {DG} matches the datagrams around it whole, so the ID is not
found inside another datagram.)

- sends `$A E4 00 00 04`; window 10; optional
- expects ch2 `{DG}*{SYM:8,*}{CODE}{4}{DG}*`
- RCN-217 5.6: ID 8 for SS = 00

### `xpom-write-benign`

*light, firm; for vehicle decoders.* XPOM byte write and bit write on
the benign CV, each answered with the four CV values after the write;
one copy of an XPOM write changes nothing. The original is read by POM
first and always written back.

Assumes: The decoder profile's benign_cv must accept any value from 0 to
255 and its value must change nothing the decoder does, and it must lie
in CVs 1 to 1024 so that $BX, its 24-bit XPOM address, is on a page CV31
= 0. XPOM is optional, so the XPOM steps are optional and a decoder
without it shows ABSENT; the single-copy check reads back by POM, which
every decoder answers, so it holds for both. The values written are
0x55, then bit 0 cleared, then 0xA5 as the single copy; if the CV
already holds 0xA5 that check proves nothing. The original is always
written back, by XPOM and then by POM.

**xpom-write-benign-01** read the benign CV by POM: its original value

- sends `$A $BRD 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:V`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**xpom-write-benign-02** read the benign CV again: the same value

- sends `$A $BRD 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:V`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**xpom-write-benign-03** XPOM byte write 0x55, sequence 0: ID 8 with
0x55 and the next three CVs

- sends `$A EC $BX 55` x2; window 10; optional
- expects ch2 `{DG}*{SYM:8,55}{CODE}{4}{DG}*`
- RCN-217 5.6.2: XPOM write answered with the four values after the
  write, ID by sequence number, perhaps later
- RCN-214 4: KK = 11 writes the selected CV and up to three following
  ones; the four values are reported by RailCom

**xpom-write-benign-04** XPOM read, sequence 1: ID 9 with 0x55

- sends `$A E5 $BX`; window 10; optional
- expects ch2 `{DG}*{SYM:9,55}{CODE}{4}{DG}*`
- RCN-217 5.6.1: an XPOM read is answered with the four CV values in the
  datagram ID of its sequence number

**xpom-write-benign-05** XPOM bit write, clear bit 0, sequence 0: ID 8
with 0x54

- sends `$A E8 $BX F0` x2; window 10; optional
- expects ch2 `{DG}*{SYM:8,54}{CODE}{4}{DG}*`
- RCN-217 5.6.3: an XPOM bit write is answered like a byte write, with
  the four CV values after the write
- RCN-214 4: KK = 10: the fifth byte is 1111-DBBB, D the bit value, BBB
  the bit

**xpom-write-benign-06** XPOM read, sequence 1: ID 9 with 0x54

- sends `$A E5 $BX`; window 10; optional
- expects ch2 `{DG}*{SYM:9,54}{CODE}{4}{DG}*`
- RCN-217 5.6.1: an XPOM read is answered with the four CV values in the
  datagram ID of its sequence number

**xpom-write-benign-07** one copy of XPOM byte write 0xA5, sequence 1:
not answered with 0xA5 (Advisory: no reply is defined for a single copy
that is not acted on; silence, ACK or a later datagram for an earlier
command all pass. ID 9 with 0xA5 would show the copy was written. The
POM read in the next step is the proof. Sequence 1, so that the restore
write below, sequence 0, cannot be taken for a repeat of this copy
(U-33).)

- sends `$A ED $BX A5`; window 5; advisory
- expects ch2 `(?:(?!{SYM:9,A5}){DG})*`, in every cutout of the window
- RCN-214 4: the decoder may accept an XPOM write only when it was sent
  twice back to back
- RCN-217 5.6: the reply to an XPOM write comes only after the write
  itself

**xpom-write-benign-08** read back by POM: not 0xA5 (Holds for a decoder
without XPOM too: it still holds the original, which is not 0xA5.)

- sends `$A $BRD 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,!A5}{DG}*`
- RCN-214 4: the decoder may accept an XPOM write only when it was sent
  twice back to back
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**xpom-write-benign-09** XPOM write the original value back: ID 8 with
it

- sends `$A EC $BX $V` x2; window 10; optional, always
- expects ch2 `{DG}*{SYM:8,$V}{CODE}{4}{DG}*`
- RCN-217 5.6.2: an XPOM byte write is answered with the four CV values
  as after the write

**xpom-write-benign-10** POM write the original value back: answered
with it

- sends `$A $BWR $V` x2; window 10; mandatory, always
- expects ch2 `{DG}*{SYM:0,$V}{DG}*`
- RCN-217 5.1.2: a POM write is answered with the value after the write,
  and only with the new value

**xpom-write-benign-11** read back by POM: the original value

- sends `$A $BRD 00`; window 10; mandatory, always
- expects ch2 `{DG}*{SYM:0,$V}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

## rcn-217/dyn

### `dyn-variables`

*full, firm, slow; for vehicle decoders.* Which DYN variables the
decoder sends, one step for each live value: speed, load, temperature,
track voltage, containers, reception statistics and direction.

Assumes: The runner keeps sending speed packets to the decoder's
address, each with an idle packet before it, so that the 5000 cutouts
come within the runner's timeout; a variable not seen takes about two
minutes.

**dyn-variables-01** DYN real speed, DV 0 or 1 (Each step watches up to
5000 cutouts to the decoder's address for one variable, because one
decoder sent track voltage only 1 to 3 times in about 1,560 cutouts. DYN
is optional (RCN-217 Table 6) and the decoder chooses which variables it
sends and when (5.5), so a variable not seen is ABSENT, no fault; and
5000 cutouts without it are still only evidence, not proof, that the
decoder never sends it.)

- sends `$A $SPD`; window 5000; optional
- expects ch2 `{DG}*(?:{DYN:0}|{DYN:1}){DG}*`
- RCN-217 5.5, Table 13: DYN: real speed, DV 0 or 1
- RCN-217 5.5: a decoder chooses which variables it sends, and when

**dyn-variables-02** DYN load or normalised speed, DV 2

- sends `$A $SPD`; window 5000; optional
- expects ch2 `{DG}*(?:{DYN:2}){DG}*`
- RCN-217 5.5, Table 13: DYN: load or normalised speed, DV 2
- RCN-217 5.5: a decoder chooses which variables it sends, and when

**dyn-variables-03** DYN temperature, DV 26

- sends `$A $SPD`; window 5000; optional
- expects ch2 `{DG}*(?:{DYN:26}){DG}*`
- RCN-217 5.5, Table 13: DYN: temperature, DV 26
- RCN-217 5.5: a decoder chooses which variables it sends, and when

**dyn-variables-04** DYN track voltage, DV 46

- sends `$A $SPD`; window 5000; optional
- expects ch2 `{DG}*(?:{DYN:46}){DG}*`
- RCN-217 5.5, Table 13: DYN: track voltage, DV 46
- RCN-217 5.5: a decoder chooses which variables it sends, and when

**dyn-variables-05** DYN container contents, DV 8 to 19

- sends `$A $SPD`; window 5000; optional
- expects the pattern below (ch2)
- RCN-217 5.5, Table 13: DYN: container contents, DV 8 to 19
- RCN-217 5.5: a decoder chooses which variables it sends, and when

  ```text
  {DG}*(?:{DYN:8}|{DYN:9}|{DYN:10}|{DYN:11}|{DYN:12}|{DYN:13}|{DYN:14}|{DYN:15}|{DYN:16}|{DYN:17}|{DYN:18}|{DYN:19}){DG}*
  ```

**dyn-variables-06** DYN reception statistics, DV 7

- sends `$A $SPD`; window 5000; optional
- expects ch2 `{DG}*(?:{DYN:7}){DG}*`
- RCN-217 5.5, Table 13: DYN: reception statistics, DV 7
- RCN-217 5.5: a decoder chooses which variables it sends, and when

**dyn-variables-07** DYN direction state, DV 27

- sends `$A $SPD`; window 5000; optional
- expects ch2 `{DG}*(?:{DYN:27}){DG}*`
- RCN-217 5.5, Table 13: DYN: direction state, DV 27
- RCN-217 5.5: a decoder chooses which variables it sends, and when

### `dyn-variables-lite`

*triage, firm; for vehicle decoders.* Which DYN variables the decoder
sends, one step for each live value: speed, load, temperature, track
voltage, containers, reception statistics and direction. The triage
sibling of dyn-variables: a 1,000-cutout window per variable, so a
variable not seen here is weak evidence only.

Assumes: The runner keeps sending speed packets to the decoder's
address, each with an idle packet before it, so that the 1,000 cutouts
come within the runner's timeout; a variable not seen takes about 25 s.
A run below the full layer reports the live-value columns as tbd, not
no, for this reason.

**dyn-variables-lite-01** DYN real speed, DV 0 or 1 (Each step watches
up to 1,000 cutouts to the decoder's address for one variable. DYN is
optional (RCN-217 Table 6) and the decoder chooses which variables it
sends and when (5.5), so a variable not seen is ABSENT, no fault; one
decoder sent track voltage about once in 580 cutouts, so 1,000 without
it is weak evidence, and dyn-variables watches 5,000.)

- sends `$A $SPD`; window 1000; optional
- expects ch2 `{DG}*(?:{DYN:0}|{DYN:1}){DG}*`
- RCN-217 5.5, Table 13: DYN: real speed, DV 0 or 1
- RCN-217 5.5: a decoder chooses which variables it sends, and when

**dyn-variables-lite-02** DYN load or normalised speed, DV 2

- sends `$A $SPD`; window 1000; optional
- expects ch2 `{DG}*(?:{DYN:2}){DG}*`
- RCN-217 5.5, Table 13: DYN: load or normalised speed, DV 2
- RCN-217 5.5: a decoder chooses which variables it sends, and when

**dyn-variables-lite-03** DYN temperature, DV 26

- sends `$A $SPD`; window 1000; optional
- expects ch2 `{DG}*(?:{DYN:26}){DG}*`
- RCN-217 5.5, Table 13: DYN: temperature, DV 26
- RCN-217 5.5: a decoder chooses which variables it sends, and when

**dyn-variables-lite-04** DYN track voltage, DV 46

- sends `$A $SPD`; window 1000; optional
- expects ch2 `{DG}*(?:{DYN:46}){DG}*`
- RCN-217 5.5, Table 13: DYN: track voltage, DV 46
- RCN-217 5.5: a decoder chooses which variables it sends, and when

**dyn-variables-lite-05** DYN container contents, DV 8 to 19

- sends `$A $SPD`; window 1000; optional
- expects the pattern below (ch2)
- RCN-217 5.5, Table 13: DYN: container contents, DV 8 to 19
- RCN-217 5.5: a decoder chooses which variables it sends, and when

  ```text
  {DG}*(?:{DYN:8}|{DYN:9}|{DYN:10}|{DYN:11}|{DYN:12}|{DYN:13}|{DYN:14}|{DYN:15}|{DYN:16}|{DYN:17}|{DYN:18}|{DYN:19}){DG}*
  ```

**dyn-variables-lite-06** DYN reception statistics, DV 7

- sends `$A $SPD`; window 1000; optional
- expects ch2 `{DG}*(?:{DYN:7}){DG}*`
- RCN-217 5.5, Table 13: DYN: reception statistics, DV 7
- RCN-217 5.5: a decoder chooses which variables it sends, and when

**dyn-variables-lite-07** DYN direction state, DV 27

- sends `$A $SPD`; window 1000; optional
- expects ch2 `{DG}*(?:{DYN:27}){DG}*`
- RCN-217 5.5, Table 13: DYN: direction state, DV 27
- RCN-217 5.5: a decoder chooses which variables it sends, and when

## rcn-217/cv-auto

### `cv-auto-stream`

*light, firm; for vehicle decoders.* CV-Auto: after XF3 on, a decoder
that offers it sends its CVs one per cutout as 36-bit datagrams carrying
the 24-bit CV address and the value; XF3 off is answered and ends the
scenario.

Assumes: CV-Auto is optional; ID13 capability bit 16 says whether it is
offered. The decoder must be addressed again and again so that it has
channel 2 to send in; the runner's speed packets, which fill each
window, do that. XF3 off is always sent at the end. RCN-217 Table 6
gives CV-Auto ID 12 and the 5.7 box draws it with ID 4 (U-02); both are
accepted in the stream step and the vectors show which came. Whether the
stream stops after XF3 off is tentative-cvauto-after-off (U-14).

**cv-auto-stream-01** XF3 on: answered in channel 2 (Sent as RCN-212
2.3.5 codes on, bit 7 of the second byte set; 5.7 prints on and off the
same (U-01).)

- sends `$A DD 83` x2; window 2; optional
- expects ch2 `{DG}+`
- RCN-217 5.7: XF3 on starts the transfer of all CVs; answered with ACK
  or any spontaneous reply
- RCN-217 4.3.1: Table 10: XF3 = output of all CVs with CV-Auto ID 12

**cv-auto-stream-02** CV-Auto datagrams follow: ID 12 (or ID 4) with a
24-bit CV address and the value (A decoder without CV-Auto sends none:
ABSENT. The first byte after the identifier is the CV31 part of the
address, which {SYM:12,*} leaves open.)

- sends nothing; watches the cutouts that follow; window 20; optional
- expects ch2 `{DG}*(?:{SYM:12,*}|{SYM:4,*}){CODE}{4}{DG}*`
- RCN-217 5.7: CV-Auto: CVs sent whenever addressed, each with full CV
  address and value
- RCN-217 3.1: Table 6: ID 12 app:CV-auto, 36 bits

**cv-auto-stream-03** XF3 off: answered in channel 2

- sends `$A DD 03` x2; window 2; optional, always
- expects ch2 `{DG}+`
- RCN-217 5.7: XF3 off stops the transfer; answered with ACK or any
  spontaneous reply, but no more CV-Auto

### `cvauto-after-off`

*light, tentative; for vehicle decoders.* U-14: whether a decoder with
CV-Auto stops sending its CVs after XF3 off, as RCN-217 5.7 says it is
to, or may go on, as the same clause also allows.

Assumes: CV-Auto is optional; the stream step shows whether the decoder
offers it, and the watch after XF3 off needs that step to have passed.
The decoder must be addressed again and again so that it has channel 2
to send in; the runner's speed packets, which fill each window, do that.
XF3 off is always sent. Readings for U-14: A, the stream stops after XF3
off; B, CV-Auto datagrams may still come.

**cvauto-after-off-01** XF3 on: answered in channel 2 (Sent as RCN-212
2.3.5 codes on, bit 7 of the second byte set (tentative-xf3-encoding,
U-01).)

- sends `$A DD 83` x2; window 2; optional
- expects ch2 `{DG}+`
- RCN-217 5.7: XF3 on starts the transfer of all CVs; answered with ACK
  or any spontaneous reply
- RCN-217 4.3.1: Table 10: XF3 = output of all CVs with CV-Auto ID 12

**cvauto-after-off-02** CV-Auto datagrams follow: the decoder offers CV-
Auto (A decoder without CV-Auto sends none: ABSENT, and the watch after
XF3 off then shows nothing about U-14.)

- sends nothing; watches the cutouts that follow; window 20; optional
- expects ch2 `{DG}*(?:{SYM:12,*}|{SYM:4,*}){CODE}{4}{DG}*`
- RCN-217 5.7: CV-Auto: CVs sent whenever addressed, each with full CV
  address and value
- RCN-217 3.1: Table 6: ID 12 app:CV-auto, 36 bits

**cvauto-after-off-03** XF3 off: answered in channel 2

- sends `$A DD 03` x2; window 2; optional, always
- expects ch2 `{DG}+`
- RCN-217 5.7: XF3 off stops the transfer; answered with ACK or any
  spontaneous reply, but no more CV-Auto

**cvauto-after-off-04** after XF3 off: no CV-Auto datagram in the next
twenty cutouts (Advisory (U-14): 5.7 says the decoder is to stop
("einzustellen") and in the same clause that it may send CVs at any time
("kann jederzeit CVs senden"), so a CV-Auto datagram after XF3 off is
not plainly forbidden. Not run unless the stream step saw CV-Auto, so a
decoder without it gives no reading.)

- sends nothing; watches the cutouts that follow; window 20; advisory,
  needs `CV-Auto datagrams follow: the decoder offers CV-Auto`, reading
  U-14
- expects ch2 `(?:(?!{SYM:12,*}|{SYM:4,*}){DG})*`, in every cutout of
  the window
- RCN-217 5.7: after XF3 off the decoder is to stop sending its CVs

### `cvauto-id`

*light, tentative; for vehicle decoders.* Tentative, U-02: which
identifier CV-Auto uses. RCN-217 Table 6 gives CV-Auto as ID 12 and ID 4
as reserved; the figure in 5.7 draws the reply with ID 4. Reading A: ID
12. Reading B: ID 4.

Assumes: XF3 on as RCN-212 encodes it, then two watches of twenty
cutouts, one for each identifier, then XF3 off in any case. Nothing is
written. An ID 4 after a vehicle packet is also an invariant finding
(R217-20, Table 6 identifiers only), which is the observation, not a
fault of the scenario. A decoder without CV-Auto gives no reading.

**cvauto-id-01** XF3 on: answered

- sends `$A DD 83` x2; window 2; optional
- expects ch2 `{DG}+`
- RCN-217 5.7: XF3 on: answered with ACK or any spontaneous datagram

**cvauto-id-02** the next twenty cutouts: a 36-bit ID 12 datagram

- sends nothing; watches the cutouts that follow; window 20; optional,
  reading U-02
- expects ch2 `{DG}*{SYM:12,*}{CODE}{4}{DG}*`
- RCN-217 Table 6: ID 12 CV-Auto, 36 bits

**cvauto-id-03** the next twenty cutouts: a 36-bit ID 4 datagram

- sends nothing; watches the cutouts that follow; window 20; optional,
  reading U-02
- expects ch2 `{DG}*{SYM:4,*}{CODE}{4}{DG}*`
- RCN-217 5.7: the CV-Auto reply is drawn as 0100 (ID 4) followed by the
  CV address and value

**cvauto-id-04** XF3 off: answered

- sends `$A DD 03` x2; window 2; optional, always
- expects ch2 `{DG}+`
- RCN-217 5.7: XF3 off stops the sending of CVs

### `xf3-cv-auto`

*triage, firm; for vehicle decoders.* XF3 on starts CV-Auto and XF3 off
stops it; each is answered in channel 2.

Assumes: CV-Auto is optional; ID13 capability bit 16 says whether it is
offered. XF3 off is always sent at the end.

**xf3-cv-auto-01** XF3 on: answered in channel 2 (RCN-217 5.7 prints XF3
on and off with the same byte (U-01); this step sends on as RCN-212
codes it, with bit 7 of the second byte set.)

- sends `$A DD 83` x2; window 2; optional
- expects ch2 `{DG}+`
- RCN-217 5.7: XF3 on is answered with ACK or any spontaneous datagram
- RCN-217 4.3.1: the binary state short form, D = 1 for on

**xf3-cv-auto-02** XF3 off: answered in channel 2

- sends `$A DD 03` x2; window 2; optional, always
- expects ch2 `{DG}+`
- RCN-217 5.7: XF3 off is answered with ACK or any spontaneous datagram,
  no more CV-Auto

### `xf3-encoding`

*light, tentative; for vehicle decoders.* Tentative, U-01: which packet
starts CV-Auto. RCN-217 5.7 prints XF3 on and XF3 off both as 1101-1101
0000-0011; by RCN-212 2.3.5 the state bit is bit 7 of the second byte,
so on is 1101-1101 1000-0011. Reading A: on is DD 83 as RCN-212 says.
Reading B: DD 03 as printed starts the stream.

Assumes: Sends DD 03 first and watches twenty cutouts for ID 12, then DD
83 and watches again, then DD 03 in any case to leave the stream off
under reading A. Under reading B there is no distinct off packet, so the
last step may start the stream again; cv-auto-stream, run later, sends
DD 03 too. Nothing is written. A decoder without CV-Auto gives no
reading.

**xf3-encoding-01** DD 03, XF3 as printed: answered

- sends `$A DD 03` x2; window 2; optional
- expects ch2 `{DG}+`
- RCN-217 5.7: XF3 on printed as 1101-1101 0000-0011; answered with ACK
  or any spontaneous datagram

**xf3-encoding-02** the next twenty cutouts: a CV-Auto datagram after DD
03 (Looks for ID 12 only. A decoder that sends CV-Auto on ID 4, as the
5.7 figure draws it (U-02), gives no reading here.)

- sends nothing; watches the cutouts that follow; window 20; optional,
  reading U-01
- expects ch2 `{DG}*{SYM:12,*}{CODE}{4}{DG}*`
- RCN-217 5.7: after XF3 on the decoder sends all its CVs, one per
  cutout, when addressed

**xf3-encoding-03** DD 83, XF3 on by RCN-212: answered

- sends `$A DD 83` x2; window 2; optional
- expects ch2 `{DG}+`
- RCN-212 2.3.5: binary state control short form: 1101-1101 DLLL-LLLL, D
  the state

**xf3-encoding-04** the next twenty cutouts: a CV-Auto datagram after DD
83 (Looks for ID 12 only. A decoder that sends CV-Auto on ID 4, as the
5.7 figure draws it (U-02), gives no reading here.)

- sends nothing; watches the cutouts that follow; window 20; optional,
  reading U-01
- expects ch2 `{DG}*{SYM:12,*}{CODE}{4}{DG}*`
- RCN-217 5.7: after XF3 on the decoder sends all its CVs, one per
  cutout, when addressed

**xf3-encoding-05** DD 03, XF3 off by RCN-212: answered

- sends `$A DD 03` x2; window 2; optional, always
- expects ch2 `{DG}+`
- RCN-217 5.7: XF3 off stops the sending of CVs

## rcn-217/location

### `xf1-location`

*triage, firm; for vehicle decoders.* XF1 off, the request for location:
an 18-bit ID 3 in channel 2 from a decoder that offers it.

Assumes: Location by the decoder is optional (RCN-217 Table 6); ID13
capability bit 10 says whether it is offered.

**xf1-location-01** XF1 off: ID 3 location in channel 2 (A 12-bit ID 3
here is an older form the invariant checker reports as a datagram cut
short.)

- sends `$A DD 01` x2; window 4; optional
- expects ch2 `{DG}*{SYM:3,*}{CODE}{DG}*`
- RCN-217 5.3.1: XF1 off is answered with ID 3 and the location, 18 bits
- RCN-217 Table 6: ID 3 in channel 2 is 18 bits

## rcn-217/accessory

### `basic-accessory`

*triage, firm; for accessory decoders.* A basic accessory command to
decoder address 1, output pair 0: the decoder must acknowledge in
channel 2, with STAT1 or an ACK.

Assumes: Needs a RailCom accessory decoder at decoder address 1. With
none on the track the result is NO_REPLY, which says nothing about any
decoder.

**basic-accessory-01** activate output 1 of pair 0: channel 2
acknowledged

- sends `81 F9` x2; window 2; mandatory
- expects ch2 `{DG}+`
- RCN-213 2.1: basic accessory packet 10AA-AAAA 1AAA-DAAR
- RCN-217 3.2: the addressed decoder must always acknowledge in channel
  2

**basic-accessory-02** acknowledgement is STAT1 (Advisory: Table 7 marks
STAT1 mandatory, which is defined under the table as full
implementation, and 6.3 says the status can be sent back as the
acknowledgement ("kann"), not that it must be.)

- sends `81 F9` x2; window 2; advisory
- expects ch2 `{DG}*{SYM:4,*}{DG}*`
- RCN-217 6.3: STAT1 may be returned as the acknowledgement; ACK can
  then be omitted

**basic-accessory-03** deactivate output 1 of pair 0

- sends `81 F1` x2; window 2; mandatory
- expects ch2 `{DG}+`
- RCN-217 3.2: the addressed decoder must always acknowledge in channel
  2

## rcn-218/logon

### `dcca-ack-code`

*light, tentative; for vehicle decoders.* Tentative, U-08: which byte
the eight ACKs of a DCC-A confirmation use. RCN-218 1.5 defines ACK as
0x0F; RCN-217 Table 2 allows 0x0F and 0xF0. Reading A: all eight are
0x0F. Reading B: 0xF0 is among them.

Assumes: CV28 bit 7 (automatic logon) set. The scenario starts with a
LOGON_ENABLE on a fresh station and session ID. The confirmation is
drawn by SELECT ReadBlock of data space 0, which a decoder should offer
(RCN-218 5, "sollten"; a decoder with no data spaces may leave GET_DATA
out, 3.4); the SELECT is sent twice, once per reading, and no GET_DATA
follows, so no data is read. Whether the closing LOGON_ASSIGN ends the
selection is not stated (U-29). A decoder that answers the SELECT with
NACKs, or at once with data as 3.3 allows older decoders, gives no
reading.

**dcca-ack-code-01** LOGON_ENABLE NOW: ID15

- sends `FE FF $ZID $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW: every decoder not logged on answers
  with its unique ID

**dcca-ack-code-02** SELECT ReadBlock space 0: eight ACKs, all 0x0F

- sends `FE D$MH $ML $UID FE 00 $CRC`; window 1; optional, reading U-08
- expects both channels `(?:0F){8}`
- RCN-218 3.3: a SELECT other than Read ShortInfo is confirmed with
  eight ACKs
- RCN-218 1.5: ACK: 0x0F

**dcca-ack-code-03** SELECT ReadBlock space 0 again: eight ACKs with
0xF0 among them

- sends `FE D$MH $ML $UID FE 00 $CRC`; window 1; optional, reading U-08
- expects both channels `(?=(?:..)*F0)(?:0F|F0){8}`
- RCN-217 Table 2: ACK is 0x0F or 0xF0

**dcca-ack-code-04** LOGON_ASSIGN temporary to the run address: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory, always
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

### `dcca-bad-crc`

*light, firm; for vehicle decoders.* A SELECT Read ShortInfo with a
wrong CRC is discarded and the same packet with the right CRC is
answered; a LOGON_ASSIGN with a wrong CRC is discarded and does not move
the decoder to the address it names.

Assumes: CV28 bit 7 (automatic logon) set. The scenario starts with a
LOGON_ENABLE on a fresh station and session ID, which RCN-218 7.1 says
forces a fresh logon whatever the decoder's stored state. The decoder
profile's long_address must be a long address no decoder on the track
uses: the bad-CRC assign names it, so that a decoder which takes the
packet anyway is seen to answer there.

**dcca-bad-crc-01** LOGON_ENABLE NOW: ID15

- sends `FE FF $ZID $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW: every decoder not logged on answers
  with its unique ID
- RCN-218 4.1: ID15: 4-bit ID, 12-bit maker code, 32-bit unique ID

**dcca-bad-crc-02** SELECT Read ShortInfo with a wrong CRC: discarded,
no reply

- sends `FE D$MH $ML $UID FF $CRCX`; window 1; mandatory
- expects silent, in every cutout of the window
- RCN-218 1.4 a: a packet whose CRC is wrong is discarded

**dcca-bad-crc-03** the same SELECT with the right CRC: ShortInfo (The
channel 1 pattern takes bit 7 of byte 0 only: bit 6 is reserved and is
read two ways (U-11), which the advisory invariant on that bit reports.
This pattern does not check the CRC in byte 5.)

- sends `FE D$MH $ML $UID FF $CRC`; window 1; mandatory
- expects the pattern below (ch1)
- RCN-218 3.3.1: the decoder answers in the following cutout with
  ShortInfo

  ```text
  {SYM:8,*}|{SYM:9,*}|{SYM:10,*}|{SYM:11,*}|{SYM:12,*}|{SYM:13,*}|{SYM:14,*}|{SYM:15,*}
  ```

**dcca-bad-crc-04** LOGON_ASSIGN to the long address with a wrong CRC:
discarded, no reply

- sends `FE E$MH $ML $UID $LAT $CRCX`; window 1; mandatory
- expects silent, in every cutout of the window
- RCN-218 1.4 a: a packet whose CRC is wrong is discarded

**dcca-bad-crc-05** speed packet to the long address after the bad
assign: channel 2 silent

- sends `$L $SPD` x2; window 2; mandatory, needs `LOGON_ASSIGN to the
  long address with a wrong CRC: discarded, no reply`
- expects silent, in every cutout of the window
- RCN-218 1.4 a: a discarded packet has no effect
- RCN-217 3: only the addressed decoder uses channel 2

**dcca-bad-crc-06** LOGON_ASSIGN temporary to the run address: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN
- RCN-218 4.2: ID13 decoder state

### `dcca-foreign-uid`

*light, firm; for vehicle decoders.* SELECT and LOGON_ASSIGN with
another decoder's unique ID: no reply, and no move.

Assumes: CV28 bit 7 (automatic logon) set. The scenario starts with a
LOGON_ENABLE on a fresh station and session ID, which RCN-218 7.1 says
forces a fresh logon whatever the decoder's stored state. The foreign
unique ID is ours with every bit inverted; the profile's long_address
must be free.

**dcca-foreign-uid-01** LOGON_ENABLE NOW: ID15

- sends `FE FF $ZID $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW: every decoder not logged on answers
  with its unique ID

**dcca-foreign-uid-02** SELECT Read ShortInfo to a foreign unique ID: no
reply

- sends `FE D$MH $ML $UIDX FF $CRC`; window 1; mandatory
- expects silent, in every cutout of the window
- RCN-218 3.1: SELECT is evaluated only by the decoder whose unique ID
  it names

**dcca-foreign-uid-03** LOGON_ASSIGN of the long address to a foreign
unique ID: no reply

- sends `FE E$MH $ML $UIDX $LAT $CRC`; window 1; mandatory
- expects silent, in every cutout of the window
- RCN-218 3.1: LOGON_ASSIGN is evaluated only by the decoder whose
  unique ID it names

**dcca-foreign-uid-04** speed packet to the long address: channel 2
silent

- sends `$L $SPD` x2; window 2; mandatory
- expects silent, in every cutout of the window
- RCN-217 3: only the addressed decoder may send in channel 2

**dcca-foreign-uid-05** LOGON_ASSIGN temporary to the run address: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN
- RCN-218 4.2: ID13 decoder state

### `dcca-logon-enable`

*triage, firm; for vehicle decoders.* LOGON_ENABLE address groups and
the ID15 reply: a vehicle decoder ignores the accessory group and
answers NOW with its unique ID.

Assumes: CV28 bit 7 (automatic logon) set. The scenario starts with
LOGON_ENABLE NOW on a fresh session ID, more than 1 above any the runner
used before, which RCN-218 7.1 says forces a fresh logon whatever the
decoder's stored state.

**dcca-logon-enable-01** LOGON_ENABLE ACC: vehicle decoder silent

- sends `FE FE $ZID $S` x2; window 2; mandatory
- expects silent, in every cutout of the window
- RCN-218 3.2: GG = 10 ACC: only accessory decoders may respond

**dcca-logon-enable-02** LOGON_ENABLE NOW: ID15

- sends `FE FF $ZID $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW: every decoder not logged on answers
  with its unique ID
- RCN-218 4.1: ID15: 4-bit ID, 12-bit maker code, 32-bit unique ID

**dcca-logon-enable-03** LOGON_ASSIGN, so the decoder is not left
unconfirmed: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN
- RCN-218 4.2: ID13 decoder state

### `dcca-logon-enable-all`

*light, firm; for vehicle decoders.* LOGON_ENABLE ALL draws an ID15
within the backoff a decoder may first apply.

Assumes: CV28 bit 7 (automatic logon) set. The scenario starts with
LOGON_ENABLE ALL on a fresh station and session ID, which RCN-218 7.1
says forces a fresh logon whatever the decoder's stored state.

**dcca-logon-enable-all-01** LOGON_ENABLE ALL, ten times: ID15 to one of
them (Up to seven packets may be skipped for the backoff, so ten leave
room.)

- sends `FE FC $ZID $S` x10; window 10; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: ALL: every decoder may answer, subject to backoff
- RCN-218 7.2: backoff: the first count is drawn from 0 to 7

**dcca-logon-enable-all-02** LOGON_ASSIGN temporary to the run address:
ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN
- RCN-218 4.2: ID13 decoder state

### `dcca-logon-enable-loco`

*light, firm; for vehicle decoders.* LOGON_ENABLE LOCO draws an ID15
from a vehicle decoder that is not logged on, within the backoff it may
first apply.

Assumes: CV28 bit 7 (automatic logon) set. The scenario starts with
LOGON_ENABLE LOCO on a fresh station and session ID, which RCN-218 7.1
says forces a fresh logon whatever the decoder's stored state.

**dcca-logon-enable-loco-01** LOGON_ENABLE LOCO, ten times: ID15 to one
of them (A decoder may skip up to seven LOGON_ENABLE packets for its
backoff before answering, so ten leave room; NOW is the only group that
ignores backoff.)

- sends `FE FD $ZID $S` x10; window 10; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOCO: only vehicle decoders may answer
- RCN-218 7.2: backoff: the first count is drawn from 0 to 7

**dcca-logon-enable-loco-02** LOGON_ASSIGN temporary to the run address:
ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN
- RCN-218 4.2: ID13 decoder state

### `dcca-reserved-commands`

*light, firm; for vehicle decoders.* Reserved DCC-A command bytes draw
no reply, and leave the decoder able to be assigned.

Assumes: CV28 bit 7 (automatic logon) set. The scenario starts with
LOGON_ENABLE NOW on a fresh station and session ID, which RCN-218 7.1
says forces a fresh logon whatever the decoder's stored state. The
reserved commands are sent two bytes long, as their length is not
defined.

**dcca-reserved-commands-01** LOGON_ENABLE NOW: ID15

- sends `FE FF $ZID $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW: every decoder not logged on answers
  with its unique ID
- RCN-218 4.1: ID15: 4-bit ID, 12-bit maker code, 32-bit unique ID

**dcca-reserved-commands-02** reserved command 0000-0100: no reply

- sends `FE 04`; window 1; mandatory
- expects silent, in every cutout of the window
- RCN-218 3.1: reserved command bytes draw no RailCom reply

**dcca-reserved-commands-03** reserved command 0001-0000: no reply

- sends `FE 10`; window 1; mandatory
- expects silent, in every cutout of the window
- RCN-218 3.1: reserved command bytes draw no RailCom reply

**dcca-reserved-commands-04** reserved command 1011-1111: no reply

- sends `FE BF`; window 1; mandatory
- expects silent, in every cutout of the window
- RCN-218 3.1: reserved command bytes draw no RailCom reply

**dcca-reserved-commands-05** command byte 1100-0000, reserved for the
update protocol: no reply (Sent two bytes long like the other reserved
commands; a decoder in firmware-update mode is outside this scenario.)

- sends `FE C0`; window 1; mandatory
- expects silent, in every cutout of the window
- RCN-218 3.1: 1100-HHHH is reserved for the update protocol and draws
  no RailCom reply

**dcca-reserved-commands-06** reserved command 1111-0000, twelve times:
no reply (The table gives no reply column entry for 1111-0000 to
1111-1011 (a dash, where the other reserved rows say none), so silence
is expected but not required. Sent twelve times because a decoder that
takes the byte for LOGON_ENABLE answers only when its backoff allows
(RCN-218 7.2), which one packet would catch only by chance.)

- sends `FE F0` x12; window 12; advisory
- expects silent, in every cutout of the window
- RCN-218 3.1: reserved command bytes draw no RailCom reply

**dcca-reserved-commands-07** reserved command 1111-0100, twelve times:
no reply (The table gives no reply column entry for 1111-0000 to
1111-1011 (a dash, where the other reserved rows say none), so silence
is expected but not required. Sent twelve times because a decoder that
takes the byte for LOGON_ENABLE answers only when its backoff allows
(RCN-218 7.2), which one packet would catch only by chance.)

- sends `FE F4` x12; window 12; advisory
- expects silent, in every cutout of the window
- RCN-218 3.1: reserved command bytes draw no RailCom reply

**dcca-reserved-commands-08** reserved command 1111-1000, twelve times:
no reply (The table gives no reply column entry for 1111-0000 to
1111-1011 (a dash, where the other reserved rows say none), so silence
is expected but not required. Sent twelve times because a decoder that
takes the byte for LOGON_ENABLE answers only when its backoff allows
(RCN-218 7.2), which one packet would catch only by chance.)

- sends `FE F8` x12; window 12; advisory
- expects silent, in every cutout of the window
- RCN-218 3.1: reserved command bytes draw no RailCom reply

**dcca-reserved-commands-09** LOGON_ASSIGN after the reserved commands:
ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN
- RCN-218 4.2: ID13 decoder state

### `dcca-sequence-rules`

*light, firm; for vehicle decoders.* DCC-A transport commands out of
sequence draw nothing: GET_DATA with no SELECT before it, GET_DATA after
a Read ShortInfo, SET_DATA and SET_DATA_END with no WriteBlock, and a
SELECT with a reserved sub-command.

Assumes: CV28 bit 7 (automatic logon) set. The scenario starts with a
LOGON_ENABLE on a fresh station and session ID, which RCN-218 7.1 says
forces a fresh logon whatever the decoder's stored state. No SELECT
ReadBlock or WriteBlock is sent, so the decoder is never in a transfer.

**dcca-sequence-rules-01** LOGON_ENABLE NOW: ID15

- sends `FE FF $ZID $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW: every decoder not logged on answers
  with its unique ID

**dcca-sequence-rules-02** GET_DATA_START with no SELECT before it: no
reply (Advisory, U-29: rule 1 bounds a ReadBlock selection by other
track formats only. It does not say that another DCC command ends one,
so a selection left open by an earlier scenario may still stand.)

- sends `FE 00`; window 1; advisory
- expects silent, in every cutout of the window
- RCN-218 3.4: rule 1: the cutout after GET_DATA is used only after a
  SELECT ReadBlock with uninterrupted DCC since

**dcca-sequence-rules-03** GET_DATA_CONT with no SELECT before it: no
reply (Advisory, U-29: rule 1 bounds a ReadBlock selection by other
track formats only. It does not say that another DCC command ends one,
so a selection left open by an earlier scenario may still stand.)

- sends `FE 01`; window 1; advisory
- expects silent, in every cutout of the window
- RCN-218 3.4: rule 1: the cutout after GET_DATA is used only after a
  SELECT ReadBlock with uninterrupted DCC since

**dcca-sequence-rules-04** SELECT Read ShortInfo: ShortInfo (The channel
1 pattern takes bit 7 of byte 0 only: bit 6 is reserved and is read two
ways (U-11), which the advisory invariant on that bit reports. This
pattern does not check the CRC in byte 5.)

- sends `FE D$MH $ML $UID FF $CRC`; window 1; mandatory
- expects the pattern below (ch1)
- RCN-218 3.3.1: the decoder answers in the following cutout with
  ShortInfo; no GET_DATA phase follows

  ```text
  {SYM:8,*}|{SYM:9,*}|{SYM:10,*}|{SYM:11,*}|{SYM:12,*}|{SYM:13,*}|{SYM:14,*}|{SYM:15,*}
  ```

**dcca-sequence-rules-05** GET_DATA_START after the Read ShortInfo: no
reply

- sends `FE 00`; window 1; mandatory
- expects silent, in every cutout of the window
- RCN-218 3.3.1: after Read ShortInfo no GET_DATA phase follows
- RCN-218 3.4: rule 1: only after a SELECT with sub-command ReadBlock

**dcca-sequence-rules-06** SET_DATA with no WriteBlock before it: no
reply (Advisory: 3.3.3 fixes the order for the station but does not say
what a decoder answers to a SET_DATA outside a transfer; silence is the
consistent reading, eight ACKs the other. (U-35))

- sends `FE 02 00`; window 1; advisory
- expects silent, in every cutout of the window
- RCN-218 3.3.3: the order SELECT WriteBlock, SET_DATA, SET_DATA_END is
  always to be kept
- RCN-218 3.1: SET_DATA: evaluation and reply depend on the history

**dcca-sequence-rules-07** SET_DATA_END with no WriteBlock before it: no
reply (Advisory: 3.3.3 says any other or missing reply to SET_DATA_END
counts as "not yet finished" for the station, so a decoder may answer;
outside a transfer silence is the consistent reading. (U-35))

- sends `FE 03`; window 1; advisory
- expects silent, in every cutout of the window
- RCN-218 3.3.3: the order SELECT WriteBlock, SET_DATA, SET_DATA_END is
  always to be kept

**dcca-sequence-rules-08** SELECT with the reserved sub-command
1111-1101: no data (Advisory under U-10: no reply is stated for a
reserved sub-command. Silence, eight ACKs and eight NACKs all pass; a
data reply does not.)

- sends `FE D$MH $ML $UID FD $CRC`; window 1; advisory
- expects both channels `(?:{ACK}{8}|{NACK}{8})?`
- RCN-218 3.3: sub-command 1111-1101 reserved; SELECT other than Read
  ShortInfo is confirmed with eight ACKs

**dcca-sequence-rules-09** LOGON_ASSIGN temporary to the run address:
ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

## rcn-218/assign

### `dcca-address-sweep`

*full, firm, slow; for vehicle decoders.* Temporary assigns to every
short address 1 to 127 in turn: channel 1 carries each in ADR2, 127
different 4/8 code pairs; the first cutout after each assign is checked
for the old address (U-27).

Assumes: CV28 bit 7 (automatic logon) set. The scenario starts with a
LOGON_ENABLE on a fresh station and session ID, which RCN-218 7.1 says
forces a fresh logon whatever the decoder's stored state. No decoder may
use addresses 1 to 127 but the one under test; no CV is written, and the
last step assigns the run address back. Each repeated step cites its
clause once; the second clause of the first assign (RCN-218 4.2, the
ID13 content) and of the first speed packet (RCN-217 5.2, a DCC-A
address in channel 1 like a basic one) holds for every repeat. After
each assign, one packet with a window of 1 checks that ADR2 does not
still carry the previous address (advisory, U-27: no settling time is
stated, and ADR1 in that cutout cannot show it, since ADR1 is 0x00 for
every basic address, old or new; dcca-assign-boundaries makes the same
check on long addresses, where ADR1 differs); two more packets with a
window of 6 then require the new address (U-27: no clause says by which
packet the new address must show; one decoder sends the previous address
in its first ADR2 datagram after an assign, however late that datagram
comes, so six cutouts give three ADR2 datagrams), since ADR1 and ADR2
alternate and only packets to the new address count. The inserted checks
are steps 257 to 383, and step 384 ends the scenario with two packets to
the run address, so that a stale ADR2 is sent here and not in the next
scenario; step numbers are never reused. CV28 bits 0 and 1 set (both
channels on), bit 2 clear (no dynamic channel 1 use) and bit 3 clear (no
ID 3 in channel 1); the decoder profile must state cv28_bit2 and
cv28_bit3.

**dcca-address-sweep-01** LOGON_ENABLE NOW: ID15

- sends `FE FF $ZID $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW: every decoder not logged on answers
  with its unique ID

**dcca-address-sweep-02** LOGON_ASSIGN temporary to address 1: ID13

- sends `FE E$MH $ML $UID F8 01 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN
- RCN-218 4.2: ID13 decoder state

**dcca-address-sweep-257** first packet to address 1: ADR2 not the old
address (U-27: the standard gives no settling time after LOGON_ASSIGN.
ADR1 in this cutout shows nothing and passes; a DEVIATION means ADR2
still carried the previous address. One decoder does that in the first
ADR2 datagram after an assign, however late it comes. The same check
follows every assign of the sweep.)

- sends `01 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,01}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-03** speed packet to address 1: ADR2 = 1

- sends `01 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,01}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0
- RCN-217 5.2: a DCC-A address is sent in channel 1 like a basic address

**dcca-address-sweep-04** LOGON_ASSIGN temporary to address 2: ID13

- sends `FE E$MH $ML $UID F8 02 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-258** first packet to address 2: ADR2 not the old
address

- sends `02 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,02}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-05** speed packet to address 2: ADR2 = 2

- sends `02 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,02}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-06** LOGON_ASSIGN temporary to address 3: ID13

- sends `FE E$MH $ML $UID F8 03 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-259** first packet to address 3: ADR2 not the old
address

- sends `03 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,03}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-07** speed packet to address 3: ADR2 = 3

- sends `03 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,03}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-08** LOGON_ASSIGN temporary to address 4: ID13

- sends `FE E$MH $ML $UID F8 04 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-260** first packet to address 4: ADR2 not the old
address

- sends `04 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,04}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-09** speed packet to address 4: ADR2 = 4

- sends `04 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,04}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-10** LOGON_ASSIGN temporary to address 5: ID13

- sends `FE E$MH $ML $UID F8 05 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-261** first packet to address 5: ADR2 not the old
address

- sends `05 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,05}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-11** speed packet to address 5: ADR2 = 5

- sends `05 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,05}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-12** LOGON_ASSIGN temporary to address 6: ID13

- sends `FE E$MH $ML $UID F8 06 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-262** first packet to address 6: ADR2 not the old
address

- sends `06 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,06}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-13** speed packet to address 6: ADR2 = 6

- sends `06 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,06}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-14** LOGON_ASSIGN temporary to address 7: ID13

- sends `FE E$MH $ML $UID F8 07 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-263** first packet to address 7: ADR2 not the old
address

- sends `07 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,07}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-15** speed packet to address 7: ADR2 = 7

- sends `07 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,07}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-16** LOGON_ASSIGN temporary to address 8: ID13

- sends `FE E$MH $ML $UID F8 08 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-264** first packet to address 8: ADR2 not the old
address

- sends `08 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,08}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-17** speed packet to address 8: ADR2 = 8

- sends `08 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,08}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-18** LOGON_ASSIGN temporary to address 9: ID13

- sends `FE E$MH $ML $UID F8 09 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-265** first packet to address 9: ADR2 not the old
address

- sends `09 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,09}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-19** speed packet to address 9: ADR2 = 9

- sends `09 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,09}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-20** LOGON_ASSIGN temporary to address 10: ID13

- sends `FE E$MH $ML $UID F8 0A $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-266** first packet to address 10: ADR2 not the old
address

- sends `0A $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,0A}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-21** speed packet to address 10: ADR2 = 10

- sends `0A $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,0A}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-22** LOGON_ASSIGN temporary to address 11: ID13

- sends `FE E$MH $ML $UID F8 0B $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-267** first packet to address 11: ADR2 not the old
address

- sends `0B $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,0B}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-23** speed packet to address 11: ADR2 = 11

- sends `0B $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,0B}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-24** LOGON_ASSIGN temporary to address 12: ID13

- sends `FE E$MH $ML $UID F8 0C $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-268** first packet to address 12: ADR2 not the old
address

- sends `0C $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,0C}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-25** speed packet to address 12: ADR2 = 12

- sends `0C $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,0C}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-26** LOGON_ASSIGN temporary to address 13: ID13

- sends `FE E$MH $ML $UID F8 0D $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-269** first packet to address 13: ADR2 not the old
address

- sends `0D $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,0D}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-27** speed packet to address 13: ADR2 = 13

- sends `0D $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,0D}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-28** LOGON_ASSIGN temporary to address 14: ID13

- sends `FE E$MH $ML $UID F8 0E $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-270** first packet to address 14: ADR2 not the old
address

- sends `0E $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,0E}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-29** speed packet to address 14: ADR2 = 14

- sends `0E $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,0E}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-30** LOGON_ASSIGN temporary to address 15: ID13

- sends `FE E$MH $ML $UID F8 0F $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-271** first packet to address 15: ADR2 not the old
address

- sends `0F $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,0F}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-31** speed packet to address 15: ADR2 = 15

- sends `0F $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,0F}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-32** LOGON_ASSIGN temporary to address 16: ID13

- sends `FE E$MH $ML $UID F8 10 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-272** first packet to address 16: ADR2 not the old
address

- sends `10 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,10}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-33** speed packet to address 16: ADR2 = 16

- sends `10 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,10}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-34** LOGON_ASSIGN temporary to address 17: ID13

- sends `FE E$MH $ML $UID F8 11 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-273** first packet to address 17: ADR2 not the old
address

- sends `11 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,11}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-35** speed packet to address 17: ADR2 = 17

- sends `11 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,11}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-36** LOGON_ASSIGN temporary to address 18: ID13

- sends `FE E$MH $ML $UID F8 12 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-274** first packet to address 18: ADR2 not the old
address

- sends `12 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,12}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-37** speed packet to address 18: ADR2 = 18

- sends `12 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,12}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-38** LOGON_ASSIGN temporary to address 19: ID13

- sends `FE E$MH $ML $UID F8 13 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-275** first packet to address 19: ADR2 not the old
address

- sends `13 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,13}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-39** speed packet to address 19: ADR2 = 19

- sends `13 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,13}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-40** LOGON_ASSIGN temporary to address 20: ID13

- sends `FE E$MH $ML $UID F8 14 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-276** first packet to address 20: ADR2 not the old
address

- sends `14 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,14}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-41** speed packet to address 20: ADR2 = 20

- sends `14 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,14}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-42** LOGON_ASSIGN temporary to address 21: ID13

- sends `FE E$MH $ML $UID F8 15 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-277** first packet to address 21: ADR2 not the old
address

- sends `15 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,15}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-43** speed packet to address 21: ADR2 = 21

- sends `15 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,15}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-44** LOGON_ASSIGN temporary to address 22: ID13

- sends `FE E$MH $ML $UID F8 16 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-278** first packet to address 22: ADR2 not the old
address

- sends `16 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,16}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-45** speed packet to address 22: ADR2 = 22

- sends `16 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,16}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-46** LOGON_ASSIGN temporary to address 23: ID13

- sends `FE E$MH $ML $UID F8 17 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-279** first packet to address 23: ADR2 not the old
address

- sends `17 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,17}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-47** speed packet to address 23: ADR2 = 23

- sends `17 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,17}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-48** LOGON_ASSIGN temporary to address 24: ID13

- sends `FE E$MH $ML $UID F8 18 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-280** first packet to address 24: ADR2 not the old
address

- sends `18 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,18}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-49** speed packet to address 24: ADR2 = 24

- sends `18 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,18}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-50** LOGON_ASSIGN temporary to address 25: ID13

- sends `FE E$MH $ML $UID F8 19 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-281** first packet to address 25: ADR2 not the old
address

- sends `19 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,19}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-51** speed packet to address 25: ADR2 = 25

- sends `19 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,19}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-52** LOGON_ASSIGN temporary to address 26: ID13

- sends `FE E$MH $ML $UID F8 1A $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-282** first packet to address 26: ADR2 not the old
address

- sends `1A $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,1A}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-53** speed packet to address 26: ADR2 = 26

- sends `1A $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,1A}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-54** LOGON_ASSIGN temporary to address 27: ID13

- sends `FE E$MH $ML $UID F8 1B $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-283** first packet to address 27: ADR2 not the old
address

- sends `1B $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,1B}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-55** speed packet to address 27: ADR2 = 27

- sends `1B $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,1B}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-56** LOGON_ASSIGN temporary to address 28: ID13

- sends `FE E$MH $ML $UID F8 1C $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-284** first packet to address 28: ADR2 not the old
address

- sends `1C $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,1C}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-57** speed packet to address 28: ADR2 = 28

- sends `1C $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,1C}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-58** LOGON_ASSIGN temporary to address 29: ID13

- sends `FE E$MH $ML $UID F8 1D $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-285** first packet to address 29: ADR2 not the old
address

- sends `1D $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,1D}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-59** speed packet to address 29: ADR2 = 29

- sends `1D $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,1D}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-60** LOGON_ASSIGN temporary to address 30: ID13

- sends `FE E$MH $ML $UID F8 1E $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-286** first packet to address 30: ADR2 not the old
address

- sends `1E $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,1E}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-61** speed packet to address 30: ADR2 = 30

- sends `1E $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,1E}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-62** LOGON_ASSIGN temporary to address 31: ID13

- sends `FE E$MH $ML $UID F8 1F $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-287** first packet to address 31: ADR2 not the old
address

- sends `1F $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,1F}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-63** speed packet to address 31: ADR2 = 31

- sends `1F $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,1F}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-64** LOGON_ASSIGN temporary to address 32: ID13

- sends `FE E$MH $ML $UID F8 20 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-288** first packet to address 32: ADR2 not the old
address

- sends `20 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,20}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-65** speed packet to address 32: ADR2 = 32

- sends `20 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,20}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-66** LOGON_ASSIGN temporary to address 33: ID13

- sends `FE E$MH $ML $UID F8 21 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-289** first packet to address 33: ADR2 not the old
address

- sends `21 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,21}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-67** speed packet to address 33: ADR2 = 33

- sends `21 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,21}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-68** LOGON_ASSIGN temporary to address 34: ID13

- sends `FE E$MH $ML $UID F8 22 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-290** first packet to address 34: ADR2 not the old
address

- sends `22 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,22}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-69** speed packet to address 34: ADR2 = 34

- sends `22 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,22}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-70** LOGON_ASSIGN temporary to address 35: ID13

- sends `FE E$MH $ML $UID F8 23 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-291** first packet to address 35: ADR2 not the old
address

- sends `23 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,23}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-71** speed packet to address 35: ADR2 = 35

- sends `23 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,23}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-72** LOGON_ASSIGN temporary to address 36: ID13

- sends `FE E$MH $ML $UID F8 24 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-292** first packet to address 36: ADR2 not the old
address

- sends `24 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,24}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-73** speed packet to address 36: ADR2 = 36

- sends `24 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,24}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-74** LOGON_ASSIGN temporary to address 37: ID13

- sends `FE E$MH $ML $UID F8 25 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-293** first packet to address 37: ADR2 not the old
address

- sends `25 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,25}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-75** speed packet to address 37: ADR2 = 37

- sends `25 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,25}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-76** LOGON_ASSIGN temporary to address 38: ID13

- sends `FE E$MH $ML $UID F8 26 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-294** first packet to address 38: ADR2 not the old
address

- sends `26 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,26}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-77** speed packet to address 38: ADR2 = 38

- sends `26 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,26}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-78** LOGON_ASSIGN temporary to address 39: ID13

- sends `FE E$MH $ML $UID F8 27 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-295** first packet to address 39: ADR2 not the old
address

- sends `27 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,27}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-79** speed packet to address 39: ADR2 = 39

- sends `27 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,27}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-80** LOGON_ASSIGN temporary to address 40: ID13

- sends `FE E$MH $ML $UID F8 28 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-296** first packet to address 40: ADR2 not the old
address

- sends `28 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,28}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-81** speed packet to address 40: ADR2 = 40

- sends `28 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,28}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-82** LOGON_ASSIGN temporary to address 41: ID13

- sends `FE E$MH $ML $UID F8 29 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-297** first packet to address 41: ADR2 not the old
address

- sends `29 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,29}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-83** speed packet to address 41: ADR2 = 41

- sends `29 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,29}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-84** LOGON_ASSIGN temporary to address 42: ID13

- sends `FE E$MH $ML $UID F8 2A $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-298** first packet to address 42: ADR2 not the old
address

- sends `2A $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,2A}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-85** speed packet to address 42: ADR2 = 42

- sends `2A $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,2A}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-86** LOGON_ASSIGN temporary to address 43: ID13

- sends `FE E$MH $ML $UID F8 2B $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-299** first packet to address 43: ADR2 not the old
address

- sends `2B $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,2B}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-87** speed packet to address 43: ADR2 = 43

- sends `2B $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,2B}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-88** LOGON_ASSIGN temporary to address 44: ID13

- sends `FE E$MH $ML $UID F8 2C $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-300** first packet to address 44: ADR2 not the old
address

- sends `2C $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,2C}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-89** speed packet to address 44: ADR2 = 44

- sends `2C $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,2C}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-90** LOGON_ASSIGN temporary to address 45: ID13

- sends `FE E$MH $ML $UID F8 2D $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-301** first packet to address 45: ADR2 not the old
address

- sends `2D $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,2D}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-91** speed packet to address 45: ADR2 = 45

- sends `2D $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,2D}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-92** LOGON_ASSIGN temporary to address 46: ID13

- sends `FE E$MH $ML $UID F8 2E $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-302** first packet to address 46: ADR2 not the old
address

- sends `2E $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,2E}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-93** speed packet to address 46: ADR2 = 46

- sends `2E $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,2E}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-94** LOGON_ASSIGN temporary to address 47: ID13

- sends `FE E$MH $ML $UID F8 2F $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-303** first packet to address 47: ADR2 not the old
address

- sends `2F $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,2F}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-95** speed packet to address 47: ADR2 = 47

- sends `2F $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,2F}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-96** LOGON_ASSIGN temporary to address 48: ID13

- sends `FE E$MH $ML $UID F8 30 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-304** first packet to address 48: ADR2 not the old
address

- sends `30 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,30}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-97** speed packet to address 48: ADR2 = 48

- sends `30 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,30}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-98** LOGON_ASSIGN temporary to address 49: ID13

- sends `FE E$MH $ML $UID F8 31 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-305** first packet to address 49: ADR2 not the old
address

- sends `31 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,31}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-99** speed packet to address 49: ADR2 = 49

- sends `31 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,31}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-100** LOGON_ASSIGN temporary to address 50: ID13

- sends `FE E$MH $ML $UID F8 32 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-306** first packet to address 50: ADR2 not the old
address

- sends `32 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,32}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-101** speed packet to address 50: ADR2 = 50

- sends `32 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,32}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-102** LOGON_ASSIGN temporary to address 51: ID13

- sends `FE E$MH $ML $UID F8 33 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-307** first packet to address 51: ADR2 not the old
address

- sends `33 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,33}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-103** speed packet to address 51: ADR2 = 51

- sends `33 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,33}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-104** LOGON_ASSIGN temporary to address 52: ID13

- sends `FE E$MH $ML $UID F8 34 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-308** first packet to address 52: ADR2 not the old
address

- sends `34 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,34}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-105** speed packet to address 52: ADR2 = 52

- sends `34 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,34}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-106** LOGON_ASSIGN temporary to address 53: ID13

- sends `FE E$MH $ML $UID F8 35 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-309** first packet to address 53: ADR2 not the old
address

- sends `35 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,35}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-107** speed packet to address 53: ADR2 = 53

- sends `35 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,35}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-108** LOGON_ASSIGN temporary to address 54: ID13

- sends `FE E$MH $ML $UID F8 36 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-310** first packet to address 54: ADR2 not the old
address

- sends `36 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,36}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-109** speed packet to address 54: ADR2 = 54

- sends `36 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,36}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-110** LOGON_ASSIGN temporary to address 55: ID13

- sends `FE E$MH $ML $UID F8 37 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-311** first packet to address 55: ADR2 not the old
address

- sends `37 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,37}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-111** speed packet to address 55: ADR2 = 55

- sends `37 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,37}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-112** LOGON_ASSIGN temporary to address 56: ID13

- sends `FE E$MH $ML $UID F8 38 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-312** first packet to address 56: ADR2 not the old
address

- sends `38 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,38}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-113** speed packet to address 56: ADR2 = 56

- sends `38 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,38}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-114** LOGON_ASSIGN temporary to address 57: ID13

- sends `FE E$MH $ML $UID F8 39 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-313** first packet to address 57: ADR2 not the old
address

- sends `39 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,39}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-115** speed packet to address 57: ADR2 = 57

- sends `39 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,39}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-116** LOGON_ASSIGN temporary to address 58: ID13

- sends `FE E$MH $ML $UID F8 3A $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-314** first packet to address 58: ADR2 not the old
address

- sends `3A $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,3A}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-117** speed packet to address 58: ADR2 = 58

- sends `3A $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,3A}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-118** LOGON_ASSIGN temporary to address 59: ID13

- sends `FE E$MH $ML $UID F8 3B $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-315** first packet to address 59: ADR2 not the old
address

- sends `3B $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,3B}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-119** speed packet to address 59: ADR2 = 59

- sends `3B $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,3B}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-120** LOGON_ASSIGN temporary to address 60: ID13

- sends `FE E$MH $ML $UID F8 3C $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-316** first packet to address 60: ADR2 not the old
address

- sends `3C $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,3C}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-121** speed packet to address 60: ADR2 = 60

- sends `3C $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,3C}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-122** LOGON_ASSIGN temporary to address 61: ID13

- sends `FE E$MH $ML $UID F8 3D $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-317** first packet to address 61: ADR2 not the old
address

- sends `3D $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,3D}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-123** speed packet to address 61: ADR2 = 61

- sends `3D $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,3D}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-124** LOGON_ASSIGN temporary to address 62: ID13

- sends `FE E$MH $ML $UID F8 3E $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-318** first packet to address 62: ADR2 not the old
address

- sends `3E $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,3E}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-125** speed packet to address 62: ADR2 = 62

- sends `3E $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,3E}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-126** LOGON_ASSIGN temporary to address 63: ID13

- sends `FE E$MH $ML $UID F8 3F $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-319** first packet to address 63: ADR2 not the old
address

- sends `3F $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,3F}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-127** speed packet to address 63: ADR2 = 63

- sends `3F $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,3F}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-128** LOGON_ASSIGN temporary to address 64: ID13

- sends `FE E$MH $ML $UID F8 40 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-320** first packet to address 64: ADR2 not the old
address

- sends `40 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,40}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-129** speed packet to address 64: ADR2 = 64

- sends `40 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,40}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-130** LOGON_ASSIGN temporary to address 65: ID13

- sends `FE E$MH $ML $UID F8 41 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-321** first packet to address 65: ADR2 not the old
address

- sends `41 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,41}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-131** speed packet to address 65: ADR2 = 65

- sends `41 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,41}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-132** LOGON_ASSIGN temporary to address 66: ID13

- sends `FE E$MH $ML $UID F8 42 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-322** first packet to address 66: ADR2 not the old
address

- sends `42 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,42}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-133** speed packet to address 66: ADR2 = 66

- sends `42 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,42}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-134** LOGON_ASSIGN temporary to address 67: ID13

- sends `FE E$MH $ML $UID F8 43 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-323** first packet to address 67: ADR2 not the old
address

- sends `43 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,43}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-135** speed packet to address 67: ADR2 = 67

- sends `43 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,43}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-136** LOGON_ASSIGN temporary to address 68: ID13

- sends `FE E$MH $ML $UID F8 44 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-324** first packet to address 68: ADR2 not the old
address

- sends `44 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,44}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-137** speed packet to address 68: ADR2 = 68

- sends `44 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,44}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-138** LOGON_ASSIGN temporary to address 69: ID13

- sends `FE E$MH $ML $UID F8 45 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-325** first packet to address 69: ADR2 not the old
address

- sends `45 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,45}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-139** speed packet to address 69: ADR2 = 69

- sends `45 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,45}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-140** LOGON_ASSIGN temporary to address 70: ID13

- sends `FE E$MH $ML $UID F8 46 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-326** first packet to address 70: ADR2 not the old
address

- sends `46 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,46}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-141** speed packet to address 70: ADR2 = 70

- sends `46 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,46}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-142** LOGON_ASSIGN temporary to address 71: ID13

- sends `FE E$MH $ML $UID F8 47 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-327** first packet to address 71: ADR2 not the old
address

- sends `47 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,47}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-143** speed packet to address 71: ADR2 = 71

- sends `47 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,47}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-144** LOGON_ASSIGN temporary to address 72: ID13

- sends `FE E$MH $ML $UID F8 48 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-328** first packet to address 72: ADR2 not the old
address

- sends `48 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,48}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-145** speed packet to address 72: ADR2 = 72

- sends `48 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,48}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-146** LOGON_ASSIGN temporary to address 73: ID13

- sends `FE E$MH $ML $UID F8 49 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-329** first packet to address 73: ADR2 not the old
address

- sends `49 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,49}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-147** speed packet to address 73: ADR2 = 73

- sends `49 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,49}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-148** LOGON_ASSIGN temporary to address 74: ID13

- sends `FE E$MH $ML $UID F8 4A $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-330** first packet to address 74: ADR2 not the old
address

- sends `4A $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,4A}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-149** speed packet to address 74: ADR2 = 74

- sends `4A $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,4A}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-150** LOGON_ASSIGN temporary to address 75: ID13

- sends `FE E$MH $ML $UID F8 4B $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-331** first packet to address 75: ADR2 not the old
address

- sends `4B $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,4B}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-151** speed packet to address 75: ADR2 = 75

- sends `4B $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,4B}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-152** LOGON_ASSIGN temporary to address 76: ID13

- sends `FE E$MH $ML $UID F8 4C $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-332** first packet to address 76: ADR2 not the old
address

- sends `4C $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,4C}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-153** speed packet to address 76: ADR2 = 76

- sends `4C $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,4C}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-154** LOGON_ASSIGN temporary to address 77: ID13

- sends `FE E$MH $ML $UID F8 4D $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-333** first packet to address 77: ADR2 not the old
address

- sends `4D $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,4D}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-155** speed packet to address 77: ADR2 = 77

- sends `4D $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,4D}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-156** LOGON_ASSIGN temporary to address 78: ID13

- sends `FE E$MH $ML $UID F8 4E $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-334** first packet to address 78: ADR2 not the old
address

- sends `4E $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,4E}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-157** speed packet to address 78: ADR2 = 78

- sends `4E $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,4E}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-158** LOGON_ASSIGN temporary to address 79: ID13

- sends `FE E$MH $ML $UID F8 4F $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-335** first packet to address 79: ADR2 not the old
address

- sends `4F $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,4F}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-159** speed packet to address 79: ADR2 = 79

- sends `4F $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,4F}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-160** LOGON_ASSIGN temporary to address 80: ID13

- sends `FE E$MH $ML $UID F8 50 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-336** first packet to address 80: ADR2 not the old
address

- sends `50 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,50}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-161** speed packet to address 80: ADR2 = 80

- sends `50 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,50}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-162** LOGON_ASSIGN temporary to address 81: ID13

- sends `FE E$MH $ML $UID F8 51 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-337** first packet to address 81: ADR2 not the old
address

- sends `51 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,51}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-163** speed packet to address 81: ADR2 = 81

- sends `51 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,51}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-164** LOGON_ASSIGN temporary to address 82: ID13

- sends `FE E$MH $ML $UID F8 52 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-338** first packet to address 82: ADR2 not the old
address

- sends `52 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,52}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-165** speed packet to address 82: ADR2 = 82

- sends `52 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,52}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-166** LOGON_ASSIGN temporary to address 83: ID13

- sends `FE E$MH $ML $UID F8 53 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-339** first packet to address 83: ADR2 not the old
address

- sends `53 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,53}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-167** speed packet to address 83: ADR2 = 83

- sends `53 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,53}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-168** LOGON_ASSIGN temporary to address 84: ID13

- sends `FE E$MH $ML $UID F8 54 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-340** first packet to address 84: ADR2 not the old
address

- sends `54 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,54}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-169** speed packet to address 84: ADR2 = 84

- sends `54 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,54}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-170** LOGON_ASSIGN temporary to address 85: ID13

- sends `FE E$MH $ML $UID F8 55 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-341** first packet to address 85: ADR2 not the old
address

- sends `55 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,55}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-171** speed packet to address 85: ADR2 = 85

- sends `55 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,55}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-172** LOGON_ASSIGN temporary to address 86: ID13

- sends `FE E$MH $ML $UID F8 56 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-342** first packet to address 86: ADR2 not the old
address

- sends `56 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,56}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-173** speed packet to address 86: ADR2 = 86

- sends `56 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,56}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-174** LOGON_ASSIGN temporary to address 87: ID13

- sends `FE E$MH $ML $UID F8 57 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-343** first packet to address 87: ADR2 not the old
address

- sends `57 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,57}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-175** speed packet to address 87: ADR2 = 87

- sends `57 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,57}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-176** LOGON_ASSIGN temporary to address 88: ID13

- sends `FE E$MH $ML $UID F8 58 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-344** first packet to address 88: ADR2 not the old
address

- sends `58 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,58}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-177** speed packet to address 88: ADR2 = 88

- sends `58 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,58}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-178** LOGON_ASSIGN temporary to address 89: ID13

- sends `FE E$MH $ML $UID F8 59 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-345** first packet to address 89: ADR2 not the old
address

- sends `59 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,59}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-179** speed packet to address 89: ADR2 = 89

- sends `59 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,59}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-180** LOGON_ASSIGN temporary to address 90: ID13

- sends `FE E$MH $ML $UID F8 5A $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-346** first packet to address 90: ADR2 not the old
address

- sends `5A $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,5A}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-181** speed packet to address 90: ADR2 = 90

- sends `5A $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,5A}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-182** LOGON_ASSIGN temporary to address 91: ID13

- sends `FE E$MH $ML $UID F8 5B $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-347** first packet to address 91: ADR2 not the old
address

- sends `5B $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,5B}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-183** speed packet to address 91: ADR2 = 91

- sends `5B $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,5B}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-184** LOGON_ASSIGN temporary to address 92: ID13

- sends `FE E$MH $ML $UID F8 5C $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-348** first packet to address 92: ADR2 not the old
address

- sends `5C $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,5C}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-185** speed packet to address 92: ADR2 = 92

- sends `5C $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,5C}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-186** LOGON_ASSIGN temporary to address 93: ID13

- sends `FE E$MH $ML $UID F8 5D $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-349** first packet to address 93: ADR2 not the old
address

- sends `5D $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,5D}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-187** speed packet to address 93: ADR2 = 93

- sends `5D $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,5D}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-188** LOGON_ASSIGN temporary to address 94: ID13

- sends `FE E$MH $ML $UID F8 5E $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-350** first packet to address 94: ADR2 not the old
address

- sends `5E $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,5E}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-189** speed packet to address 94: ADR2 = 94

- sends `5E $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,5E}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-190** LOGON_ASSIGN temporary to address 95: ID13

- sends `FE E$MH $ML $UID F8 5F $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-351** first packet to address 95: ADR2 not the old
address

- sends `5F $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,5F}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-191** speed packet to address 95: ADR2 = 95

- sends `5F $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,5F}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-192** LOGON_ASSIGN temporary to address 96: ID13

- sends `FE E$MH $ML $UID F8 60 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-352** first packet to address 96: ADR2 not the old
address

- sends `60 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,60}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-193** speed packet to address 96: ADR2 = 96

- sends `60 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,60}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-194** LOGON_ASSIGN temporary to address 97: ID13

- sends `FE E$MH $ML $UID F8 61 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-353** first packet to address 97: ADR2 not the old
address

- sends `61 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,61}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-195** speed packet to address 97: ADR2 = 97

- sends `61 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,61}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-196** LOGON_ASSIGN temporary to address 98: ID13

- sends `FE E$MH $ML $UID F8 62 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-354** first packet to address 98: ADR2 not the old
address

- sends `62 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,62}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-197** speed packet to address 98: ADR2 = 98

- sends `62 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,62}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-198** LOGON_ASSIGN temporary to address 99: ID13

- sends `FE E$MH $ML $UID F8 63 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-355** first packet to address 99: ADR2 not the old
address

- sends `63 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,63}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-199** speed packet to address 99: ADR2 = 99

- sends `63 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,63}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-200** LOGON_ASSIGN temporary to address 100: ID13

- sends `FE E$MH $ML $UID F8 64 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-356** first packet to address 100: ADR2 not the old
address

- sends `64 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,64}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-201** speed packet to address 100: ADR2 = 100

- sends `64 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,64}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-202** LOGON_ASSIGN temporary to address 101: ID13

- sends `FE E$MH $ML $UID F8 65 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-357** first packet to address 101: ADR2 not the old
address

- sends `65 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,65}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-203** speed packet to address 101: ADR2 = 101

- sends `65 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,65}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-204** LOGON_ASSIGN temporary to address 102: ID13

- sends `FE E$MH $ML $UID F8 66 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-358** first packet to address 102: ADR2 not the old
address

- sends `66 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,66}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-205** speed packet to address 102: ADR2 = 102

- sends `66 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,66}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-206** LOGON_ASSIGN temporary to address 103: ID13

- sends `FE E$MH $ML $UID F8 67 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-359** first packet to address 103: ADR2 not the old
address

- sends `67 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,67}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-207** speed packet to address 103: ADR2 = 103

- sends `67 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,67}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-208** LOGON_ASSIGN temporary to address 104: ID13

- sends `FE E$MH $ML $UID F8 68 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-360** first packet to address 104: ADR2 not the old
address

- sends `68 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,68}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-209** speed packet to address 104: ADR2 = 104

- sends `68 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,68}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-210** LOGON_ASSIGN temporary to address 105: ID13

- sends `FE E$MH $ML $UID F8 69 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-361** first packet to address 105: ADR2 not the old
address

- sends `69 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,69}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-211** speed packet to address 105: ADR2 = 105

- sends `69 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,69}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-212** LOGON_ASSIGN temporary to address 106: ID13

- sends `FE E$MH $ML $UID F8 6A $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-362** first packet to address 106: ADR2 not the old
address

- sends `6A $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,6A}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-213** speed packet to address 106: ADR2 = 106

- sends `6A $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,6A}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-214** LOGON_ASSIGN temporary to address 107: ID13

- sends `FE E$MH $ML $UID F8 6B $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-363** first packet to address 107: ADR2 not the old
address

- sends `6B $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,6B}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-215** speed packet to address 107: ADR2 = 107

- sends `6B $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,6B}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-216** LOGON_ASSIGN temporary to address 108: ID13

- sends `FE E$MH $ML $UID F8 6C $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-364** first packet to address 108: ADR2 not the old
address

- sends `6C $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,6C}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-217** speed packet to address 108: ADR2 = 108

- sends `6C $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,6C}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-218** LOGON_ASSIGN temporary to address 109: ID13

- sends `FE E$MH $ML $UID F8 6D $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-365** first packet to address 109: ADR2 not the old
address

- sends `6D $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,6D}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-219** speed packet to address 109: ADR2 = 109

- sends `6D $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,6D}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-220** LOGON_ASSIGN temporary to address 110: ID13

- sends `FE E$MH $ML $UID F8 6E $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-366** first packet to address 110: ADR2 not the old
address

- sends `6E $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,6E}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-221** speed packet to address 110: ADR2 = 110

- sends `6E $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,6E}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-222** LOGON_ASSIGN temporary to address 111: ID13

- sends `FE E$MH $ML $UID F8 6F $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-367** first packet to address 111: ADR2 not the old
address

- sends `6F $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,6F}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-223** speed packet to address 111: ADR2 = 111

- sends `6F $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,6F}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-224** LOGON_ASSIGN temporary to address 112: ID13

- sends `FE E$MH $ML $UID F8 70 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-368** first packet to address 112: ADR2 not the old
address

- sends `70 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,70}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-225** speed packet to address 112: ADR2 = 112

- sends `70 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,70}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-226** LOGON_ASSIGN temporary to address 113: ID13

- sends `FE E$MH $ML $UID F8 71 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-369** first packet to address 113: ADR2 not the old
address

- sends `71 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,71}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-227** speed packet to address 113: ADR2 = 113

- sends `71 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,71}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-228** LOGON_ASSIGN temporary to address 114: ID13

- sends `FE E$MH $ML $UID F8 72 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-370** first packet to address 114: ADR2 not the old
address

- sends `72 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,72}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-229** speed packet to address 114: ADR2 = 114

- sends `72 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,72}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-230** LOGON_ASSIGN temporary to address 115: ID13

- sends `FE E$MH $ML $UID F8 73 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-371** first packet to address 115: ADR2 not the old
address

- sends `73 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,73}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-231** speed packet to address 115: ADR2 = 115

- sends `73 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,73}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-232** LOGON_ASSIGN temporary to address 116: ID13

- sends `FE E$MH $ML $UID F8 74 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-372** first packet to address 116: ADR2 not the old
address

- sends `74 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,74}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-233** speed packet to address 116: ADR2 = 116

- sends `74 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,74}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-234** LOGON_ASSIGN temporary to address 117: ID13

- sends `FE E$MH $ML $UID F8 75 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-373** first packet to address 117: ADR2 not the old
address

- sends `75 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,75}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-235** speed packet to address 117: ADR2 = 117

- sends `75 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,75}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-236** LOGON_ASSIGN temporary to address 118: ID13

- sends `FE E$MH $ML $UID F8 76 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-374** first packet to address 118: ADR2 not the old
address

- sends `76 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,76}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-237** speed packet to address 118: ADR2 = 118

- sends `76 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,76}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-238** LOGON_ASSIGN temporary to address 119: ID13

- sends `FE E$MH $ML $UID F8 77 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-375** first packet to address 119: ADR2 not the old
address

- sends `77 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,77}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-239** speed packet to address 119: ADR2 = 119

- sends `77 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,77}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-240** LOGON_ASSIGN temporary to address 120: ID13

- sends `FE E$MH $ML $UID F8 78 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-376** first packet to address 120: ADR2 not the old
address

- sends `78 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,78}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-241** speed packet to address 120: ADR2 = 120

- sends `78 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,78}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-242** LOGON_ASSIGN temporary to address 121: ID13

- sends `FE E$MH $ML $UID F8 79 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-377** first packet to address 121: ADR2 not the old
address

- sends `79 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,79}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-243** speed packet to address 121: ADR2 = 121

- sends `79 $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,79}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-244** LOGON_ASSIGN temporary to address 122: ID13

- sends `FE E$MH $ML $UID F8 7A $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-378** first packet to address 122: ADR2 not the old
address

- sends `7A $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,7A}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-245** speed packet to address 122: ADR2 = 122

- sends `7A $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,7A}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-246** LOGON_ASSIGN temporary to address 123: ID13

- sends `FE E$MH $ML $UID F8 7B $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-379** first packet to address 123: ADR2 not the old
address

- sends `7B $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,7B}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-247** speed packet to address 123: ADR2 = 123

- sends `7B $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,7B}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-248** LOGON_ASSIGN temporary to address 124: ID13

- sends `FE E$MH $ML $UID F8 7C $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-380** first packet to address 124: ADR2 not the old
address

- sends `7C $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,7C}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-249** speed packet to address 124: ADR2 = 124

- sends `7C $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,7C}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-250** LOGON_ASSIGN temporary to address 125: ID13

- sends `FE E$MH $ML $UID F8 7D $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-381** first packet to address 125: ADR2 not the old
address

- sends `7D $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,7D}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-251** speed packet to address 125: ADR2 = 125

- sends `7D $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,7D}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-252** LOGON_ASSIGN temporary to address 126: ID13

- sends `FE E$MH $ML $UID F8 7E $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-382** first packet to address 126: ADR2 not the old
address

- sends `7E $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,7E}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-253** speed packet to address 126: ADR2 = 126

- sends `7E $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,7E}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-254** LOGON_ASSIGN temporary to address 127: ID13

- sends `FE E$MH $ML $UID F8 7F $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-383** first packet to address 127: ADR2 not the old
address

- sends `7F $SPD`; window 1; advisory
- expects ch1 `{SYM:1,00}|{SYM:2,7F}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-255** speed packet to address 127: ADR2 = 127

- sends `7F $SPD` x2; window 6; mandatory
- expects ch1 `{SYM:2,7F}`
- RCN-217 5.2, Table 11: ADR2 carries the basic address A6..A0

**dcca-address-sweep-256** LOGON_ASSIGN back to the run address: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory, always
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-address-sweep-384** two packets to the run address after the
assign back: not judged (Not judged. A decoder that keeps the previous
address for its first ADR2 datagram sends it here, so that it does not
show in the next scenario's channel 1 checks.)

- sends `$A $SPD` x2; window 2; optional, always
- expects ch2 `{DG}*`
- RCN-217 5.2: a vehicle decoder sends its address in channel 1, ADR1
  and ADR2 in turn

### `dcca-assign-boundaries`

*light, firm; for vehicle decoders.* Temporary DCC-A assigns at the
edges of the long address range, 128 and 10239, and to long address 3:
each answered with ID13, then shown in channel 1 in the long form of
Table 11 and answered to a POM read there; the run address is assigned
back at the end.

Assumes: CV28 bit 7 (automatic logon) set. The scenario starts with a
LOGON_ENABLE on a fresh station and session ID, which RCN-218 7.1 says
forces a fresh logon whatever the decoder's stored state. Long addresses
128, 10239 and 3 must be free of other decoders. No CV is written: a
temporary assign leaves CV1, CV17, CV18 and CV29 alone (RCN-218 3.6).
Long address 3 is distinct from short address 3 (RCN-225 CV29 bit 5), so
the scenario also works on a decoder whose run address is short 3: ADR1
then shows 0x80, not 0x00. CV28 bits 0 and 1 set (both channels on), bit
2 clear (no dynamic channel 1 use) and bit 3 clear (no ID 3 in channel
1); the decoder profile must state cv28_bit2 and cv28_bit3.

**dcca-assign-boundaries-01** LOGON_ENABLE NOW: ID15

- sends `FE FF $ZID $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW: every decoder not logged on answers
  with its unique ID

**dcca-assign-boundaries-02** LOGON_ASSIGN temporary to long address
128: ID13

- sends `FE E$MH $ML $UID C0 80 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN
- RCN-218 Annex D: A13..A8 = 0 to 0x27 is a long address; 128 = 0x0080

**dcca-assign-boundaries-16** first packet to long address 128: channel
1 not the old address (Advisory, U-27: no clause says by which packet
channel 1 must carry the new address; one cutout of grace is one
reading.)

- sends `C0 80 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,80}|{SYM:2,80}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR1 and ADR2 carry the active address

**dcca-assign-boundaries-03** speed packet to long address 128: ADR1 =
0x80

- sends `C0 80 $SPD` x2; window 4; mandatory
- expects ch1 `{SYM:1,80}`
- RCN-217 5.2: Table 11: long address split over ADR1 and ADR2; DCC-A
  addresses sent the same way

**dcca-assign-boundaries-04** speed packet to long address 128: ADR2 =
0x80

- sends `C0 80 $SPD` x2; window 4; mandatory
- expects ch1 `{SYM:2,80}`
- RCN-217 5.2: Table 11: ADR2 carries A7..A0

**dcca-assign-boundaries-05** POM read CV8 at long address 128: answered
there (Sent four times. The harness keeps this address addressed for the
0.5 s RCN-217 5.1.1 allows, since the station's own refresh goes to the
run address.)

- sends `C0 80 E4 07 00` x4; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout
- RCN-218 2.3: the assigned address applies to all vehicle commands

**dcca-assign-boundaries-06** LOGON_ASSIGN temporary to long address
10239: ID13

- sends `FE E$MH $ML $UID E7 FF $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN
- RCN-218 Annex D: 10239 = 0x27FF, the highest long address

**dcca-assign-boundaries-17** first packet to long address 10239:
channel 1 not the old address (Advisory, U-27: no clause says by which
packet channel 1 must carry the new address; one cutout of grace is one
reading.)

- sends `E7 FF $SPD`; window 1; advisory
- expects ch1 `{SYM:1,A7}|{SYM:2,FF}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR1 and ADR2 carry the active address

**dcca-assign-boundaries-07** speed packet to long address 10239: ADR1 =
0xA7

- sends `E7 FF $SPD` x2; window 4; mandatory
- expects ch1 `{SYM:1,A7}`
- RCN-217 5.2: Table 11: ADR1 = 1 0 A13..A8 = 0xA7 for 10239

**dcca-assign-boundaries-08** speed packet to long address 10239: ADR2 =
0xFF

- sends `E7 FF $SPD` x2; window 4; mandatory
- expects ch1 `{SYM:2,FF}`
- RCN-217 5.2: Table 11: ADR2 carries A7..A0

**dcca-assign-boundaries-09** POM read CV8 at long address 10239:
answered there (Sent four times. The harness keeps this address
addressed for the 0.5 s RCN-217 5.1.1 allows, since the station's own
refresh goes to the run address.)

- sends `E7 FF E4 07 00` x4; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout
- RCN-218 2.3: the assigned address applies to all vehicle commands

**dcca-assign-boundaries-10** LOGON_ASSIGN temporary to long address 3:
ID13 (Advisory, U-30: Annex D's table allows A13..A8 = 0 with A7..A0 = 3
as long address 3, but its informative note has the change from short to
long at 127/128, so a decoder may refuse a long address below 128 or
take it as the short one.)

- sends `FE E$MH $ML $UID C0 03 $CRC`; window 1; advisory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN
- RCN-218 Annex D: A13..A8 = 0 with A7..A0 = 3 is long address 3; short
  3 would be 0x38 0x03

**dcca-assign-boundaries-18** first packet to long address 3: channel 1
not the old address (Advisory, U-27: no clause says by which packet
channel 1 must carry the new address; one cutout of grace is one
reading. U-30 also applies.)

- sends `C0 03 $SPD`; window 1; advisory
- expects ch1 `{SYM:1,80}|{SYM:2,03}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR1 and ADR2 carry the active address

**dcca-assign-boundaries-11** speed packet to long address 3: ADR1 =
0x80, the long form (Advisory, U-30: Annex D's table allows A13..A8 = 0
with A7..A0 = 3 as long address 3, but its informative note has the
change from short to long at 127/128, so a decoder may refuse a long
address below 128 or take it as the short one.)

- sends `C0 03 $SPD` x2; window 4; advisory
- expects ch1 `{SYM:1,80}`
- RCN-217 5.2: Table 11: a long address is 1 0 A13..A8 in ADR1, so long
  3 gives 0x80, where short 3 gives 0x00

**dcca-assign-boundaries-12** speed packet to long address 3: ADR2 =
0x03 (Advisory, U-30: Annex D's table allows A13..A8 = 0 with A7..A0 = 3
as long address 3, but its informative note has the change from short to
long at 127/128, so a decoder may refuse a long address below 128 or
take it as the short one.)

- sends `C0 03 $SPD` x2; window 4; advisory
- expects ch1 `{SYM:2,03}`
- RCN-217 5.2: Table 11: ADR2 carries A7..A0

**dcca-assign-boundaries-13** POM read CV8 at long address 3: answered
there (Advisory, U-30: Annex D's table allows A13..A8 = 0 with A7..A0 =
3 as long address 3, but its informative note has the change from short
to long at 127/128, so a decoder may refuse a long address below 128 or
take it as the short one. Sent four times. The harness keeps this
address addressed for the 0.5 s RCN-217 5.1.1 allows, since the
station's own refresh goes to the run address.)

- sends `C0 03 E4 07 00` x4; window 10; advisory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout
- RCN-218 2.3: the assigned address applies to all vehicle commands

**dcca-assign-boundaries-14** LOGON_ASSIGN back to the run address: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory, always
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-assign-boundaries-15** speed packet to the run address: address
on channel 1

- sends `$A $SPD` x2; window 4; mandatory, always
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`
- RCN-217 5.2: the active address in channel 1

### `dcca-assign-long-address`

*light, firm; for vehicle decoders.* A temporary LOGON_ASSIGN of a long
address: channel 1 then carries that address in the long form of RCN-217
Table 11, and the decoder no longer answers at its own address until
assigned back; a POM read at the long address is answered there, in the
cutout of a later packet to it.

Assumes: CV28 bit 7 (automatic logon) set. The scenario starts with a
LOGON_ENABLE on a fresh station and session ID, which RCN-218 7.1 says
forces a fresh logon whatever the decoder's stored state. The decoder
profile's long_address must be a long address no decoder on the track
uses. No CV is written: a temporary assign leaves CV1, CV17, CV18 and
CV29 alone (RCN-218 3.6). CV28 bits 0 and 1 set (both channels on), bit
2 clear (no dynamic channel 1 use) and bit 3 clear (no ID 3 in channel
1); the decoder profile must state cv28_bit2 and cv28_bit3.

**dcca-assign-long-address-01** LOGON_ENABLE NOW: ID15

- sends `FE FF $ZID $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW: every decoder not logged on answers
  with its unique ID
- RCN-218 4.1: ID15: 4-bit ID, 12-bit maker code, 32-bit unique ID

**dcca-assign-long-address-02** LOGON_ASSIGN temporary to the long
address: ID13

- sends `FE E$MH $ML $UID $LAT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN
- RCN-218 4.2: ID13 decoder state

**dcca-assign-long-address-10** first packet to the long address:
channel 1 not the old address (Advisory, U-27: no clause says by which
packet channel 1 must carry the new address; one cutout of grace is one
reading.)

- sends `$L $SPD`; window 1; advisory
- expects ch1 `{SYM:1,$LADR1}|{SYM:2,$LADR2}`
- RCN-218 3.6: after its ID13 the decoder is logged on at the assigned
  address
- RCN-217 5.2, Table 11: ADR1 and ADR2 carry the active address

**dcca-assign-long-address-03** speed packet to the long address: ADR1
of the long address

- sends `$L $SPD` x2; window 4; mandatory
- expects ch1 `{SYM:1,$LADR1}`
- RCN-217 5.2, Table 11: long address: ADR1 = 10 and A13..A8, ADR2 =
  A7..A0
- RCN-217 5.2: a DCC-A address is sent in channel 1 like a basic or
  extended address

**dcca-assign-long-address-04** speed packet to the long address: ADR2
of the long address

- sends `$L $SPD` x2; window 4; mandatory
- expects ch1 `{SYM:2,$LADR2}`
- RCN-217 5.2, Table 11: long address: ADR1 = 10 and A13..A8, ADR2 =
  A7..A0

**dcca-assign-long-address-05** POM read CV8 at the long address:
answered there (The value may come in a cutout of the read itself or in
a later one; either passes. The harness keeps this address addressed for
the 0.5 s RCN-217 5.1.1 allows, since the station's own refresh goes to
the run address.)

- sends `$L E4 07 00` x2; window 2; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`
- RCN-217 5.1: a POM read is answered with ID 0 and the value, at once
  or after any later command to the decoder
- RCN-217 5.1.1: the value within 0.5 s; the decoder must be addressed
  regularly so that it can answer
- RCN-218 2.3: the assigned address is used for all vehicle commands

**dcca-assign-long-address-07** speed packet to the run address: channel
2 silent

- sends `$A $SPD` x2; window 2; mandatory
- expects silent, in every cutout of the window
- RCN-218 2.3: the assigned address is used for all vehicle commands
- RCN-217 3: only the addressed decoder may send in channel 2

**dcca-assign-long-address-08** LOGON_ASSIGN back to the run address:
ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN
- RCN-218 4.2: ID13 decoder state

**dcca-assign-long-address-09** speed packet to the run address: address
on channel 1

- sends `$A $SPD` x2; window 4; mandatory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`
- RCN-217 5.2: a DCC-A address is sent in channel 1 like a basic or
  extended address
- RCN-218 3.6: the decoder is then addressed at the assigned address

### `dcca-assign-reserved`

*light, tentative; for vehicle decoders.* U-17: LOGON_ASSIGN with
address values Annex D does not give a vehicle decoder, a reserved
range, the firmware-update marker and an accessory address. Annex D does
not say what the decoder does with them; each assign records whether it
was refused or acted on, and a speed packet shows whether the decoder
stayed at its run address.

Assumes: CV28 bit 7 (automatic logon) set. The scenario starts with a
LOGON_ENABLE on a fresh station and session ID, which RCN-218 7.1 says
forces a fresh logon whatever the decoder's stored state. No CV is
written; the last step assigns the run address back in any case.
Readings for U-17: A, an assign outside the vehicle ranges is refused
with eight NACKs or ignored; B, it is acted on and answered with ID13.

**dcca-assign-reserved-01** LOGON_ENABLE NOW: ID15

- sends `FE FF $ZID $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW: every decoder not logged on answers
  with its unique ID

**dcca-assign-reserved-02** LOGON_ASSIGN temporary to the run address:
ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-assign-reserved-03** LOGON_ASSIGN to the reserved range A13..A8 =
0x39: no ID13 (Advisory: Annex D reserves the value without saying what
a decoder does with it. Silence and eight NACKs pass; an ID13 would mean
the decoder took an address it cannot be driven at.)

- sends `FE E$MH $ML $UID F9 00 $CRC`; window 1; advisory, reading U-17
- expects both channels `(?:{NACK}{8})?`
- RCN-218 Annex D: A13..A8 = 0x39 to 0x3E reserved
- RCN-218 3.6: a registration not accepted is answered with eight NACKs

**dcca-assign-reserved-04** speed packet to the run address after the
reserved assign: still answered there

- sends `$A $SPD` x2; window 4; advisory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`, ch2 `{DG}+`
- RCN-217 5.2: the active address in channel 1
- RCN-217 3.1: the addressed decoder answers in channel 2

**dcca-assign-reserved-05** LOGON_ASSIGN to the firmware-update marker
A13..A8 = 0x3F: no ID13 (Advisory: 0x3F is defined as something a
decoder reports, not something a station assigns; what a decoder does
when it is assigned is not stated. An ID13 would be a reading the
working group should rule on.)

- sends `FE E$MH $ML $UID FF 00 $CRC`; window 1; advisory, reading U-17
- expects both channels `(?:{NACK}{8})?`
- RCN-218 Annex D: A13..A8 = 0x3F: the decoder is in firmware-update
  mode; not an address
- RCN-218 5.1: 0x3F in the wish address high bits marks update mode

**dcca-assign-reserved-06** speed packet to the run address after the
update-marker assign: still answered there

- sends `$A $SPD` x2; window 4; advisory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`, ch2 `{DG}+`
- RCN-217 5.2: the active address in channel 1

**dcca-assign-reserved-07** LOGON_ASSIGN to extended accessory address 5
(A13..A8 = 0x28): no ID13 from a vehicle decoder (Advisory: Annex D
gives the ranges by decoder kind without saying that a vehicle decoder
must refuse an accessory one.)

- sends `FE E$MH $ML $UID E8 05 $CRC`; window 1; advisory, reading U-17
- expects both channels `(?:{NACK}{8})?`
- RCN-218 Annex D: A13..A8 = 0x28 to 0x2F: extended accessory decoder,
  linear address A10..A0

**dcca-assign-reserved-08** speed packet to the run address after the
accessory assign: still answered there

- sends `$A $SPD` x2; window 4; advisory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`, ch2 `{DG}+`
- RCN-217 5.2: the active address in channel 1

**dcca-assign-reserved-09** LOGON_ASSIGN back to the run address: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory, always
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

### `dcca-assign-reserved-mode`

*light, firm; for vehicle decoders.* LOGON_ASSIGN with a reserved mode
(BB = 00 or 01) is ignored: no reply, no move to the address it names,
and no change to the address CVs.

Assumes: CV28 bit 7 (automatic logon) set. The scenario starts with a
LOGON_ENABLE on a fresh station and session ID, which RCN-218 7.1 says
forces a fresh logon whatever the decoder's stored state. The reserved
assigns name the profile's long_address, so that a decoder that takes
them anyway is seen to answer there. CV1, CV17, CV18 and CV29 are read
before and after; a change is reported and must be put back by hand.

**dcca-assign-reserved-mode-01** read CV29: its value before

- sends `$A E4 1C 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:C29`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**dcca-assign-reserved-mode-02** read CV1: its value before

- sends `$A E4 00 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:C1`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**dcca-assign-reserved-mode-03** read CV17: its value before

- sends `$A E4 10 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:C17`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**dcca-assign-reserved-mode-04** read CV18: its value before

- sends `$A E4 11 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:C18`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**dcca-assign-reserved-mode-05** LOGON_ENABLE NOW: ID15

- sends `FE FF $ZID $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW: every decoder not logged on answers
  with its unique ID

**dcca-assign-reserved-mode-06** LOGON_ASSIGN with mode 00 to the long
address: ignored

- sends `FE E$MH $ML $UID $LAT00 $CRC`; window 1; mandatory
- expects silent, in every cutout of the window
- RCN-218 3.6: modes 00 and 01 are reserved and the message is ignored

**dcca-assign-reserved-mode-07** speed packet to the long address after
mode 00: channel 2 silent

- sends `$L $SPD` x2; window 2; mandatory, needs `LOGON_ASSIGN with mode
  00 to the long address: ignored`
- expects silent, in every cutout of the window
- RCN-218 3.6: a message with a reserved mode is ignored, so no address
  is assigned

**dcca-assign-reserved-mode-08** LOGON_ASSIGN with mode 01 to the long
address: ignored

- sends `FE E$MH $ML $UID $LAT01 $CRC`; window 1; mandatory
- expects silent, in every cutout of the window
- RCN-218 3.6: modes 00 and 01 are reserved and the message is ignored

**dcca-assign-reserved-mode-09** speed packet to the long address after
mode 01: channel 2 silent

- sends `$L $SPD` x2; window 2; mandatory, needs `LOGON_ASSIGN with mode
  01 to the long address: ignored`
- expects silent, in every cutout of the window
- RCN-218 3.6: a message with a reserved mode is ignored, so no address
  is assigned

**dcca-assign-reserved-mode-10** LOGON_ASSIGN temporary to the run
address: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory, always
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN
- RCN-218 4.2: ID13 decoder state

**dcca-assign-reserved-mode-11** read CV29: unchanged

- sends `$A E4 1C 00`; window 10; mandatory, always
- expects ch2 `{DG}*{SYM:0,$C29}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout
- RCN-218 3.6: an ignored assign writes no address CV

**dcca-assign-reserved-mode-12** read CV1: unchanged

- sends `$A E4 00 00`; window 10; mandatory, always
- expects ch2 `{DG}*{SYM:0,$C1}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout
- RCN-218 3.6: an ignored assign writes no address CV

**dcca-assign-reserved-mode-13** read CV17: unchanged

- sends `$A E4 10 00`; window 10; mandatory, always
- expects ch2 `{DG}*{SYM:0,$C17}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout
- RCN-218 3.6: an ignored assign writes no address CV

**dcca-assign-reserved-mode-14** read CV18: unchanged

- sends `$A E4 11 00`; window 10; mandatory, always
- expects ch2 `{DG}*{SYM:0,$C18}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout
- RCN-218 3.6: an ignored assign writes no address CV

### `dcca-assign-temporary-cvs`

*light, firm; for vehicle decoders.* A temporary LOGON_ASSIGN to a long
address moves the decoder's active address but leaves CV1, CV17, CV18
and CV29 as they were: the four CVs read the same at the new address and
again at the old one after the assign back.

Assumes: CV28 bit 7 (automatic logon) set. The decoder profile's
long_address must be a long address no decoder on the track uses. No CV
is written: RCN-218 3.6 has a temporary assign (mode 11) change the
active address only, and a permanent one (mode 10) write the address
CVs. The four CVs are read twice at the run address and captured, then
read at the long address while it is active, and again at the run
address after the assign back. The reads at the long address show the
active address moved; a change in any value is a deviation from the
clause. Of CV29 only bit 5 is named by the clause, but the whole byte is
compared, since nothing else in it may change either. The reads at the
long address are sent four times, as dcca-assign-boundaries does,
because the reply comes in a later cutout to that address and no refresh
packet goes there. CV28 bits 0 and 1 set (both channels on) and bit 2
clear (no dynamic channel 1 use); the decoder profile must state
cv28_bit2.

**dcca-assign-temporary-cvs-01** read CV1: its value before

- sends `$A E4 00 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:C1`
- RCN-217 5.1: POM read answered with ID 0 and the value

**dcca-assign-temporary-cvs-02** read CV17: its value before

- sends `$A E4 10 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:C17`
- RCN-217 5.1: POM read answered with ID 0 and the value

**dcca-assign-temporary-cvs-03** read CV18: its value before

- sends `$A E4 11 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:C18`
- RCN-217 5.1: POM read answered with ID 0 and the value

**dcca-assign-temporary-cvs-04** read CV29: its value before

- sends `$A E4 1C 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:C29`
- RCN-217 5.1: POM read answered with ID 0 and the value

**dcca-assign-temporary-cvs-05** read CV1 again: the same value

- sends `$A E4 00 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:C1`
- RCN-217 5.1: POM read answered with ID 0 and the value

**dcca-assign-temporary-cvs-06** read CV17 again: the same value

- sends `$A E4 10 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:C17`
- RCN-217 5.1: POM read answered with ID 0 and the value

**dcca-assign-temporary-cvs-07** read CV18 again: the same value

- sends `$A E4 11 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:C18`
- RCN-217 5.1: POM read answered with ID 0 and the value

**dcca-assign-temporary-cvs-08** read CV29 again: the same value

- sends `$A E4 1C 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:C29`
- RCN-217 5.1: POM read answered with ID 0 and the value

**dcca-assign-temporary-cvs-09** LOGON_ENABLE NOW: ID15

- sends `FE FF $ZID $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW answered with ID15 in the next cutout
- RCN-218 7.1: a new station or session ID forces a fresh logon

**dcca-assign-temporary-cvs-10** LOGON_ASSIGN temporary to the long
address: ID13

- sends `FE E$MH $ML $UID $LAT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: LOGON_ASSIGN with mode 11: temporary, the active address
  changes, no CV is written

**dcca-assign-temporary-cvs-11** speed packet to the long address: its
address in channel 1

- sends `$L $SPD` x2; window 4; mandatory
- expects ch1 `{SYM:1,$LADR1}|{SYM:2,$LADR2}`
- RCN-218 3.6: after a temporary assign the decoder answers at the new
  address
- RCN-217 5.2: channel 1 carries the active address

**dcca-assign-temporary-cvs-12** read CV1 at the long address: unchanged
(Sent four times. The harness keeps this address addressed for the 0.5 s
RCN-217 5.1.1 allows, since the station's own refresh goes to the run
address.)

- sends `$L E4 00 00` x4; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,$C1}{DG}*`
- RCN-218 3.6: a temporary assign leaves CV1 as it was

**dcca-assign-temporary-cvs-13** read CV17 at the long address:
unchanged (Sent four times. The harness keeps this address addressed for
the 0.5 s RCN-217 5.1.1 allows, since the station's own refresh goes to
the run address.)

- sends `$L E4 10 00` x4; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,$C17}{DG}*`
- RCN-218 3.6: a temporary assign leaves CV17 and CV18 as they were

**dcca-assign-temporary-cvs-14** read CV18 at the long address:
unchanged (Sent four times. The harness keeps this address addressed for
the 0.5 s RCN-217 5.1.1 allows, since the station's own refresh goes to
the run address.)

- sends `$L E4 11 00` x4; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,$C18}{DG}*`
- RCN-218 3.6: a temporary assign leaves CV17 and CV18 as they were

**dcca-assign-temporary-cvs-15** read CV29 at the long address:
unchanged, bit 5 included (Sent four times. The harness keeps this
address addressed for the 0.5 s RCN-217 5.1.1 allows, since the
station's own refresh goes to the run address.)

- sends `$L E4 1C 00` x4; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,$C29}{DG}*`
- RCN-218 3.6: a temporary assign leaves CV29 bit 5 as it was

**dcca-assign-temporary-cvs-16** LOGON_ASSIGN temporary back to the run
address: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory, always
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: LOGON_ASSIGN answered with ID13

**dcca-assign-temporary-cvs-17** read CV1 at the run address: unchanged

- sends `$A E4 00 00`; window 10; mandatory, always
- expects ch2 `{DG}*{SYM:0,$C1}{DG}*`
- RCN-218 3.6: a temporary assign leaves CV1 as it was

**dcca-assign-temporary-cvs-18** read CV17 at the run address: unchanged

- sends `$A E4 10 00`; window 10; mandatory, always
- expects ch2 `{DG}*{SYM:0,$C17}{DG}*`
- RCN-218 3.6: a temporary assign leaves CV17 and CV18 as they were

**dcca-assign-temporary-cvs-19** read CV18 at the run address: unchanged

- sends `$A E4 11 00`; window 10; mandatory, always
- expects ch2 `{DG}*{SYM:0,$C18}{DG}*`
- RCN-218 3.6: a temporary assign leaves CV17 and CV18 as they were

**dcca-assign-temporary-cvs-20** read CV29 at the run address: unchanged

- sends `$A E4 1C 00`; window 10; mandatory, always
- expects ch2 `{DG}*{SYM:0,$C29}{DG}*`
- RCN-218 3.6: a temporary assign leaves CV29 bit 5 as it was

### `dcca-logon-assign`

*triage, firm; for vehicle decoders.* LOGON_ASSIGN with a temporary
address: ID13 in the next cutout, then the decoder answers at the
assigned address.

Assumes: CV28 bit 7 (automatic logon) set. The scenario starts with
LOGON_ENABLE NOW on a fresh session ID, more than 1 above any the runner
used before, which RCN-218 7.1 says forces a fresh logon whatever the
decoder's stored state. CV28 bits 0 and 1 set (both channels on) and bit
2 clear (no dynamic channel 1 use); the decoder profile must state
cv28_bit2.

**dcca-logon-assign-01** LOGON_ENABLE NOW: ID15

- sends `FE FF $ZID $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW: every decoder not logged on answers
  with its unique ID
- RCN-218 4.1: ID15: 4-bit ID, 12-bit maker code, 32-bit unique ID

**dcca-logon-assign-02** LOGON_ASSIGN temporary to the run address: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN
- RCN-218 4.2: ID13 decoder state

**dcca-logon-assign-03** speed command to the assigned address: address
on channel 1 (The runner assigns the decoder's own conventional address,
so this step does not tell the two apart; assigning a different address
is for a later version, with CV1 left alone.)

- sends `$A $SPD` x2; window 4; mandatory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`
- RCN-217 5.2: a DCC-A address is sent in channel 1 like a basic or
  extended address
- RCN-218 3.6: the decoder is then addressed at the assigned address

### `dcca-park-address-zero`

*light, firm; for vehicle decoders.* LOGON_ASSIGN to short address 0
parks an assigned decoder: it confirms with ID13, no longer answers at
its address, sends no ID15, and can be assigned again.

Assumes: CV28 bit 7 (automatic logon) set. The scenario starts with a
LOGON_ENABLE on a fresh station and session ID, which RCN-218 7.1 says
forces a fresh logon whatever the decoder's stored state. While parked
the decoder does not drive its motor (RCN-218 7.1), so the loco stops
until the last steps assign it back to the run address. CV28 bits 0 and
1 set (both channels on) and bit 2 clear (no dynamic channel 1 use); the
decoder profile must state cv28_bit2.

**dcca-park-address-zero-01** LOGON_ENABLE NOW: ID15

- sends `FE FF $ZID $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW: every decoder not logged on answers
  with its unique ID
- RCN-218 4.1: ID15: 4-bit ID, 12-bit maker code, 32-bit unique ID

**dcca-park-address-zero-02** LOGON_ASSIGN temporary to the run address:
ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN
- RCN-218 4.2: ID13 decoder state

**dcca-park-address-zero-03** LOGON_ASSIGN to short address 0 (park):
ID13

- sends `FE E$MH $ML $UID F8 00 $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN
- RCN-218 4.2: ID13 decoder state
- RCN-218 3.6: short address 0: logon recognised, decoder not addressed
  for now (parking)

**dcca-park-address-zero-04** speed packet to the run address while
parked: channel 2 silent (Read as: after an assignment to address 0 the
decoder's address is 0, so a packet to its former address is not to it.
The clauses say parking, not this outright. (U-38))

- sends `$A $SPD` x2; window 2; advisory
- expects silent, in every cutout of the window
- RCN-218 7.1: a parked decoder keeps its state apart from the motor
- RCN-217 3: only the addressed decoder may send in channel 2

**dcca-park-address-zero-05** LOGON_ENABLE NOW while parked: no ID15

- sends `FE FF $ZID $S`; window 2; mandatory
- expects silent, in every cutout of the window
- RCN-218 7.1: after an assignment to address 0 no further logon with
  ID15 is allowed

**dcca-park-address-zero-06** LOGON_ASSIGN back to the run address: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN
- RCN-218 4.2: ID13 decoder state

**dcca-park-address-zero-07** speed packet to the run address: address
on channel 1

- sends `$A $SPD` x2; window 4; mandatory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`
- RCN-217 5.2: a DCC-A address is sent in channel 1 like a basic or
  extended address
- RCN-218 3.6: the decoder is then addressed at the assigned address

## rcn-218/select

### `data-spaces-cv`

*light, firm; for vehicle decoders.* The DCC-A data spaces 0, 1 and 2
read through their CV mirror, the pages CV31 = 2, CV32 = space number,
with XPOM: the slow fallback of RCN-218 6.2 for a decoder that offers
neither ReadBlock nor XDCC.

Assumes: Read only, no CV written and no DCC-A packet sent. Space 0
(extended capabilities) byte 0 mirrors ShortInfo byte 3, space 1 is the
availability bit field, space 2 is ShortGUI with the name in bytes 0 to
7. The bytes are recorded in the vectors; nothing is compared with a
DCC-A reply here.

**data-spaces-cv-01** XPOM read space 0 bytes 0 to 3, SS = 0: four bytes
or ACK then NACK (Optional: XPOM is optional and so is the page. A
decoder without the page should answer ACK then NACK (RCN-217 2.5),
which also passes; silence is ABSENT.)

- sends `$A E4 02 00 00`; window 10; optional
- expects ch2 `{DG}*{SYM:8,*}{CODE}{4}{DG}*|{ACK}+{NACK}+`
- RCN-218 5: every data space is reachable as a CV page under CV31 = 2
- RCN-218 6.2: fallback 2: data spaces 0 to 7 read by POM or XPOM
  through CV31 = 2, CV32 = 0 to 7
- RCN-225 2.1: CV31 = 2, CV32 = 0 to 7: the RCN-218 data spaces; 3
  reserved

**data-spaces-cv-02** XPOM read space 1 bytes 0 to 3, SS = 1: four bytes
or ACK then NACK

- sends `$A E5 02 01 00`; window 10; optional
- expects ch2 `{DG}*{SYM:9,*}{CODE}{4}{DG}*|{ACK}+{NACK}+`
- RCN-218 5.3: space 1, SpaceInfo: bit field of the data spaces
  available
- RCN-218 6.2: fallback 2: data spaces read through CV31 = 2

**data-spaces-cv-03** XPOM read space 2 bytes 0 to 3, SS = 2: the start
of the name, or ACK then NACK

- sends `$A E6 02 02 00`; window 10; optional
- expects ch2 `{DG}*{SYM:10,*}{CODE}{4}{DG}*|{ACK}+{NACK}+`
- RCN-218 5.4: space 2, ShortGUI: bytes 0 to 7 the user's name for the
  decoder, UTF-8
- RCN-218 6.2: fallback 2: data spaces read through CV31 = 2

### `dcca-select-after-assign`

*light, firm; for vehicle decoders.* A SELECT Read ShortInfo to a
decoder already assigned an address is answered with ShortInfo.

Assumes: CV28 bit 7 (automatic logon) set. The scenario starts with a
LOGON_ENABLE on a fresh station and session ID, which RCN-218 7.1 says
forces a fresh logon whatever the decoder's stored state.

**dcca-select-after-assign-01** LOGON_ENABLE NOW: ID15

- sends `FE FF $ZID $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW: every decoder not logged on answers
  with its unique ID

**dcca-select-after-assign-02** LOGON_ASSIGN temporary to the run
address: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN
- RCN-218 4.2: ID13 decoder state

**dcca-select-after-assign-03** SELECT Read ShortInfo after the assign:
ShortInfo (Advisory: RCN-218 does not say whether an assigned decoder
still answers SELECT, though nothing in 3.3 limits it to the logon
phase. (U-36))

- sends `FE D$MH $ML $UID FF $CRC`; window 1; advisory
- expects the pattern below (ch1)
- RCN-218 3.3.1: the decoder answers SELECT Read ShortInfo in the
  following cutout

  ```text
  {SYM:8,*}|{SYM:9,*}|{SYM:10,*}|{SYM:11,*}|{SYM:12,*}|{SYM:13,*}|{SYM:14,*}|{SYM:15,*}
  ```

### `dcca-select-shortinfo`

*triage, firm; for vehicle decoders.* SELECT Read ShortInfo after a
logon: the ShortInfo in the next cutout, no further ID15, and SELECT Set
decoder status answered with ID13.

Assumes: CV28 bit 7 (automatic logon) set. The scenario starts with
LOGON_ENABLE NOW on a fresh session ID, more than 1 above any the runner
used before, which RCN-218 7.1 says forces a fresh logon whatever the
decoder's stored state.

**dcca-select-shortinfo-01** LOGON_ENABLE NOW: ID15

- sends `FE FF $ZID $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW: every decoder not logged on answers
  with its unique ID
- RCN-218 4.1: ID15: 4-bit ID, 12-bit maker code, 32-bit unique ID

**dcca-select-shortinfo-02** SELECT Read ShortInfo: ShortInfo in the
next cutout (The channel 1 pattern takes bit 7 of byte 0 only: bit 6 is
reserved and is read two ways (U-11), which the advisory invariant on
that bit reports. This pattern does not check the CRC in byte 5.)

- sends `FE D$MH $ML $UID FF $CRC`; window 1; mandatory
- expects the pattern below (ch1)
- RCN-218 3.3.1: the decoder answers in the following cutout with
  ShortInfo
- RCN-218 5.1: ShortInfo, special format A: byte 0 bit 7 set

  ```text
  {SYM:8,*}|{SYM:9,*}|{SYM:10,*}|{SYM:11,*}|{SYM:12,*}|{SYM:13,*}|{SYM:14,*}|{SYM:15,*}
  ```

**dcca-select-shortinfo-03** SELECT Read ShortInfo again: the wish
address is the decoder's address (Advisory: a wish address may differ
from the conventional one, but after the address is programmed 7.1 makes
them the same. Annex D codes a short address with 0x38 in A13..A8, so
short 3 is 0x38 0x03 under the format mark.)

- sends `FE D$MH $ML $UID FF $CRC`; window 1; advisory
- expects both channels `{BITS:0,16,$WISH}`
- RCN-218 5.1: ShortInfo bytes 0 and 1: the wish address, coded as in
  Annex D
- RCN-218 7.1: a programmed conventional address is taken over as the
  wish address

**dcca-select-shortinfo-04** LOGON_ENABLE NOW after the SELECT: no ID15

- sends `FE FF $ZID $S` x2; window 2; mandatory
- expects silent, in every cutout of the window
- RCN-218 3.3: once selected, decoders must not send further logons with
  ID15

**dcca-select-shortinfo-05** LOGON_ASSIGN temporary to the run address:
ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN
- RCN-218 4.2: ID13 decoder state

**dcca-select-shortinfo-06** SELECT Set decoder status after the assign,
clear changeflags: ID13 (After a LOGON_ASSIGN the station is recognised
on any reading of RCN-218 4.2, so ID13 is required here; the clear
before an assign is tentative-dcca-clear-before-assign (U-13).)

- sends `FE D$MH $ML $UID FB FF $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.3.4: answered in the cutout directly after with ID13,
  DecoderState
- RCN-218 4.2: the decoder keeps the station ID of the station that
  cleared the flags

### `dcca-unknown-data-space`

*triage, firm; for vehicle decoders.* SELECT ReadBlock for a data space
the decoder does not know (200): eight NACKs.

Assumes: CV28 bit 7 (automatic logon) set. The scenario starts with
LOGON_ENABLE NOW on a fresh session ID, more than 1 above any the runner
used before, which RCN-218 7.1 says forces a fresh logon whatever the
decoder's stored state.

**dcca-unknown-data-space-01** LOGON_ENABLE NOW: ID15

- sends `FE FF $ZID $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW: every decoder not logged on answers
  with its unique ID
- RCN-218 4.1: ID15: 4-bit ID, 12-bit maker code, 32-bit unique ID

**dcca-unknown-data-space-02** SELECT ReadBlock space 200: eight ACKs or
eight NACKs (Rule 4 sits under GET_DATA_*, so it reads as applying to
the GET_DATA_START cutout, with the SELECT confirmed by ACKs; it can
also be read as the SELECT's own reply. Both are accepted here. A
decoder without data spaces may leave GET_DATA out entirely (3.4).
(U-34))

- sends `FE D$MH $ML $UID FE C8 $CRC`; window 1; advisory
- expects both channels `{ACK}{8}|{NACK}{8}`
- RCN-218 3.3: SELECT other than Read ShortInfo is confirmed with eight
  ACKs
- RCN-218 3.4: rule 4: a decoder that does not know a data space answers
  with eight NACKs

**dcca-unknown-data-space-03** GET_DATA_START: eight NACKs (Advisory
because 3.4 lets a decoder with no data spaces leave GET_DATA out, and
the clause can be read as applying to the SELECT cutout instead. (U-34))

- sends `FE 00`; window 1; advisory
- expects ch1 `{NACK}{2}`, ch2 `{NACK}{6}`
- RCN-218 3.4: rule 4: a decoder that does not know a data space answers
  with eight NACKs

**dcca-unknown-data-space-04** LOGON_ASSIGN temporary to the run
address: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN
- RCN-218 4.2: ID13 decoder state

### `dcca-writeblock-readonly`

*light, firm; for vehicle decoders.* A SELECT WriteBlock to data space
6, the product information, which is read-only: the decoder should
refuse it with eight NACKs. No data is sent after it.

Assumes: CV28 bit 7 (automatic logon) set. The scenario starts with a
LOGON_ENABLE on a fresh station and session ID, which RCN-218 7.1 says
forces a fresh logon whatever the decoder's stored state. Nothing can be
written: no SET_DATA follows, and space 6 is read-only by definition
(RCN-218 5.8).

**dcca-writeblock-readonly-01** LOGON_ENABLE NOW: ID15

- sends `FE FF $ZID $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW: every decoder not logged on answers
  with its unique ID

**dcca-writeblock-readonly-02** SELECT WriteBlock space 6, one byte:
eight NACKs (Advisory: a decoder that offers no WriteBlock at all
(ShortInfo byte 3 bit 2 clear) has no stated reply to the sub-command;
eight NACKs is the consistent one, and eight ACKs would be a fault only
if a write then succeeded, which this scenario does not try. (U-34))

- sends `FE D$MH $ML $UID FC 06 00 01 $CRC`; window 1; advisory
- expects both channels `{NACK}{8}`
- RCN-218 3.3.3: a space that is unknown, write-protected or not
  writable at all is answered with eight NACKs
- RCN-218 5.8: data space 6 is read-only

**dcca-writeblock-readonly-03** LOGON_ASSIGN temporary to the run
address: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

### `select-reserved`

*light, tentative; for vehicle decoders.* Tentative, U-10: what a SELECT
with the reserved sub-command 1111-1101 draws. No reply is defined.
Reading A: silence. Reading B: eight ACKs, as for any SELECT other than
Read ShortInfo. Reading C: eight NACKs, refused.

Assumes: CV28 bit 7 (automatic logon) set. The scenario starts with a
LOGON_ENABLE on a fresh station and session ID. The reserved SELECT is
sent three times, once per reading; it changes nothing. The closing
LOGON_ASSIGN leaves the decoder at its run address.

**select-reserved-01** LOGON_ENABLE NOW: ID15

- sends `FE FF $ZID $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW: every decoder not logged on answers
  with its unique ID

**select-reserved-02** SELECT 1111-1101: silence

- sends `FE D$MH $ML $UID FD $CRC`; window 1; optional, reading U-10
- expects silent, in every cutout of the window
- RCN-218 3.3: sub-command 1111-1101 reserved

**select-reserved-03** SELECT 1111-1101 again: eight ACKs

- sends `FE D$MH $ML $UID FD $CRC`; window 1; optional, reading U-10
- expects both channels `{ACK}{8}`
- RCN-218 3.3: a SELECT other than Read ShortInfo is confirmed with
  eight ACKs

**select-reserved-04** SELECT 1111-1101 once more: eight NACKs

- sends `FE D$MH $ML $UID FD $CRC`; window 1; optional, reading U-10
- expects both channels `{NACK}{8}`
- RCN-218 3.3.3: eight NACKs refuse a request

**select-reserved-05** LOGON_ASSIGN temporary to the run address: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory, always
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

## rcn-218/state

### `dcca-changecount`

*light, tentative; for vehicle decoders.* U-22: whether the ID13
changecount rises after a write to a CV no changeflag covers. Read it
from a LOGON_ASSIGN, write the benign CV, read it from the next assign,
restore, and read it once more.

Assumes: CV28 bit 7 (automatic logon) set. The scenario starts with a
LOGON_ENABLE on a fresh station and session ID, which RCN-218 7.1 says
forces a fresh logon whatever the decoder's stored state. The decoder
profile's benign_cv must accept any value from 0 to 255 and its value
must change nothing the decoder does; it is read twice first and always
written back. If the CV already holds 0x55, or the changecount stands at
0xFFF (a decoder in its factory state) or 0xFFE, the comparisons prove
nothing. Readings for U-22: A, the count moves on any CV change; B, only
on a change a changeflag covers.

**dcca-changecount-01** LOGON_ENABLE NOW: ID15

- sends `FE FF $ZID $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW: every decoder not logged on answers
  with its unique ID

**dcca-changecount-02** LOGON_ASSIGN temporary to the run address: ID13,
the changecount before

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`; captures `state:C1`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN
- RCN-218 4.2: ID13 carries the changeflags and the 12-bit changecount

**dcca-changecount-03** read the benign CV: its original value

- sends `$A $BRD 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:V`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**dcca-changecount-04** read the benign CV again: the same value

- sends `$A $BRD 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:V`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**dcca-changecount-05** byte write 0x55: answered with 0x55

- sends `$A $BWR 55` x2; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,55}{DG}*`
- RCN-217 5.1.2: a POM write is answered with the value after the write,
  and only with the new value

**dcca-changecount-06** LOGON_ASSIGN again: ID13 with a higher
changecount (Advisory under U-22: 4.2 says the counter is incremented on
every CV change, but introduces the flags as telling whether relevant
CVs changed, and the benign CV is covered by no flag. A count that did
not move is consistent with the second reading. The comparison is
numeric, so a wrap from 0xFFF is read as a fall.)

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; advisory, reading U-22
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`, and changecount gt $C1C
- RCN-218 4.2: on every change of a CV the changeflags are to be set and
  the counter incremented

**dcca-changecount-07** write the original value back: answered with it

- sends `$A $BWR $V` x2; window 10; mandatory, always
- expects ch2 `{DG}*{SYM:0,$V}{DG}*`
- RCN-217 5.1.2: a POM write is answered with the value after the write,
  and only with the new value

**dcca-changecount-08** LOGON_ASSIGN after the restore: ID13 with a
higher changecount again (Advisory as the step before. Compared with the
count before the first write, so that the step stands whatever the step
before found.)

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; advisory, reading U-22
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`, and changecount gt $C1C
- RCN-218 4.2: on every change of a CV the changeflags are to be set and
  the counter incremented

**dcca-changecount-09** LOGON_ASSIGN once more: ID13, the decoder at its
run address (Runs in any case so that the decoder is assigned at its run
address when the scenario ends; kept apart from the compare so that a
count that did not move is not reported as a restore that failed.)

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory, always
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

### `dcca-changeflags`

*light, firm; for vehicle decoders.* The changeflags of ID13: cleared by
Set decoder status once the station is recognised, and then reported
clear by the next LOGON_ASSIGN.

Assumes: CV28 bit 7 (automatic logon) set. The scenario starts with a
LOGON_ENABLE on a fresh station and session ID, which RCN-218 7.1 says
forces a fresh logon whatever the decoder's stored state. No CV is
written between the clear and the check, so no flag has a reason to be
set again. The decoder is not in the factory state: a decoder straight
from the box is right to report a changecount of 0xFFF (RCN-218 4.2),
and the last step would then show a deviation.

**dcca-changeflags-01** LOGON_ENABLE NOW: ID15

- sends `FE FF $ZID $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW: every decoder not logged on answers
  with its unique ID

**dcca-changeflags-02** LOGON_ASSIGN temporary to the run address: ID13,
the state before the clear

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`; captures `state:C0`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN
- RCN-218 4.2: ID13: changeflags, changecount, capabilities, CRC

**dcca-changeflags-03** SELECT Set decoder status, clear changeflags:
ID13 (After the LOGON_ASSIGN the station is recognised on either reading
of U-13.)

- sends `FE D$MH $ML $UID FB FF $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.3.4: 1111-1011 1111-1111 clears the changeflags; answered
  with ID13 in the next cutout
- RCN-218 4.2: the clear is accepted once the station is recognised; the
  decoder remembers which station cleared

**dcca-changeflags-04** LOGON_ASSIGN again: ID13 with every changeflag
clear (Advisory: F5, consist was active, and F1 to F4 are the decoder's
record of changes since the clear; nothing was changed here, but the
standard does not say a flag may not be set for another reason.
{SYM:13,00} is the identifier with EXT1 and EXT2, the eight flags, all
0. (U-37))

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; advisory, needs `SELECT
  Set decoder status, clear changeflags: ID13`
- expects ch1 `{SYM:13,00}`, ch2 `{CODE}{6}`; captures `state:C1`
- RCN-218 4.2: changeflags F0 to F7; F0 clear when this station did the
  last clear, F6 reserved 0

**dcca-changeflags-05** LOGON_ASSIGN once more: the changecount is not
the factory value 0xFFF (A third ID13 for the record, with the only
check the standard allows without a CV write: a decoder that has been
configured at all should not report the factory value 0xFFF. The
changecount is captured twice above as $C0C and $C1C for the vectors; a
comparison between them needs a write, which dcca-changecount does.)

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; advisory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`, and changecount ne FFF
- RCN-218 4.2: the changecount is incremented on every change; 0xFFF
  marks a factory-fresh decoder

### `dcca-clear-before-assign`

*light, tentative; for vehicle decoders.* U-13: whether a SELECT Set
decoder status that clears the changeflags is answered before any
LOGON_ASSIGN from this station. RCN-218 4.2 refuses the clear while the
station is "not yet recognised" without saying what makes it recognised.

Assumes: CV28 bit 7 (automatic logon) set. The scenario starts with
LOGON_ENABLE NOW on a fresh station and session ID, which RCN-218 7.1
says forces a fresh logon whatever the decoder's stored state, then a
SELECT Read ShortInfo so that the station has selected the decoder.
Readings for U-13: A, a LOGON_ENABLE and a SELECT make the station
recognised and the clear is answered with ID13; B, only a LOGON_ASSIGN
does and the clear is refused. No CV is written; the last step assigns
the run address in any case.

**dcca-clear-before-assign-01** LOGON_ENABLE NOW: ID15

- sends `FE FF $ZID $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW: every decoder not logged on answers
  with its unique ID
- RCN-218 4.1: ID15: 4-bit ID, 12-bit maker code, 32-bit unique ID

**dcca-clear-before-assign-02** SELECT Read ShortInfo: ShortInfo in the
next cutout (The channel 1 pattern takes bit 7 of byte 0 only: bit 6 is
reserved and is read two ways (U-11), which the advisory invariant on
that bit reports. This pattern does not check the CRC in byte 5.)

- sends `FE D$MH $ML $UID FF $CRC`; window 1; mandatory
- expects the pattern below (ch1)
- RCN-218 3.3.1: the decoder answers in the following cutout with
  ShortInfo
- RCN-218 5.1: ShortInfo, special format A: byte 0 bit 7 set

  ```text
  {SYM:8,*}|{SYM:9,*}|{SYM:10,*}|{SYM:11,*}|{SYM:12,*}|{SYM:13,*}|{SYM:14,*}|{SYM:15,*}
  ```

**dcca-clear-before-assign-03** SELECT Set decoder status before any
assign, clear changeflags: ID13 (Advisory (U-13): 4.2 refuses the clear
while the station is "not yet recognised", and the standard does not say
whether a LOGON_ENABLE and a SELECT from the station make it recognised,
or only a LOGON_ASSIGN. ID13 here is consistent with the first reading;
eight NACKs or silence with the second. dcca-select-shortinfo checks the
same command after a LOGON_ASSIGN, where both readings agree.)

- sends `FE D$MH $ML $UID FB FF $CRC`; window 1; advisory, reading U-13
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.3.4: answered in the cutout directly after with ID13,
  DecoderState
- RCN-218 4.2: a clear command is not accepted while the station is not
  yet recognised

**dcca-clear-before-assign-04** LOGON_ASSIGN temporary to the run
address: ID13 (Runs in any case so that the decoder is assigned at its
run address when the scenario ends.)

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory, always
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

### `dcca-station-check`

*light, firm; for vehicle decoders.* The check a station makes before
enabling DCC-A: SELECT ReadBlock to unique ID FFF FFFFFFFF, then
GET_DATA_START. No decoder may answer either.

Assumes: CV28 bit 7 (automatic logon) set. The scenario starts with
LOGON_ENABLE NOW on a fresh station and session ID, which RCN-218 7.1
says forces a fresh logon whatever the decoder's stored state. No
decoder is selected with ReadBlock in this session before the check.

**dcca-station-check-01** LOGON_ENABLE NOW: ID15

- sends `FE FF $ZID $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW: every decoder not logged on answers
  with its unique ID
- RCN-218 4.1: ID15: 4-bit ID, 12-bit maker code, 32-bit unique ID

**dcca-station-check-02** SELECT ReadBlock to unique ID FFF FFFFFFFF: no
reply

- sends `FE DF FF FF FF FF FF FE 00 $CRC`; window 1; mandatory
- expects silent, in every cutout of the window
- RCN-218 6.3: no RailCom reply may come to the check
- RCN-218 3.1: SELECT is answered only by the decoder whose unique ID it
  names

**dcca-station-check-03** GET_DATA_START after it: no reply

- sends `FE 00`; window 1; mandatory
- expects silent, in every cutout of the window
- RCN-218 6.3: no RailCom reply may come to the check

**dcca-station-check-04** LOGON_ASSIGN temporary to the run address:
ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN
- RCN-218 4.2: ID13 decoder state

### `dcca-station-flag`

*light, firm; for vehicle decoders.* Changeflag F0: after this station
clears the flags, a logon at a station with another ID must report F0
set, because the last clear was done elsewhere.

Assumes: CV28 bit 7 (automatic logon) set. The scenario starts with a
LOGON_ENABLE on a fresh station and session ID, which RCN-218 7.1 says
forces a fresh logon whatever the decoder's stored state; the runner's
second station ID is used for the change of station.

**dcca-station-flag-01** LOGON_ENABLE NOW from the first station: ID15

- sends `FE FF $ZID $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW: every decoder not logged on answers
  with its unique ID

**dcca-station-flag-02** LOGON_ASSIGN temporary to the run address: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-station-flag-03** SELECT Set decoder status at the first station,
clear changeflags: ID13

- sends `FE D$MH $ML $UID FB FF $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.3.4: clears the changeflags; answered with ID13
- RCN-218 4.2: the decoder remembers the station ID of the station that
  cleared

**dcca-station-flag-04** LOGON_ENABLE NOW from the second station: ID15

- sends `FE FF $ZID2 $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`
- RCN-218 7.1: a change of station at the next LOGON_ENABLE means a
  fresh logon

**dcca-station-flag-05** LOGON_ASSIGN at the second station: ID13 with
F0 set (Advisory: F0 is defined by the station ID the decoder stored at
the clear, and 4.2 does not say when the comparison is made; at the
LOGON_ASSIGN is the plain reading. (U-37))

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; advisory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`, and changeflags bits_set 01
- RCN-218 4.2: F0: the last clear of the changeflags was done at a
  station with another ID

## rcn-218/session

### `dcca-session-rules`

*light, firm; for vehicle decoders.* When an assigned decoder must log
on again: not for the same session, not required for a rise of 1 without
a power break, required for a rise of more than 1 and for a new station
ID.

Assumes: CV28 bit 7 (automatic logon) set. The scenario starts with
LOGON_ENABLE NOW on a fresh session ID, more than 1 above any the runner
used before, which RCN-218 7.1 says forces a fresh logon whatever the
decoder's stored state.

**dcca-session-rules-01** LOGON_ENABLE NOW, session S: ID15

- sends `FE FF $ZID $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW: every decoder not logged on answers
  with its unique ID
- RCN-218 4.1: ID15: 4-bit ID, 12-bit maker code, 32-bit unique ID

**dcca-session-rules-02** LOGON_ASSIGN temporary to the run address:
ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN
- RCN-218 4.2: ID13 decoder state

**dcca-session-rules-03** LOGON_ENABLE NOW, same station and session:
silent (The decoder was assigned two steps earlier and has not lost
power, so by 3.1 and 3.2 it does not answer. Advisory in this version.)

- sends `FE FF $ZID $S` x2; window 2; advisory
- expects silent, in every cutout of the window
- RCN-218 3.1: LOGON_ENABLE is evaluated only by a decoder not yet
  logged on
- RCN-218 3.2: NOW is answered by every decoder not yet logged on

**dcca-session-rules-04** LOGON_ENABLE NOW, session S+1, no power break:
silent (Read with 3.6, which asks the decoder to recognise any change of
session; 7.1 is the narrower rule. Silence is consistent with 7.1.)

- sends `FE FF $ZID $S1` x2; window 2; advisory
- expects silent, in every cutout of the window
- RCN-218 7.1: a re-logon is required for a rise of 1 only after a power
  break of 3 s or more

**dcca-session-rules-05** LOGON_ENABLE NOW, session S+3 (a rise of 2):
ID15

- sends `FE FF $ZID $S3`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 7.1: a change of the session ID by more than 1 requires a
  fresh logon

**dcca-session-rules-06** LOGON_ASSIGN temporary to the run address:
ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN
- RCN-218 4.2: ID13 decoder state

**dcca-session-rules-07** LOGON_ENABLE NOW, new station ID: ID15

- sends `FE FF $ZID2 $S3`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 7.1: a change of station requires a fresh logon

**dcca-session-rules-08** LOGON_ASSIGN under the new station ID: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN
- RCN-218 4.2: ID13 decoder state

### `dcca-station-series`

*full, firm; for vehicle decoders.* Twenty changes of station ID in a
row, the session unchanged, each followed by an assign: each new station
must draw a fresh logon.

Assumes: CV28 bit 7 (automatic logon) set. The scenario starts with a
LOGON_ENABLE on a fresh station and session ID, which RCN-218 7.1 says
forces a fresh logon whatever the decoder's stored state. The twenty
station IDs are fixed and differ from each other and from any the runner
draws, so each is a change from the one before. Each repeated step cites
its clause once; the second clause of the first assign (RCN-218 4.2, the
ID13 content) and of the first speed packet (RCN-217 5.2, a DCC-A
address in channel 1 like a basic one) holds for every repeat.

**dcca-station-series-01** LOGON_ENABLE NOW: ID15

- sends `FE FF $ZID $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW: every decoder not logged on answers
  with its unique ID

**dcca-station-series-02** LOGON_ASSIGN temporary to the run address:
ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN
- RCN-218 4.2: ID13 decoder state

**dcca-station-series-03** LOGON_ENABLE NOW from new station 1111, same
session: ID15

- sends `FE FF 11 11 $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`
- RCN-218 7.1: a decoder that sees a change of station at LOGON_ENABLE
  must log on again

**dcca-station-series-04** LOGON_ASSIGN under station 1111: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-station-series-05** LOGON_ENABLE NOW from new station 1222, same
session: ID15

- sends `FE FF 12 22 $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`
- RCN-218 7.1: a decoder that sees a change of station at LOGON_ENABLE
  must log on again

**dcca-station-series-06** LOGON_ASSIGN under station 1222: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-station-series-07** LOGON_ENABLE NOW from new station 1333, same
session: ID15

- sends `FE FF 13 33 $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`
- RCN-218 7.1: a decoder that sees a change of station at LOGON_ENABLE
  must log on again

**dcca-station-series-08** LOGON_ASSIGN under station 1333: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-station-series-09** LOGON_ENABLE NOW from new station 1444, same
session: ID15

- sends `FE FF 14 44 $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`
- RCN-218 7.1: a decoder that sees a change of station at LOGON_ENABLE
  must log on again

**dcca-station-series-10** LOGON_ASSIGN under station 1444: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-station-series-11** LOGON_ENABLE NOW from new station 1555, same
session: ID15

- sends `FE FF 15 55 $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`
- RCN-218 7.1: a decoder that sees a change of station at LOGON_ENABLE
  must log on again

**dcca-station-series-12** LOGON_ASSIGN under station 1555: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-station-series-13** LOGON_ENABLE NOW from new station 1666, same
session: ID15

- sends `FE FF 16 66 $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`
- RCN-218 7.1: a decoder that sees a change of station at LOGON_ENABLE
  must log on again

**dcca-station-series-14** LOGON_ASSIGN under station 1666: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-station-series-15** LOGON_ENABLE NOW from new station 1777, same
session: ID15

- sends `FE FF 17 77 $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`
- RCN-218 7.1: a decoder that sees a change of station at LOGON_ENABLE
  must log on again

**dcca-station-series-16** LOGON_ASSIGN under station 1777: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-station-series-17** LOGON_ENABLE NOW from new station 1888, same
session: ID15

- sends `FE FF 18 88 $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`
- RCN-218 7.1: a decoder that sees a change of station at LOGON_ENABLE
  must log on again

**dcca-station-series-18** LOGON_ASSIGN under station 1888: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-station-series-19** LOGON_ENABLE NOW from new station 1999, same
session: ID15

- sends `FE FF 19 99 $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`
- RCN-218 7.1: a decoder that sees a change of station at LOGON_ENABLE
  must log on again

**dcca-station-series-20** LOGON_ASSIGN under station 1999: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-station-series-21** LOGON_ENABLE NOW from new station 1AAA, same
session: ID15

- sends `FE FF 1A AA $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`
- RCN-218 7.1: a decoder that sees a change of station at LOGON_ENABLE
  must log on again

**dcca-station-series-22** LOGON_ASSIGN under station 1AAA: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-station-series-23** LOGON_ENABLE NOW from new station 1BBB, same
session: ID15

- sends `FE FF 1B BB $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`
- RCN-218 7.1: a decoder that sees a change of station at LOGON_ENABLE
  must log on again

**dcca-station-series-24** LOGON_ASSIGN under station 1BBB: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-station-series-25** LOGON_ENABLE NOW from new station 1CCC, same
session: ID15

- sends `FE FF 1C CC $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`
- RCN-218 7.1: a decoder that sees a change of station at LOGON_ENABLE
  must log on again

**dcca-station-series-26** LOGON_ASSIGN under station 1CCC: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-station-series-27** LOGON_ENABLE NOW from new station 1DDD, same
session: ID15

- sends `FE FF 1D DD $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`
- RCN-218 7.1: a decoder that sees a change of station at LOGON_ENABLE
  must log on again

**dcca-station-series-28** LOGON_ASSIGN under station 1DDD: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-station-series-29** LOGON_ENABLE NOW from new station 1EEE, same
session: ID15

- sends `FE FF 1E EE $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`
- RCN-218 7.1: a decoder that sees a change of station at LOGON_ENABLE
  must log on again

**dcca-station-series-30** LOGON_ASSIGN under station 1EEE: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-station-series-31** LOGON_ENABLE NOW from new station 1FFF, same
session: ID15

- sends `FE FF 1F FF $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`
- RCN-218 7.1: a decoder that sees a change of station at LOGON_ENABLE
  must log on again

**dcca-station-series-32** LOGON_ASSIGN under station 1FFF: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-station-series-33** LOGON_ENABLE NOW from new station 2110, same
session: ID15

- sends `FE FF 21 10 $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`
- RCN-218 7.1: a decoder that sees a change of station at LOGON_ENABLE
  must log on again

**dcca-station-series-34** LOGON_ASSIGN under station 2110: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-station-series-35** LOGON_ENABLE NOW from new station 2221, same
session: ID15

- sends `FE FF 22 21 $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`
- RCN-218 7.1: a decoder that sees a change of station at LOGON_ENABLE
  must log on again

**dcca-station-series-36** LOGON_ASSIGN under station 2221: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-station-series-37** LOGON_ENABLE NOW from new station 2332, same
session: ID15

- sends `FE FF 23 32 $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`
- RCN-218 7.1: a decoder that sees a change of station at LOGON_ENABLE
  must log on again

**dcca-station-series-38** LOGON_ASSIGN under station 2332: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-station-series-39** LOGON_ENABLE NOW from new station 2443, same
session: ID15

- sends `FE FF 24 43 $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`
- RCN-218 7.1: a decoder that sees a change of station at LOGON_ENABLE
  must log on again

**dcca-station-series-40** LOGON_ASSIGN under station 2443: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**dcca-station-series-41** LOGON_ENABLE NOW from new station 2554, same
session: ID15

- sends `FE FF 25 54 $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`
- RCN-218 7.1: a decoder that sees a change of station at LOGON_ENABLE
  must log on again

**dcca-station-series-42** LOGON_ASSIGN under station 2554: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

### `session-wrap`

*light, tentative; for vehicle decoders.* Tentative, U-20: the session
rules at the edges. RCN-218 7.1 covers a rise of 1 and a change of more
than 1, not a wrap from 0xFF to 0x00 nor a fall of 1. Logged on at
session 0xFF, the decoder sees LOGON_ENABLE with session 0x00, then
0xFE.

Assumes: CV28 bit 7 (automatic logon) set. The station ID is fresh for
the scenario, so the first LOGON_ENABLE at session 0xFF draws a logon
whatever the decoder stored. The fall of 1 is clean only if the wrap
drew no logon: a decoder that logged on at 0x00 sees 0xFE as a change of
2, which 7.1 settles. Nothing is written; each LOGON_ENABLE is followed
by a LOGON_ASSIGN so that the decoder is at its run address.

**session-wrap-01** LOGON_ENABLE NOW at session 0xFF: ID15

- sends `FE FF $ZID FF`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW: every decoder not logged on answers
  with its unique ID

**session-wrap-02** LOGON_ASSIGN temporary to the run address: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**session-wrap-03** LOGON_ENABLE NOW at session 0x00, the wrap: ID15 or
silence

- sends `FE FF $ZID 00`; window 1; optional, reading U-20
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`
- RCN-218 7.1: a session ID changed by more than 1 forces a new logon; a
  rise of 1 without a power break does not

**session-wrap-04** LOGON_ASSIGN after the wrap: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory, always
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**session-wrap-05** LOGON_ENABLE NOW at session 0xFE, a fall of 1: ID15
or silence (Read with the wrap step: if that drew a logon the session is
0x00 here and 0xFE is a change of 2, not a fall of 1.)

- sends `FE FF $ZID FE`; window 1; optional, reading U-20
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`
- RCN-218 7.1: session change by more than 1 forces a logon; a rise of 1
  does not; a fall is not covered

**session-wrap-06** LOGON_ASSIGN after the fall: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory, always
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

### `stored-session`

*light, tentative; for vehicle decoders.* Tentative, U-06: which option
of RCN-218 7.1 a decoder takes after a power break with station and
session unchanged. 7.1 says a decoder that recognises the station and
finds the session unchanged "can" continue at its DCC-A address, so both
replies are allowed. After a 4 s power cut the same LOGON_ENABLE is
sent. Reading A: silence, the decoder continues. Reading B: ID15, the
decoder logs on again.

Assumes: CV28 bit 7 (automatic logon) set. The scenario starts with a
LOGON_ENABLE on a fresh station and session ID and assigns the run
address, then cuts the track power for 4 s, longer than the 3 s 7.1
names, so the decoder has restarted, and waits until the decoder answers
a speed packet again before the LOGON_ENABLE. The loco stops for the
cut. Nothing is written; the closing LOGON_ASSIGN leaves the decoder at
its run address either way. CV28 bits 0 and 1 set (both channels on).

**stored-session-01** LOGON_ENABLE NOW: ID15

- sends `FE FF $ZID $S`; window 1; mandatory
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW: every decoder not logged on answers
  with its unique ID

**stored-session-02** LOGON_ASSIGN temporary to the run address: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

**stored-session-03** after a 4 s power cut, a speed packet: the decoder
is up again, address in channel 1 (Advisory: a decoder that restarts on
a DCC-A layout must wait for a LOGON_ENABLE (RCN-218 7.1, 3.6), and no
clause says whether it sends an address in channel 1 while it waits.
Whether the decoder takes the layout for a DCC-A layout depends on the
station's packet signature of RCN-218 1.3, which a scenario does not
control. The decoder takes a while to start after power returns (one was
silent for more than 60 cutouts after a 4 s cut), so the step waits for
the address; the loco restarts here.)

- sends `$A $SPD` x2, after 4000 ms with track power off; window 400;
  advisory
- expects ch1 `{SYM:1,$ADR1}|{SYM:2,$ADR2}`
- RCN-217 5.2: the active address in channel 1
- RCN-218 7.1: a restart after 3 s or more off the track

**stored-session-04** LOGON_ENABLE NOW with the same station and session
after the cut: ID15 or silence

- sends `FE FF $ZID $S`; window 2; optional, reading U-06
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`
- RCN-218 7.1: same station and session: the decoder can carry on with
  the DCC-A address it knows
- RCN-218 3.6: the decoder stores station ID and session to recognise a
  change of either

**stored-session-05** LOGON_ASSIGN temporary to the run address: ID13

- sends `FE E$MH $ML $UID $AT $CRC`; window 1; mandatory, always
- expects ch1 `{SYM:13,*}`, ch2 `{CODE}{6}`
- RCN-218 3.6: the decoder answers in the cutout directly after
  LOGON_ASSIGN

## rcn-225/cv-page

### `capability-page`

*light, firm; for vehicle decoders.* The read-only page CV31 = 0, CV32 =
254, which describes what a decoder supports, read through XPOM: bytes
0, 16, 17, 32 and 33 are recorded (among them combined drive packets,
the short-form pair writes, XPOM and POM on ID 12). The reserved bits
are recorded, not judged (U-26).

Assumes: Read only, no CV written. The page is defined in RCN-225 2.1
under CV31 and CV32; its bytes are recorded in the vectors so that the
support bits can be read off later. Three sequence numbers are used so
that no read is taken for a repeat of another (RCN-217 5.6).

**capability-page-01** XPOM read page 254 bytes 0 to 3, SS = 0: byte 0
recorded (Optional because XPOM is, and a decoder need not implement the
page: an ACK then NACK, or no XPOM reply, is ABSENT. Bit 0 should agree
with ID13 capability bit 19; not compared here. The reserved bits are
recorded, not judged: RCN-225 2.1 does not say that a reserved bit reads
0 (U-26).)

- sends `$A E4 00 FE 00`; window 10; optional
- expects ch2 `{DG}*{SYM:8,*}{CODE}{4}{DG}*`
- RCN-225 2.1: page 254 byte 0: bit 0 = speed, direction and functions
  packet supported; bits 1 to 7 reserved
- RCN-214 4: XPOM 24-bit address: CV31, CV32, then the CV within the
  page

**capability-page-02** XPOM read page 254 bytes 16 to 19, SS = 1: bytes
16 and 17 recorded (Byte 17 is the second byte of the reply and is
recorded. Its bit 1, POM answered on ID 12, is new in the 2026 edition
and no RCN-217 text yet says what that reply looks like (coverage.md, U
list). RCN-225 prints the CV31/32 short form as 1111-0100, the CV17/18
code; 1111-0101 is meant. The reserved bits are recorded, not judged:
RCN-225 2.1 does not say that a reserved bit reads 0 (U-26).)

- sends `$A E5 00 FE 10`; window 10; optional
- expects ch2 `{DG}*{SYM:9,*}{CODE}{4}{DG}*`
- RCN-225 2.1: page 254 byte 16 bits 0-1 short-form writes, bits 2-7
  reserved; byte 17 bit 0 XPOM, bit 1 POM on ID 12

**capability-page-03** XPOM read page 254 bytes 32 to 35, SS = 2: bytes
32 and 33 recorded (Byte 33, the CV96 mask, is the second byte of the
reply and is recorded; its bit 0 is always 0 and is not checked
separately. The reserved bits are recorded, not judged: RCN-225 2.1 does
not say that a reserved bit reads 0 (U-26).)

- sends `$A E6 00 FE 20`; window 10; optional
- expects ch2 `{DG}*{SYM:10,*}{CODE}{4}{DG}*`
- RCN-225 2.1: page 254: byte 33 is the mask of function-mapping kinds
  CV96 accepts; all other bytes reserved

### `capability-page-pom`

*light, firm; for vehicle decoders.* The capability page CV31 = 0, CV32
= 254 read through the window by POM: bytes 0, 16, 17 and 33 with their
reserved bits clear, and a write to it refused. CV31 and CV32 are read
first and written back unless they still hold their original values.

Assumes: CV31 and CV32 are read twice first and written back with two
POM writes each, even after a failed step, unless the second of two
reads just before the write shows the original value still there; if
either cannot be read, nothing is written. The write to the page is of
0xFF to byte 0, which RCN-225 says can only be read; a decoder that took
it would have its capability byte wrong, which the vector shows, and the
page is defined read-only so nothing is written back. The page is
optional, so its reads are optional.

**capability-page-pom-01** read CV31: its original value (Advisory:
RCN-225 marks CV31 and CV32 optional (type O), though RCN-217 4.2.4
marks RailCom block bytes mandatory that only they or XPOM reach (U-39).
On a decoder without the CV the scenario stops here and nothing is
written.)

- sends `$A E4 1E 00`; window 10; advisory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:P31`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**capability-page-pom-02** read CV31 again: the same value (Advisory:
RCN-225 marks CV31 and CV32 optional (type O), though RCN-217 4.2.4
marks RailCom block bytes mandatory that only they or XPOM reach (U-39).
On a decoder without the CV the scenario stops here and nothing is
written.)

- sends `$A E4 1E 00`; window 10; advisory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:P31`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**capability-page-pom-03** read CV32: its original value (Advisory:
RCN-225 marks CV31 and CV32 optional (type O), though RCN-217 4.2.4
marks RailCom block bytes mandatory that only they or XPOM reach (U-39).
On a decoder without the CV the scenario stops here and nothing is
written.)

- sends `$A E4 1F 00`; window 10; advisory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:P32`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**capability-page-pom-04** read CV32 again: the same value (Advisory:
RCN-225 marks CV31 and CV32 optional (type O), though RCN-217 4.2.4
marks RailCom block bytes mandatory that only they or XPOM reach (U-39).
On a decoder without the CV the scenario stops here and nothing is
written.)

- sends `$A E4 1F 00`; window 10; advisory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:P32`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**capability-page-pom-05** POM write CV31 = 0: answered with 0
(Optional: RCN-225 2.1 lets a decoder that needs only one block of 256
bytes fix CV31 and CV32 and make them read-only, and such a decoder
refuses this write. The read-back steps after the pointer writes decide
whether the page the decoder holds is the page this scenario needs.)

- sends `$A EC 1E 00` x2; window 10; optional
- expects ch2 `{DG}*{SYM:0,00}{DG}*`
- RCN-217 5.1.2: a POM write is answered with the value after the write,
  and only with the new value
- RCN-225 2.1: a decoder that needs only one block of 256 bytes has CV31
  and CV32 set to fixed values and read-only

**capability-page-pom-06** POM write CV32 = 254: answered with 254
(Optional: RCN-225 2.1 lets a decoder that needs only one block of 256
bytes fix CV31 and CV32 and make them read-only, and such a decoder
refuses this write. The read-back steps after the pointer writes decide
whether the page the decoder holds is the page this scenario needs.)

- sends `$A EC 1F FE` x2; window 10; optional
- expects ch2 `{DG}*{SYM:0,FE}{DG}*`
- RCN-217 5.1.2: a POM write is answered with the value after the write,
  and only with the new value
- RCN-225 2.1: a decoder that needs only one block of 256 bytes has CV31
  and CV32 set to fixed values and read-only

**capability-page-pom-15** read CV31 back: the pointer holds 0
(Optional: a decoder with a fixed page pointer (RCN-225 2.1) may hold
another page; the steps that go through the page are then not run.)

- sends `$A E4 1E 00`; window 10; optional
- expects ch2 `{DG}*{SYM:0,00}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**capability-page-pom-16** read CV32 back: the pointer holds 254
(Optional: a decoder with a fixed page pointer (RCN-225 2.1) may hold
another page; the steps that go through the page are then not run.)

- sends `$A E4 1F 00`; window 10; optional, needs `read CV31 back: the
  pointer holds 0`
- expects ch2 `{DG}*{SYM:0,FE}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**capability-page-pom-07** page byte 0 (CV257): combined drive commands
(The reserved bits are recorded, not judged: RCN-225 2.1 does not say
that a reserved bit reads 0 (U-26).)

- sends `$A E5 00 00`; window 10; optional, needs `read CV32 back: the
  pointer holds 254`
- expects ch2 `{DG}*{SYM:0,*}{DG}*`
- RCN-225 2.1: page 254 byte 0: bit 0 the combined command, bits 1-7
  reserved

**capability-page-pom-08** page byte 16 (CV273): short-form writes (The
reserved bits are recorded, not judged: RCN-225 2.1 does not say that a
reserved bit reads 0 (U-26).)

- sends `$A E5 10 00`; window 10; optional, needs `read CV32 back: the
  pointer holds 254`
- expects ch2 `{DG}*{SYM:0,*}{DG}*`
- RCN-225 2.1: byte 16: bit 0 the CV17/18 short form, bit 1 the CV31/32
  short form; bits 2 to 7 reserved

**capability-page-pom-09** page byte 17 (CV274): XPOM and POM on ID 12
(The reserved bits are recorded, not judged: RCN-225 2.1 does not say
that a reserved bit reads 0 (U-26).)

- sends `$A E5 11 00`; window 10; optional, needs `read CV32 back: the
  pointer holds 254`
- expects ch2 `{DG}*{SYM:0,*}{DG}*`
- RCN-225 2.1: byte 17: bit 0 XPOM, bit 1 POM on ID 12; bits 2 to 7
  reserved

**capability-page-pom-10** page byte 33 (CV290): function mapping kinds,
bit 0 clear

- sends `$A E5 21 00`; window 10; optional, needs `read CV32 back: the
  pointer holds 254`
- expects ch2 `{DG}*{SYM:0,*}{DG}*`, and pom bits_clear 01
- RCN-225 2.1: byte 33: the mask of values CV96 may take; bit 0 is
  always 0

**capability-page-pom-11** POM write 0xFF to page byte 0: not answered
with 0xFF (Advisory because the page itself is optional: a decoder
without it answers ACK then NACK or nothing. A decoder with the page
that answers 0xFF took a write to a read-only page.)

- sends `$A ED 00 FF` x2; window 10; advisory, needs `read CV32 back:
  the pointer holds 254`
- expects ch2 `{DG}*{SYM:0,!FF}{DG}*|{ACK}+{NACK}`
- RCN-225 2.1: the page can only be read
- RCN-217 5.1.2: the reply carries the CV value after the write, not the
  value sent

**capability-page-pom-12** page byte 0 read back: not 0xFF

- sends `$A E5 00 00`; window 10; advisory, needs `read CV32 back: the
  pointer holds 254`
- expects ch2 `{DG}*{SYM:0,!FF}{DG}*|{ACK}+{NACK}`
- RCN-225 2.1: the page can only be read

**capability-page-pom-17** CV31 before the restore: a first read, to
take in a late reply (Not judged. A POM value may come late, in the
window of the next read. This read takes in a late value of an earlier
read, so that the read after it can only show this CV.)

- sends `$A E4 1E 00`; window 10; optional, always
- expects ch2 `{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**capability-page-pom-19** CV31 before the restore, read again: still
its original value (The read before this one is of the same CV, so the
value seen here is this CV's, late or not. When it is the original value
the write back is not sent, which is the case on a decoder with a fixed
page pointer (RCN-225 2.1). In every other case, another value, ACK then
NACK or no reply, the write back is sent.)

- sends `$A E4 1E 00`; window 10; optional, always
- expects ch2 `{DG}*{SYM:0,$P31}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**capability-page-pom-13** write CV31 back: answered with its original
value

- sends `$A EC 1E $P31` x2; window 10; mandatory, always, unless `CV31
  before the restore, read again: still its original value`
- expects ch2 `{DG}*{SYM:0,$P31}{DG}*`
- RCN-217 5.1.2: a POM write is answered with the value after the write,
  and only with the new value

**capability-page-pom-18** CV32 before the restore: a first read, to
take in a late reply (Not judged. A POM value may come late, in the
window of the next read. This read takes in a late value of an earlier
read, so that the read after it can only show this CV.)

- sends `$A E4 1F 00`; window 10; optional, always
- expects ch2 `{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**capability-page-pom-20** CV32 before the restore, read again: still
its original value (The read before this one is of the same CV, so the
value seen here is this CV's, late or not. When it is the original value
the write back is not sent, which is the case on a decoder with a fixed
page pointer (RCN-225 2.1). In every other case, another value, ACK then
NACK or no reply, the write back is sent.)

- sends `$A E4 1F 00`; window 10; optional, always
- expects ch2 `{DG}*{SYM:0,$P32}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**capability-page-pom-14** write CV32 back: answered with its original
value

- sends `$A EC 1F $P32` x2; window 10; mandatory, always, unless `CV32
  before the restore, read again: still its original value`
- expects ch2 `{DG}*{SYM:0,$P32}{DG}*`
- RCN-217 5.1.2: a POM write is answered with the value after the write,
  and only with the new value

### `paging-window`

*light, tentative; for vehicle decoders.* U-23: whether CV257 on page
CV31 = 0, CV32 = 0 reads as CV1, as "corresponds to CVs 1 to 256"
suggests, or the page only defines the number space. CV31 and CV32 are
read first and written back unless they still hold their original
values.

Assumes: CV31 and CV32 are read twice first and written back with two
POM writes each, even after a failed step, unless the second of two
reads just before the write shows the original value still there; if
either cannot be read, nothing is written. Only the pointer is written.
CV1 is read for the comparison and not written. Readings for U-23: A,
CV257 reads as CV1; B, the page is a definition of the number space
only.

**paging-window-01** read CV31: its original value (Advisory: RCN-225
marks CV31 and CV32 optional (type O), though RCN-217 4.2.4 marks
RailCom block bytes mandatory that only they or XPOM reach (U-39). On a
decoder without the CV the scenario stops here and nothing is written.)

- sends `$A E4 1E 00`; window 10; advisory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:P31`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**paging-window-02** read CV31 again: the same value (Advisory: RCN-225
marks CV31 and CV32 optional (type O), though RCN-217 4.2.4 marks
RailCom block bytes mandatory that only they or XPOM reach (U-39). On a
decoder without the CV the scenario stops here and nothing is written.)

- sends `$A E4 1E 00`; window 10; advisory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:P31`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**paging-window-03** read CV32: its original value (Advisory: RCN-225
marks CV31 and CV32 optional (type O), though RCN-217 4.2.4 marks
RailCom block bytes mandatory that only they or XPOM reach (U-39). On a
decoder without the CV the scenario stops here and nothing is written.)

- sends `$A E4 1F 00`; window 10; advisory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:P32`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**paging-window-04** read CV32 again: the same value (Advisory: RCN-225
marks CV31 and CV32 optional (type O), though RCN-217 4.2.4 marks
RailCom block bytes mandatory that only they or XPOM reach (U-39). On a
decoder without the CV the scenario stops here and nothing is written.)

- sends `$A E4 1F 00`; window 10; advisory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:P32`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**paging-window-05** read CV1: the short address

- sends `$A E4 00 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:C1`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**paging-window-06** POM write CV31 = 0: answered with 0 (Optional:
RCN-225 2.1 lets a decoder that needs only one block of 256 bytes fix
CV31 and CV32 and make them read-only, and such a decoder refuses this
write. The read-back steps after the pointer writes decide whether the
page the decoder holds is the page this scenario needs.)

- sends `$A EC 1E 00` x2; window 10; optional
- expects ch2 `{DG}*{SYM:0,00}{DG}*`
- RCN-217 5.1.2: a POM write is answered with the value after the write,
  and only with the new value
- RCN-225 2.1: a decoder that needs only one block of 256 bytes has CV31
  and CV32 set to fixed values and read-only

**paging-window-07** POM write CV32 = 0: answered with 0 (Optional:
RCN-225 2.1 lets a decoder that needs only one block of 256 bytes fix
CV31 and CV32 and make them read-only, and such a decoder refuses this
write. The read-back steps after the pointer writes decide whether the
page the decoder holds is the page this scenario needs.)

- sends `$A EC 1F 00` x2; window 10; optional
- expects ch2 `{DG}*{SYM:0,00}{DG}*`
- RCN-217 5.1.2: a POM write is answered with the value after the write,
  and only with the new value
- RCN-225 2.1: a decoder that needs only one block of 256 bytes has CV31
  and CV32 set to fixed values and read-only

**paging-window-11** read CV31 back: the pointer holds 0 (Optional: a
decoder with a fixed page pointer (RCN-225 2.1) may hold another page;
the steps that go through the page are then not run.)

- sends `$A E4 1E 00`; window 10; optional
- expects ch2 `{DG}*{SYM:0,00}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**paging-window-12** read CV32 back: the pointer holds 0 (Optional: a
decoder with a fixed page pointer (RCN-225 2.1) may hold another page;
the steps that go through the page are then not run.)

- sends `$A E4 1F 00`; window 10; optional, needs `read CV31 back: the
  pointer holds 0`
- expects ch2 `{DG}*{SYM:0,00}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**paging-window-08** read CV257 on page 0, 0: the value of CV1 (Advisory
under U-23: "corresponds to" (entspricht) does not say in so many words
that CV257 must read as CV1 through the window; a decoder that answers
ACK then NACK, or another value, is consistent with reading the page as
a definition of the number space only.)

- sends `$A E5 00 00`; window 10; advisory, needs `read CV32 back: the
  pointer holds 0`, reading U-23
- expects ch2 `{DG}*{SYM:0,$C1}{DG}*`
- RCN-225 2.1: the page selected with CV31 = 0 and CV32 = 0 corresponds
  to CVs 1 to 256
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**paging-window-13** CV31 before the restore: a first read, to take in a
late reply (Not judged. A POM value may come late, in the window of the
next read. This read takes in a late value of an earlier read, so that
the read after it can only show this CV.)

- sends `$A E4 1E 00`; window 10; optional, always
- expects ch2 `{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**paging-window-15** CV31 before the restore, read again: still its
original value (The read before this one is of the same CV, so the value
seen here is this CV's, late or not. When it is the original value the
write back is not sent, which is the case on a decoder with a fixed page
pointer (RCN-225 2.1). In every other case, another value, ACK then NACK
or no reply, the write back is sent.)

- sends `$A E4 1E 00`; window 10; optional, always
- expects ch2 `{DG}*{SYM:0,$P31}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**paging-window-09** write CV31 back: answered with its original value

- sends `$A EC 1E $P31` x2; window 10; mandatory, always, unless `CV31
  before the restore, read again: still its original value`
- expects ch2 `{DG}*{SYM:0,$P31}{DG}*`
- RCN-217 5.1.2: a POM write is answered with the value after the write,
  and only with the new value

**paging-window-14** CV32 before the restore: a first read, to take in a
late reply (Not judged. A POM value may come late, in the window of the
next read. This read takes in a late value of an earlier read, so that
the read after it can only show this CV.)

- sends `$A E4 1F 00`; window 10; optional, always
- expects ch2 `{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**paging-window-16** CV32 before the restore, read again: still its
original value (The read before this one is of the same CV, so the value
seen here is this CV's, late or not. When it is the original value the
write back is not sent, which is the case on a decoder with a fixed page
pointer (RCN-225 2.1). In every other case, another value, ACK then NACK
or no reply, the write back is sent.)

- sends `$A E4 1F 00`; window 10; optional, always
- expects ch2 `{DG}*{SYM:0,$P32}{DG}*`
- RCN-217 5.1.1: a POM read is answered with ID 0 and the value, perhaps
  in a later cutout

**paging-window-10** write CV32 back: answered with its original value

- sends `$A EC 1F $P32` x2; window 10; mandatory, always, unless `CV32
  before the restore, read again: still its original value`
- expects ch2 `{DG}*{SYM:0,$P32}{DG}*`
- RCN-217 5.1.2: a POM write is answered with the value after the write,
  and only with the new value

## rcn-225/identity

### `identify`

*light, firm; for vehicle decoders.* What the quick start learns about
the decoder before a run: CV8 and CV7 (maker and version), CV1 or CV17
and CV18 (the address as stored), CV28 (RailCom configuration) and the
DCC-A decoder ID from a LOGON_ENABLE; then a power cycle.

Assumes: Read only; nothing is written. The quick start runs this
scenario first and leaves it out of the suite that follows: the values
it captures name the results folder (CV8 as the maker), set the facts
cv28_bit2, cv28_bit3 and cv28_bit4 from CV28, and give the decoder ID
the DCC-A scenarios need. Only CV8 is mandatory: with no reply to it
there is no decoder at the address, RailCom is off (CV29 bit 3) or the
address is wrong, and the scenario stops. The other reads are optional
and a missing value leaves its step ABSENT. CV1, CV17 and CV18 are all
read whatever the run address, and the quick start reports a stored
address that differs from the one the decoder answered at. The
LOGON_ENABLE makes one decoder stop sending channel 1 until its next
power-up, so the last step cuts track power for two seconds and waits
for channel 1 to come back; in a run of the whole set this scenario
sorts last, so its power cut ends the run.

**identify-01** read CV8: manufacturer ID

- sends `$A E4 07 00`; window 10; mandatory
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:C8`
- RCN-225 CV8: manufacturer ID, mandatory
- RCN-217 5.1: POM read answered with ID 0 and the value

**identify-02** read CV7: manufacturer version number

- sends `$A E4 06 00`; window 10; optional
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:C7`
- RCN-225 CV7: manufacturer version number
- RCN-217 5.1: POM read answered with ID 0 and the value

**identify-03** read CV1: basic address

- sends `$A E4 00 00`; window 10; optional
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:C1`
- RCN-225 CV1: basic (short) address
- RCN-217 5.1: POM read answered with ID 0 and the value

**identify-04** read CV17: extended address, high byte

- sends `$A E4 10 00`; window 10; optional
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:C17`
- RCN-225 CV17: extended (long) address, high byte
- RCN-217 5.1: POM read answered with ID 0 and the value

**identify-05** read CV18: extended address, low byte

- sends `$A E4 11 00`; window 10; optional
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:C18`
- RCN-225 CV18: extended (long) address, low byte
- RCN-217 5.1: POM read answered with ID 0 and the value

**identify-06** read CV28: RailCom configuration

- sends `$A E4 1B 00`; window 10; optional
- expects ch2 `{DG}*{SYM:0,*}{DG}*`; captures `cv:C28`
- RCN-225 CV28: RailCom configuration bits
- RCN-217 5.1: POM read answered with ID 0 and the value

**identify-07** LOGON_ENABLE NOW: ID15 with the decoder ID (Optional
here because a decoder without DCC-A sends nothing, which is no fault;
the DCC-A scenarios are then not run.)

- sends `FE FF $ZID $S`; window 1; optional
- expects ch1 `{SYM:15,*}`, ch2 `{CODE}{6}`; captures `did`
- RCN-218 3.2: LOGON_ENABLE NOW: every decoder not logged on answers
  with its unique ID

**identify-08** speed packet after a two-second power cut: channel 1
back (The power cut is the point: it undoes what the LOGON_ENABLE
changed in one decoder. A decoder still starting up answers nothing in
the window, which is no fault; the quick start waits on for it.)

- sends `$A $SPD`, after 2000 ms with track power off; window 20;
  optional
- expects ch1 `{SYM:1,*}|{SYM:2,*}`
- RCN-217 5.2: channel 1 carries ADR1 or ADR2 after a packet to the
  decoder
