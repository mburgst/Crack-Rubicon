# Normale C64-Eingaben ohne Spiel-RAM-Änderung

`vice_input.py` benutzt die bereits in VICE vorhandene Snapshotmechanik für **externen Eingabezustand**. Es werden keine CPU-Register, RAM-Werte, CIA-Register, Lade- oder Spielübergänge gesetzt. Die Funktion arbeitet an einer bereits angehaltenen `ViceSession`; jedes Restore behält den vorherigen CPU-Zeitpunkt bei.

## Geprüfte Verwendung

```python
from vice_input import keyboard, joystick

# Gewöhnliche Joystickgeräte; kein IO-Sim37.
v.command('resourceset "JoyPort1Device" "1"')
v.command('resourceset "JoyPort2Device" "1"')

# Port2: up=1, down=2, left=4, right=8, fire=16.
joystick(v, 24, output_dir, 'right_fire', keep_snapshots=False)
v.step(100000)
joystick(v, 0, output_dir, 'release_joystick', keep_snapshots=False)

# Die normalen Joysticks müssen für KEYBOARD-only neutral sein.
keyboard(v, ['Y'], output_dir, 'Y_down', keep_snapshots=False)
v.step(100000)
keyboard(v, [], output_dir, 'Y_up', keep_snapshots=False)
```

`keep_snapshots=False` verwendet die beiden Dateien `vice_input_before.vsf` und `vice_input_next.vsf` wieder. Die vollständige Folge der Eingaben, Snapshot-Hashes, geänderten Bytepositionen, Hashes sämtlicher unveränderter Module und identischen CPU-Register/Zeitzeilen wird an `inputs.jsonl` angehängt. Pro laufender Session ein eigenes Ausgabeverzeichnis verwenden. Für wichtige Eingabepunkte ist `keep_snapshots=True` verfügbar; dann bleiben beide Snapshots mit dem gewählten eindeutigen Tag erhalten.

Datenträger müssen bereits passend angehängt sein. `undump` allein hängt keine Images an. Der Helfer ändert keine Datenträger und übernimmt keinen Seitenwechsel.

## Tastatur

KEYBOARD Version1.1 besteht aus 16 Little-Endian-32-Bit-Zeilenmasken und acht Spaltenmasken. Ein gesetztes Matrixbit bedeutet gedrückte Taste. Der Helfer schreibt konsistente Zeilen- und Transponiertmasken und lässt alle Bytes außerhalb dieses Moduls gleich.

Vordefinierte Tasten sind `SPACE`, `Y`, `N`, `RETURN`, `RUNSTOP`, `LEFTSHIFT` und `RIGHTSHIFT`. Weitere C64-Tasten können als `(row, column)` mit Werten0..7 angegeben werden; Kombinationen werden als Liste übergeben. Die Zuordnungen stammen aus der vorhandenen VICE-Keymap, beispielsweise SPACE=(7,4), Y=(3,1), N=(4,7). Die Funktion setzt jeweils die vollständige gewünschte Menge; eine leere Liste lässt alle Tasten los.

Nativ geprüft sind Y und N in Rubicons direkter CIA-Abfrage sowie SPACE im normalen KERNAL-Scan. Y erreichte den Continue-Zweig, N den Rückweg zum Menü. SPACE wurde mit dem normalen Tastencode60 erkannt und nach Loslassen wieder als64/keine Taste gelesen. Vor und nach dem Eingabetausch blieben sämtliche CPU-Register inklusive Zeit sowie alle 65536 RAM-Bytes gleich; erst die anschließend normale Programmausführung reagierte auf die Taste.

## Normaler Joystick auf Port2

VICE3.9 besitzt einen beobachteten Snapshot-Indexversatz: Die normale Joystickserialisierung schreibt `joystick_value[port]`, liest aber nach `joystick_value[port+1]`. Die vorhandene Quelldatei zeigt diesen Versatz; er wurde am tatsächlich verwendeten VICE3.9 zusätzlich nativ bestätigt:

| Bearbeitetes Snapshotmodul | Geschriebener Wert | Tatsächliche Reaktion |
|---|---|---|
| `JOYSTICK0`, Version1.2 | `$0018` | Physischer Port2 hält Rechts+Feuer; CIA1 PA `$67` statt `$7F`, PB `$FF` |
| `JOYSTICK1`, Version1.2 | `$0018` | Kein Druck auf den beiden nativen Ports; Wert gelangt in den nächsten internen Slot |

