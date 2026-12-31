# Rawr Doom

A small Doom-engine game where you photograph dinosaurs instead of shooting. Made for fun next to the [Rawr X14U](https://github.com/apos-fandango/rawr-xiaomi14u) camera app.

Three levels (the jungle, the lab, the city), four species in nine colours, and seven cameras: phone, 0.5x wide, 1x, 5x telephoto, burst, flash gun and view camera.

**Download:** [latest release](https://github.com/apos-fandango/rawr-doom/releases/latest) (for 64-bit ARM phones with Android 10 or newer). Newest changes, maybe broken: [test build](https://github.com/apos-fandango/rawr-doom/releases/tag/test), an app of its own beside it.

## Playing
- The app opens on your camera. Two seconds later a dinosaur walks in; take his picture to start. The preview is only shown, nothing is saved or sent (the app has no internet permission). Only a contact sheet you choose to save goes to your gallery.
- **Left thumb:** move. **Right thumb:** drag to turn.
- **Goal:** each level has two gates and an exit. One needs a camera you have to find or a few dinosaurs, the last one opens after about three quarters of them. Three stars: get out, catch everyone, and hit with 3 of 4 photos.
- **Cameras:** tap the camera button for the next one, hold it to see them all. The 5x zooms in while you focus, the flash gun works all around you, the view camera is slow but gets everything in front of it.
- **Shutter:** hold to focus (it beeps when sharp; the further away, the longer it takes), let go for the photo. A focused photo counts double. No frame around a dinosaur means it is too far away. With the burst camera, holding keeps shooting.
- **Photos:** every catch is kept on a contact sheet (in the pause menu and after a level), which can be saved to Pictures/Rawr Doom.
- **Sound:** music and sounds have their own switches in the pause menu.
- **Map:** fills in as you explore; the game waits while it is open. Footprints are dinosaurs you have seen, slides are the ones you caught.
- **Xiaomi 14 Ultra Photography Kit:** half press = focus, full press = photo, zoom lever = change camera.

## How it is made
- `native/doom`: the engine, [doomgeneric](https://github.com/ozkl/doomgeneric) at e257a09. `native/patch_engine.py` lists every change made to it.
- `native/rawr`: the photo game (cameras, focus, dinosaurs, bottom bar).
- `tools`: scripts that make all pictures, sounds and the levels. `python3 tools/build_wad.py OUT.wad ZDBSP` needs numpy, Pillow and [zdbsp](https://github.com/rheit/zdbsp).
- `native/build_test.sh` builds a scripted player that plays the levels without a phone.

No data from Doom or Freedoom is included: all art, sounds and the levels are original.

## Credits
- Doom source code: © 1993-1996 id Software
- Chocolate Doom: © 2005-2014 Simon Howard and contributors
- doomgeneric: ozkl
- Map nodes built with zdbsp (Marisa Heit and contributors)

Licence: GPL-2.0-or-later (see `LICENSE`). A fan-made hobby project, not affiliated with or endorsed by id Software, ZeniMax or the Rawr developers.
