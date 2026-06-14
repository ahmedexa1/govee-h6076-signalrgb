# Govee H6076 — SignalRGB Plugin (per-LED / 84 segments)

Per-pixel control of the **Govee H6076 "RGBICW Floor Lamp"** in [SignalRGB](https://signalrgb.com) over the local LAN — all **84 LEDs** addressable individually.

Most existing Govee SignalRGB plugins drive the H6076 in **stretch mode**, which only works for a handful of segments and breaks at high LED counts. This plugin uses the correct **DreamView segment-mode** packet, verified against real hardware at 84 LEDs.

## Why the others fail at 84 LEDs

The DreamView packet header byte controls the mode:

| Header | Mode | Result on H6076 |
|--------|------|-----------------|
| `BB 00 20 B0 01 N` | stretch | works ~14 LEDs, **fails at 84** |
| `BB 00 FA B0 00 N` | **segment** | **per-LED, works at 84** ✅ |

The key bytes: `byte[2]` = length/segment field, `byte[4] = 0x00` (segment, **not** `0x01` stretch).

## Protocol summary

| | |
|---|---|
| Transport | UDP |
| Discovery | multicast `239.255.255.250:4001`, replies on `4002` |
| Control | send to device port `4003` |
| Color command | `cmd: "razer"`, base64-encoded DreamView packet |
| Packet | `[0xBB, 0x00, 0xFA, 0xB0, 0x00, N, r,g,b × N, XOR-checksum]` |
| LEDs | 84 (single packet, 259 bytes) |

## Install (SignalRGB, Windows)

1. Remove any older Govee plugin from the Plugins folder to avoid conflicts:
   `Documents\WhirlwindFX\SignalRGB\Plugins\`
2. Copy `Govee_H6076.js` into that folder.
3. In the **Govee Home** app: device → settings → enable **LAN Control**.
4. In SignalRGB: **Settings → Developer → Reload Plugins** (or restart).
5. Device settings:

| Setting | Value |
|---------|-------|
| Segment Count | `84` |
| Lighting Mode | `Canvas` |

If the lamp isn't auto-discovered (different subnet), set its static IP in `MANUAL_DEVICE_IPS` at the top of `Govee_H6076.js`.

## Bonus: standalone Python control (no SignalRGB)

[`govee_h6076.py`](govee_h6076.py) controls the lamp directly — same proven protocol:

```bash
python govee_h6076.py rainbow        # static rainbow across all 84 LEDs
python govee_h6076.py cycle 10       # animated rainbow for 10 s
python govee_h6076.py color 255 0 0  # solid color
python govee_h6076.py scene fire     # built-in scene
python govee_h6076.py off
```

Edit `GOVEE_IP` at the top of the file to match your device.

## Credits

Based on [omidchini/signalrgb_govee](https://github.com/omidchini/signalrgb_govee); the segment-mode header was confirmed against [LedFx](https://github.com/LedFx/LedFx)'s Govee device implementation.

## License

MIT