Der Helfer unterstützt deshalb ausdrücklich **VICE3.9 und physischen Port2**, benutzt die verifizierte `JOYSTICK0`-Zuordnung und lehnt unbekannte Versionen ab. Es wird nur dieses eine externe Eingabemodul geändert. Port1-Eingaben werden nicht angeboten, da der entsprechende Restorepfad nicht sauber auf den ersten Slot abbildet. Opposite Richtungen werden abgelehnt; nur die fünf normalen Joystickbits sind erlaubt.

Eine Probe mit normalem Device1 bestätigte dauerhaft korrekte obere Leitungen und den gewünschten Knopfzustand. Der nachfolgende Rubicon-Test führte mit diesem normalen Port2 durch zwei natürliche Respawns, Game Over und die Continue-Abfrage. Ein weiterer normaler Feuerdruck nach Y startete das Spiel wieder mit drei Leben.

### Tastatur und gehaltener Joystick

Auch ein KEYBOARD-only-Restore würde den VICE3.9-Joystick-Indexversatz auslösen. Darum verlangt der Tastaturhelfer neutrale normale Joysticks beziehungsweise kein Gerät und lehnt gehaltene Sticks ab. Erst `joystick(v, 0, ...)` ausführen, dann den Tastaturstatus ändern. Der Helfer behauptet nicht, bei gleichzeitig gehaltenem Joystick alle externen Eingabezustände unverändert restaurieren zu können.

## Warum IO-Sim37 ungeeignet ist

`joyport_io_sim_set_out_lines()` speichert `val & 0x1f`; sein Leser gibt diesen Wert unverändert zurück. Deshalb stehen die oberen drei Bits immer niedrig. `$FF ^ pressed` im Python-Helfer allein löst dieses Problem nicht, weil VICE sie erneut abschneidet. Der normale Joystickleser gibt dagegen `~(value & 0x1f)` zurück und hält unbenutzte Bits hoch.

Auf Port1 verfälscht IO-Sim37 dadurch direkte Tastaturabfragen: PB7 liegt auch im vermeintlichen Neutralzustand niedrig, was Rubicons N-Abfrage auslöste. Auf Port2 kann es zusätzlich ausgewählte Keyboardzeilen verändern. Historische IO-Sim-Proben bleiben daher entsprechend gekennzeichnet; der neue Helfer verwendet das normale Joystickgerät.

## Lokale Quellen und Nachweise

- `tools/vice-3.10/src/keyboard.c`: `keyboard_snapshot_write_module`, `keyboard_snapshot_read_module` und Matrixformat.
- `tools/vice-3.10/src/snapshot.c`: allgemeines Snapshot-/Modulformat.
- `tools/vice-3.10/src/joyport/joystick.c`: normaler digitaler Leser sowie Snapshot-Schreib-/Leseindex.
- `tools/vice-3.10/src/joyport/joyport_io_sim.c`: Fünfbitmaske und unveränderter IO-Sim-Rückgabewert.
- `tools/vice39-trixie/usr/share/vice/C64/gtk3_sym.vkm`: tatsächliche C64-Tastenmatrix.
- `rubicon_project/integration/respawn_diagnosis/joystick_input_probe/result.json`: beobachtete VICE3.9-Zuordnung und native CIA-Werte.
- `rubicon_project/integration/respawn_diagnosis/keyboard_input_test/result.json`: native Tastaturreaktion und CPU-/RAM-Gleichheit.
- `rubicon_project/integration/respawn_diagnosis/repaired_normal_run/result.json`: normaler Port2-Verlust-/Respawnpfad.
- `rubicon_project/integration/respawn_diagnosis/normal_continue_restart/result.json`: normaler Y-/Feuer-Neustart.

Die lokale Quelldistribution ist3.10, die Laufzeit ist3.9. Aussagen über die tatsächliche Laufzeitzuordnung beruhen deshalb zusätzlich auf den genannten nativen Proben; es wird keine pauschale Kompatibilität mit anderen VICE-Versionen behauptet.
