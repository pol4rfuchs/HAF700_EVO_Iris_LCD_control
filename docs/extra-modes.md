# Extra display modes and colour bytes (experiments)

Observed on one HAF 700 EVO Iris (Android 4.4.2, stock app `com.magic.box` v1.3.16) with live frames (`0x15`) over the
persistent socket. Everything here was watched by a person on the real display; it is **not** a specification.
Frame layout and the numeric modes 1-13 are described in upstream's [protocol.md](../protocol.md).

Frame: `[cmd][80 00 01][len BE16][body]`. Body: mode, value (BE16), lower (BE16), upper (BE16), scroll + 3 bytes + roundSpeed,
text colour (ARGB), text length + text, background state, background colour (ARGB), image-name length, media-name length.

## Modes

| Mode | Result |
| ---: | --- |
| 16 | Analog clock. With the value field `1` it also shows big digits (hour, minute, date, weekday) without a frame; `2` hides them. The digits are 12 h (`Calendar.get(10)`). |
| 18 | Logo frame. Without text: empty ring frame. With text and `scroll = 1`: the text is shown inside the frame (stock text size is fixed, 60 sp). |
| 14, 15, 19 | Ping / microphone / APM: not tested. |

## Background-state byte with a colour (tested on mode 3, colour `FFFF0000`)

| State | Result |
| ---: | --- |
| 3 | colour ignored (stock value) |
| 0 | rings drawn in the chosen colour (red and green verified) |
| 1 | rings purple |
| 2 | no change |
| 4 | rings pink |
| 5 | rings gone |

The panel uses state 0 when a ring/background colour is chosen and the stock value 3 otherwise.

## Rotation (command `0x10`)

All four directions work: 0, 90, 180, 270 degrees (`0x10`, ACK `10 80 00 01 00 00`).

## Clock

The Iris has no reliable clock (timezone GMT, hours behind). The panel sets it per connect with
`adb shell date -s YYYYMMDD.HHMMSS` (local PC time).

## Ring angle

During long live sessions the ring rotation slows down. Upstream v0.0.4 works around it: for rotating modes (1-4, 8-13) a
mode-5 gauge frame (value 25) is sent in front of the intended frame on the first update and every 10 minutes.
