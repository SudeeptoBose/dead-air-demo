# Dead Air

A music visualizer with no bars: three ruined rooms lit by the song. A hospital corridor, four gutted buildings seen from flat on your back in the crossroads between them, and a security booth over a dead atrium, seen through a fisheye lens. The rooms are three wedges of one turntable, so changing scene swings the whole world left to right.

`site/` is the deployable folder. Static files, no build step, no library. `vercel.json` tells Vercel to serve it, so the project's settings can stay as they are. Live at https://dead-air-demo-xi.vercel.app, which is also the address in the share picture tags. To see it on your own computer, run `python serve.py` and open http://localhost:8791.

- `blender/` models and renders the rooms in Cycles. Everything is made in code: procedural materials with bump, normal and displacement detail. Each lamp is its own light group, so one render gives one picture per lamp. `clay.py` makes a quick grey preview (`blender -b -P clay.py -- <scene> <camera>`) for choosing an angle before the long render.
- `blender/bake.py` turns those into pictures; `tools/pack.py <pictures> site` makes the WebP files (`p/` full size, `s/` for phones).
- The page adds the lamp pictures together in linear light, so a flicker is that lamp really switching off. The fisheye is done in the shader, which is why the booth picture covers a wider angle than the other two (`HALF` in `main.js`). A depth picture gives parallax, a mask puts live pictures on the screens.
- `music/boombap.py` builds the three nineties rap beats (and Sugar rot, a club track the page no longer uses), the quiet of the empty building and the scare, from sounds made by [Earshot](https://github.com/Leonxlnx/earshot) put through an old sampler, worn tape and vinyl crackle. The muted horn and low strings are synthesised in the script. It needs `beats.py` and `edm.py` beside it for shared parts; those two also hold earlier hip hop and EDM tracks that the page no longer uses.
- `site/audio.js` listens for kicks, snares and hats in any song. `cues` are the bars where the room swings.

Keys: space plays and pauses, left and right swing, 1 to 3 pick a song, F is full screen, H hides the buttons.

Which light hears what (`lamps()` in `site/main.js`). The rule is that every room stays dark and each drum hit lights one place:

- Corridor: one kick lights the left side rooms, the next the right ones, each running down its own side. Snares light one ceiling tube each, in turn, and the far end.
- Tower: red light from inside the flats, through the windows. Even storeys on the kick, odd ones on the snare, an ember in between. Lightning every eighth snare. The hidden lamps and the glowing panes are `glow()` and `curtain()` in `blender/tower.py`. A few flats have a pale white or a mint green lamp of their own (the light groups `pale` and `mint`), others stay dark, and the street lamp is cold white.
- Booth: red lamps in the atrium, left and right in turn on the kick, with the neon heart. The end window takes the snare. The televisions take kick or snare each.
- No music: lights out, one or two dying lamps, and the sound of the building.

The figure only ever moves in a drop (`drops()`): the music winds down like a record somebody stopped (`drop()` in `audio.js`), every lamp goes out, and light and music slam back in on the first beat of the bar with the figure somewhere else. In the corridor it goes from 18 metres to 12 on bar 2, to 7.5 on bar 5, to 4.5 after 60% of the song and only to 3 near the end (`FAR`). Outside the booth it changes place every fourth bar, or halfway through a visit when the room swings by itself. In the tower the slam shows it bent over you for a blink. A song without a known tempo keeps playing and only the lamps drop.

The end is the same in every room (`finale()`): the song plays out, black, three heartbeats, and 2.15 seconds after the last note it runs at you and screams in your face for a second. Then black again, and the next song starts one room further on. Reduce flashing skips the run. The fourteen frames come from `blender/lunge.py` (`w=1024 spp=128`, about a minute), then `tools/pack_lunge.py <pngs> <site>`. They hold three lights, one per colour channel, which `drawLunge()` tints for each room (`LK`). `corridor.py` and `booth.py` render the standing figures with `fig=all`, or `fig=4,8` for some of them. The outlines of the far ones (0, 4, 8, 14) come out half see-through and were made solid afterwards: `clip((mask-.04)/.10)`, for 14 `clip((mask-.10)/.18)`.

Reduce flashing turns the strobing into swells and skips the scare. People who ask their device for reduced motion get it by default, with a fade instead of the swing.

The typeface is Sofia Sans Extra Condensed, SIL Open Font License (`site/f/OFL.txt`).
