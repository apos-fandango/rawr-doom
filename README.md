# Rawr Doom

A small Doom-engine game where you photograph dinosaurs instead of shooting. Made for fun next to the [Rawr X14U](https://github.com/apos-fandango/rawr-xiaomi14u) camera app.

Early test version: one level (the jungle), two species (Rex and Trike), four cameras (phone, 1x, 0.5x wide, burst).

**Test build:** [rawr-doom.apk](https://github.com/apos-fandango/rawr-doom/releases/download/test/rawr-doom.apk) (arm64, Android 10 or newer)

## Playing
- The app opens on your camera. Two seconds later a dinosaur walks in; take his picture to start. The preview is only shown, nothing is saved or sent (the app has no internet permission).
- **Left thumb:** move. **Right thumb:** drag to turn.
- **Goal:** find the wide lens, get through both gates and reach the boat. The last gate opens after 18 of the 24 dinosaurs.
- **Shutter:** hold to focus (it beeps when sharp; the further away, the longer it takes), let go for the photo. A focused photo counts double. No frame around a dinosaur means it is too far away. With the burst camera, holding keeps shooting. The volume keys do the same.
- **Map:** fills in as you explore; the game waits while it is open. Footprints are dinosaurs you have seen, slides are the ones you caught.
- **Xiaomi 14 Ultra Photography Kit:** half press = focus, full press = photo, zoom lever = change camera.

## How it is made
- `native/doom`: the engine, [doomgeneric](https://github.com/ozkl/doomgeneric) at e257a09. `native/patch_engine.py` lists every change made to it.
- `native/rawr`: the photo game (cameras, focus, dinosaurs, bottom bar).
- `tools`: scripts that make all pictures, sounds and the level. `python3 tools/build_wad.py OUT.wad ZDBSP` needs numpy, Pillow and [zdbsp](https://github.com/rheit/zdbsp).
- `native/build_test.sh` builds a scripted player that plays the level without a phone.

No data from Doom or Freedoom is included: all art, sounds and the level are original.

## Credits
- Doom source code: © 1993-1996 id Software
- Chocolate Doom: © 2005-2014 Simon Howard and contributors
- doomgeneric: ozkl
- Map nodes built with zdbsp (Marisa Heit and contributors)

Licence: GPL-2.0-or-later (see `LICENSE`). Not affiliated with id Software or the Rawr developers.
