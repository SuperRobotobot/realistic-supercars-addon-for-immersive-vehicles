# realistic-supercars-addon-for-immersive-vehicles

**Apex Supercars**: a content pack for Immersive Vehicles (Minecraft 26.1.2, NeoForge).

## Install
Put both files in your `mods` folder:
1. `Immersive Vehicles-26.1-24.0.0.jar` (from Modrinth or CurseForge)
2. `ApexSupercars-26.1.2-1.5.0.jar` (delete any older ApexSupercars jar)

On a server, both files go on the server and on every player's client.

## Cars
| Car | Engine | Doors | Drive | 0-100 km/h | Top speed |
|---|---|---|---|---|---|
| Tempesta VR-12 | 6.5L V12 | Scissor | AWD | 1.8 s | 355 km/h |
| Strale GT-8 | 3.9L twin-turbo V8 | Butterfly | RWD | 1.9 s | 340 km/h |
| Corvus W-16 | 8.0L quad-turbo W16 | Conventional | AWD | 1.6 s | 404 km/h |

Figures are simulated from the mod's force formulas and shown on the in-car speedometer scale. Immersive Vehicles moves cars more slowly through the world than the dial says (its speed factor setting).
Each car has 6 paint schemes. Wheels (3 finishes), seats (11 colours, matched to the paint) and engines can be swapped between cars.

## Driving (Immersive Vehicles default keys)
1. Place the car, right-click a door to open it, then right-click the seat.
2. `U` opens the panel: start the engine there. `N` is the parking brake.
3. `R` shifts from neutral into drive (then automatic), `F` shifts down / to reverse.
4. `W` throttle, `S` brake, `A`/`D` steer, `C` horn, `G` lights, `,` and `.` turn signals, `X` changes the view.
5. `Numpad 0` / `Numpad 1` toggle the left / right door from inside.

**Drift:** at 40 km/h or more, steer and tap Space (handbrake). Keep steering with W held to stay sideways, steer the other way to link drifts, let go of the steering to straighten.

## Crashes
- Hitting a wall at about 80 km/h or more (on the speedometer) blows the car up. Slower hits don't damage it.
- The blast starts a fire, breaks blocks nearby and destroys the car. Wheels, engine and seats drop as items.
- For the first 25 seconds after a car is placed or loaded, crashes don't count (an Immersive Vehicles rule).
- To change this, edit `mtsconfig.json` in the `config` folder: `vehicleBlockBreaking` (fire and broken blocks), `vehicleExplosions` or `vehicleDestruction`.

## Interior
- Driver display with live speed, rev counter, gear, fuel and temperature; the centre screen shows live speed, fuel and temperature.
- Live map on the centre screen: the terrain around the car you sit in, turning as you steer, with your coordinates, compass direction and a north marker. It shows loaded areas only, seen from above. In the Nether it shows compass and coordinates. If a game update breaks it, a painted map is shown instead.
- A matching panel along the bottom of the screen.
- Ambient light strips in the dash and doors, lit with the lights.
- Tempesta: hexagon quilting and jet-style switches. Strale: stripped racing cabin with a roll cage. Corvus: two-tone leather with polished metal.
- The rear-view mirror's reflection is painted, not live. Switches and knobs are decoration.
- Cars placed with an older version get the new cabin and displays by themselves.

Fuel type is `gasoline`. New cars start with half a tank.

## Rebuilding
`tools/make.py` (models and textures, needs Blender's `bpy`), `tools/sounds.py`, `tools/gen.py` (definitions; edit names, power and colours here), `tools/icons.py`, then `tools/build.sh` (needs JDK 25 and `LIBS`, see the comment in it). The live map is `java/net/apexsc/NavMap.java`.

`tools/shrink.py`, run from a copy of `src/`, makes the textures smaller for a lighter download. `tools/testclient/CProbe.java` is the helper mod used to test the cars in a real game. Built jars go to `dist/`, which is not in this repository.

All designs, textures and sounds are original. No real manufacturer's name or badge is used.
