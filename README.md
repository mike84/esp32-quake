# Quake for ESP32-S3

Boot straight into classic Quake on a handheld or mini arcade cabinet. The port uses [recrof’s Quake-ESP32S3](https://github.com/recrof/Quake-ESP32S3/tree/b4c8c22bae3298b98c02166116eaeb91a34ffc24) and MG24Quake. It centres a 320 × 200 view on a 320 × 240 display and streams game data from microSD. Physical buttons, always-run, mono I²S sound effects, volume overlay and eight save slots are supported. CD music, touch controls and Bluetooth are outside this build.

**Supply your own classic Quake data.** This repo contains the integration code and preparation tools. The engine, board support and converter source are fetched at pinned revisions. No PAK files or firmware images are included.

## 1. Choose the hardware

Use a dual-core ESP32-S3 N16R8 with 16 MiB QIO flash and 8 MiB octal PSRAM, a landscape ILI9341 and a FAT32 microSD card. Both profiles need one-bit SDMMC. A shared SPI card reader requires a different storage driver.

| Profile | Display and sound | Controls |
| --- | --- | --- |
| `freenove` | FNK0104 onboard ILI9341, ES8311 and speaker | External MCP23017 on the board’s I²C port at 0x20 |
| `generic` | SPI ILI9341 and standard I²S amplifier such as MAX98357A | Direct GPIO |

Connect each normally open switch between its input and ground. Reset is a game button separate from the board’s EN pin. Use 3.3 V logic and check the [wiring guide, SD pull-ups and pin overrides](https://github.com/mike84/esp32-arcade-platform/tree/2a8aa0717eb95d573542c16a35d4150366a2a5af#hardware) against your board.

| Signal | Freenove | Generic GPIO |
| --- | --- | --- |
| LCD MOSI, clock, CS, D/C, backlight | 11, 12, 10, 46, 45 | 11, 12, 10, 13, 21 |
| SD CLK, CMD, DAT0 | 38, 40, 39 | 38, 40, 39 |
| I²S BCLK, WS, data out | 5, 7, 8 | 5, 7, 8 |
| Reset, Down, Volume, Up | A0, A1, A2, A3 | 42, 2, 14, 1 |
| Left, Right, Start, B | A4, A5, A6, A7 | 16, 17, 18, 9 |
| A, L, R | B0, B1, B2 | 4, 15, 47 |

## 2. Generate the project

The tested host is Windows x64. Install Git, [ESP-IDF 5.3.5](https://github.com/espressif/esp-idf/releases/tag/v5.3.5) with the ESP32-S3 tools and Python 3.11, and [Zig 0.13.0](https://ziglang.org/download/). Zig builds the 32-bit Windows converter and PC tests. Open ESP-IDF PowerShell in a short path without spaces. Adjust the Zig path and use the same terminal throughout.

```powershell
git clone https://github.com/mike84/esp32-quake.git
cd esp32-quake
$env:IDF_COMPONENT_MANAGER = "0"
$env:PYTHONUTF8 = "1"
$env:ZIG = "C:/tools/zig-0.13.0/zig.exe"
& $env:ZIG version
python -X utf8 prepare.py --board freenove
```

For direct GPIO use `python -X utf8 prepare.py --board generic`. Add `--pins my-pins.json` to override individual settings, for example `{"spi_hz": 20000000, "backlight": 41}`. Repeat preparation after changing pins or port source. The first run needs internet access. Generated files under `build/app` can be overwritten.

## 3. Convert the game data

Use a classic DOS or original PC **id1** folder containing `PAK0.PAK`. Include the matching `PAK1.PAK` in that folder for the registered release. A ZIP containing a single set of these files also works. To convert just Episode 1 you can pass the path to `PAK0.PAK` directly.

```powershell
python -X utf8 pack.py "C:/Games/Quake/id1"
```

Copy **build/converted/PAK0.PAK** to **/roms/quake/PAK0.PAK** on the card. The converter combines the selected input files into one MCU-format PAK. Keep your originals separate. The engine expects the converted format. Keep the card inserted and writable during play.

For an optional PC check, run `python -X utf8 check.py` after preparation. It exercises menu transitions, simultaneous inputs, the nine settings/save pages and recovery from a truncated write. No game data is needed for this check.

## 4. Build and flash

```powershell
idf.py -C build/app -D IDF_TARGET=esp32s3 build
```

**Flashing replaces the bootloader, partition table and application.** Use a dedicated board or back up its current firmware first. This single-game layout would overwrite a multigame cabinet installation.

Insert the card with power off. Connect USB, replace COM7 with your serial port and run the following.

```powershell
idf.py -C build/app -p COM7 flash monitor
```

Use Ctrl+] to close the serial monitor. If the board restarts during loading, check PSRAM detection, FAT32, the card wiring and the converted filename. For a blank display, check D/C and the backlight enable, then try reducing the SPI clock. Converter diagnostics go to `build/converted/convert.log`.

## 5. Play

During the opening demo, press **Start → Single Player → New Game**. Use A to confirm, B to go back and the stick to navigate. On yes/no prompts press R for yes or L for no.

| Input | In game |
| --- | --- |
| Stick | Walk and turn |
| A / B | Jump or swim up / fire |
| L / R | Strafe left / right |
| Start | Open the menu to save, load or change options |
| Tap Reset | Next weapon |
| Reset + Up / Down | Look up / down |
| Reset + A | Swim down |
| Volume | Cycle off, low, normal and high |
| Hold Reset alone for 3 seconds | Restart the game, losing unsaved progress |

Saves and settings live beside the PAK as paired `Q0A.SAV` through `Q8B.SAV` files. Each pair keeps a fallback copy. **Keep saves with the firmware that made them.** Saved state contains memory addresses that may change across builds. Back up the whole folder before changing firmware and start with a fresh save directory on a different board.

## Verification and credits

Both board profiles were cross-compiled with ESP-IDF 5.3.5. PC checks used Episode 1 data, including the start map and eight episode maps. The standalone images and registered campaign have not been play-tested on hardware. The map loader accepts both packed 26-byte and padded 28-byte BSP node records.

See [source credits and usage terms](NOTICE.md) for the upstream revisions and license notes.
