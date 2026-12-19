# Campus room finder

The website needs NO server: routing and search run in the browser, from one small data file.

## Buildings
- Factory 1, Factory 2 and Factory 3 are in. Each has its own floor plan, corridors, rooms, doors and QR points.
- Routes work inside one building. Asking for a room in the other building shows where it is and offers
  start points there (a cross-building route needs to know how the buildings connect).

## Folders and files
- `frontend/`           the website (React). This is what gets deployed to Cloudflare.
  - `public/graph.json`   all data for all buildings. Made by build_data.py. Do not edit by hand.
  - `public/floor1.svg`, `floor2.svg`, `floor3.svg`   the vector floor plans
  - `src/routing.js`      routing + room search (same results as the Python version, tested)
  - `functions/api/`      Cloudflare functions: save feedback, count usage, show statistics
  - `d1/schema.sql`       the two database tables (feedback and events)
- `seed_floor.py`       Factory 1: rooms, doors, corridors, QR points
- `seed_floor2.py`, `seed_floor3.py`   Factory 2 and Factory 3: the same, for the other buildings
- `graph_builder.py`    shared code that turns corridors + rooms + doors into the walking graph
- `build_data.py`       combines all buildings into graph.json  (run this after any change)
- `make_qr.py`          makes the QR posters for every building
- `door_symbols_f2.json`, `door_symbols_f3.json`   door symbols found on the plans (used to snap doors)
- `doors_to_check.txt`              doors that were NOT confirmed by a symbol on the plan (Factory 2 and 3)
- `overlay_check_factory2.png`, `overlay_check_factory3.png`   the graph drawn on each plan
- `app.py`, `routing.py`, `schema.sql`, `seed.sql`  the OLD Flask version. Not used any more.

## 3D view
- The 2D / 3D switch is above the map. 3D shows the floor plan lying flat with extruded walls, and the route on top.
- The walls are read straight from `floor1.svg` / `floor2.svg` / `floor3.svg` (the `walls` groups), so there is no extra file to maintain.
- `frontend/src/plan3d.js` (reads the walls) and `frontend/src/view3d.js` (Three.js viewer). Three.js is only downloaded when someone taps 3D.

## Everyday commands
Change a room, door or name:  edit seed_floor.py / seed_floor2.py / seed_floor3.py, then   python build_data.py
Run the website on your PC:   in `frontend`:  npm install   then   npm run dev
Make QR posters:              python make_qr.py --base https://your-domain.com

Feedback, usage counting and statistics only work after deploying to Cloudflare.
On your own PC they fail quietly: the map and routes still work.
