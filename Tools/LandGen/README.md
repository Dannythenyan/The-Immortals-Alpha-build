# LandGen: World of the Realms terrain blockout

These scripts build the world terrain from the "World Map of the Realms" image.

1. `seg2.py`: splits the map image into land and water (`land_mask.png`). Cut regions (the title banner, the compass and the Loom of Light) are forced to ocean, and coasts near the frame are made ragged.
2. `gen.py`: builds the world heightmap in metres relative to sea level (`height_m.npy`, `preview.jpg`).
   - `regions.json` holds the mountain ranges, flats (Stillmire, Ossuary, Fungal Grove), volcano peaks, the Azara mesas, the Sovern Rift fjord and the POIs.
   - `M_PER_PX` sets metres per map pixel. Fit it to the existing lighthouse cape. `RES` sets the preview grid size in metres.
3. `tiles.py`: cuts the heightmap into one 16-bit PNG per segment (`segments.json`). The PNG sizes snap to 255-quad landscape components, and `tiles/manifest.json` gives each landscape actor's placement.
   - Sea level is Z 204760 cm.
   - Each landscape actor sits 700 m above sea level with a Z scale of 400, which gives a height range of about -324 m to +1724 m.

Segments are imported and pushed one at a time to stay under git push limits.
