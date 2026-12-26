# Stadtbahn announcement schema

This is a recording inventory and announcement contract. The simulator announces each Stadtbahn stop at 75% of the way there; the code is in `src/features/announcements/`, the Stuttgart rules in `src/cities/stuttgartAnnouncements.ts`. A sentence whose clips are not all in the asset manifest is spoken by the browser's own voice, so adding the missing `phrase.*` recordings to the manifest is enough to switch it to the recorded voice. All catalog clips have `status: "script"`; they are texts to record with the approved female voice. There are no audio URLs or provider credentials in this catalog.

Generated recordings for the 878 station-name, line-label and transport-term IDs are listed in [the asset manifest](../../public/audio/stuttgart/stadtbahn/manifest.json). These MP3 assets use the same saved female voice as the approved Hauptbahnhof sample. Their status is `generated-draft`, pending listening and pronunciation review. The manifest includes language, category, duration and source timing; the script catalog remains the source of the requested wording. Sentence phrases are outside this recording batch.

## Recording inventory

[stuttgart-clip-catalog.json](stuttgart-clip-catalog.json) contains every distinct Stadtbahn stop name and line label in the bundled route snapshot:

| Group | Entries |
| --- | ---: |
| Stadtbahn station names, German | 203 |
| Station names, English | 2 |
| Stadtbahn lines | 16 |
| Bus labels, wider VVS network | 619 |
| Purely numeric bus labels, included above | 403 |
| S-Bahn lines | 8 |
| Zahnradbahn / Seilbahn lines | 10 / 20 |

The U-line labels are **U1, U2, U3, U4, U5, U6, U7, U8, U9, U11, U12, U13, U14, U15, U16, U19**. The snapshot has no U10, U17 or U18. Zahnradbahn line 10 and Seilbahn line 20 have separate mode namespaces.

Each station entry has its source name, stable local ID, serving U-lines, German clip ID and optional English clip ID. For example, `station.waldau.de` contains “Waldau”; `line.stadtbahn.u6.de` contains “U sechs”; `line.bus.42.de` contains “zweiundvierzig”. Identical numbers in different modes have distinct IDs. Station names need pronunciation review; unusual bus labels and four-digit numbers also need a spoken-form review.

The terms include **S-Bahn, Regional-, Bahn, Regionalbahn, Regional- und S-Bahn, Zahnradbahn, Seilbahn, Fernzüge, Stadtbahn, Bus, Flughafen, Messe**. The fragment “Regional-” is available as requested; record “Regional- und S-Bahn” together for natural delivery. Reusable sentence parts, exit messages, terminal messages, and the complete Hauptbahnhof and airport interchange phrases are also included. There are **895 clip scripts** in total, including English U-line readings.

English station names exist only for Hauptbahnhof (“Main station”) and Flughafen/Messe (“Airport, Fair”). A special airport transfer message may be English at another station, including Bopser. English station names and English special messages are independent.

The route packages were generated on 21 June 2026. The local raw GTFS feed identifies version `20260618`, valid 18 June–18 September 2026. This is snapshot coverage, not a claim about today's complete network. Bus routes are flattened to “VVS Bus”; even the bundled raw feed does not distinguish SSB-operated buses. Keep the 619 labels as the wider VVS inventory until an operator mapping is available. The catalog retains source attribution and licensing.

Regenerate the inventory from the existing route packages:

```sh
node tools/build-stuttgart-audio-catalog.mjs
```

## Spoken order

1. If this trip terminates here: **“Endhaltestelle.”**
2. German station name.
3. English station name, when its catalog entry has one.
4. Selected transfer groups: **“Zur Linie U acht bitte umsteigen.”** or **“Zu den Linien U fünf, U sechs und U zwölf bitte umsteigen.”**
5. English transfer sentence when enabled: **“For lines U five, U six and U twelve, please change here.”**
6. Special messages attached to the selected anchor, German then optional English; then additional station messages in the same language order.
7. Left exit: **“Bitte links aussteigen.”** Both sides: **“Ausstieg auf beiden Seiten möglich.”** Right or unknown: omit. Add the corresponding English exit sentence only at the two translated stations.
8. If this trip terminates here: **“Bitte alle aussteigen.”**

Join lists with commas and a final “und” / “and”; a single line uses the singular prefix. Audio snippets need consistent volume, pacing and short edit handles. Keep both token IDs and the assembled transcript so complete sentences can later be rendered when concatenated speech sounds unnatural.

## Contract and selection

[announcement.schema.json](announcement.schema.json) defines two record kinds, with examples in [announcement-examples.json](announcement-examples.json):

- `transfer-anchor`: a station, current service, ordered previous/next station pair, transfer lines, shared-corridor ID and optional special messages. The ordered pair makes the rule directional and allows different branches of one line to have different rules.
- `station-approach`: a resolved playback request with trip and stop identity, terminal status, exit side and selected anchor IDs. Clip IDs and station IDs resolve through the city catalog. City and mode remain explicit so the contract can be reused elsewhere.

GTFS provides transfer **candidates**. Build these from active trips, stop times, station/platform relationships and walking transfers for the selected service date. A line merely appearing in a station's `servedBy` inventory does not establish a useful interchange or an announcement. The catalog's name-derived IDs are local audio keys; map real GTFS stop IDs and parent stations through an adapter when implementing playback.

Choose anchors at the first useful joining point or the last common stop before divergence. On U7 from Schemppstraße toward Hauptbahnhof:

| Station | Selected announcement |
| --- | --- |
| Waldau | “Waldau. Zur Linie U acht bitte umsteigen.” U8 diverges after this shared stop. |
| Bopser | “Bopser. Zu den Linien U fünf, U sechs und U zwölf bitte umsteigen. Zum Flughafen Messe bitte hier zur Linie U6 umsteigen. To the airport and the fair, please change here to line U6.” |
| Dobelstraße | “Dobelstraße.” The same transfer group has already been introduced at Bopser. |
| Pragsattel, where both sides open | Append “Ausstieg auf beiden Seiten möglich.” |
| Neckargröningen Remseck, terminating U12 trip | “Endhaltestelle. Neckargröningen Remseck. Bitte alle aussteigen.” |

The Waldau example includes the confirmed U8 transfer. Other candidates need their own useful-transfer check rather than guessing from co-serving lines.

Track playback by `(tripId, stopSequence)` to avoid repeats after pause, dwell or reconciliation. Track transfer suppression by `(tripId, corridorId, corridorVisit)`; reset after leaving and re-entering the shared corridor, or changing trips. Do not suppress a line globally for the whole journey. If a journey starts inside a corridor, still offer a useful remaining anchor before divergence. Cancellation and seeking must clear pending speech and rebuild selection for the new context.

Set `isTerminal` from the actual service's final served stop, including short workings. A selected journey's last leg or the player's chosen destination does not make a station a terminal. Exit sides require direction/platform metadata; GTFS does not supply door-side rules. Pragsattel's both-side case is user-provided; the other examples deliberately leave unverified exit sides unknown.

JSON Schema checks structure. Runtime validation must also check reference existence, station/anchor/context agreement, line availability for that date, current-line exclusion, corridor membership, the two-station English policy and terminal/exit metadata. The examples use synthetic trip IDs and stop sequences and are design fixtures, not a service timetable. Platform train-arrival announcements will be a separate event kind later.
