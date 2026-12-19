# Campus Room Finder (`campus-nav`)

Indoor room-finding and QR-poster navigation system for **UTeM Factory 1, Factory 2, and Factory 3**, built to make multi-building routing easier for students and visitors.

## Why It Matters
In a campus survey of **334 respondents**, **83.5%** reported navigation difficulties and **70.7%** expressed high interest in a dedicated room-finder tool.

## Tech Stack
- **Frontend**: React, Vite, TypeScript, Three.js, `routing.js`
- **Data & Routing Pipeline**: Python (`build_data.py`, `graph_builder.py`, `apply_pintu.py`, `make_qr.py`, `seed_floor.py`, `seed_floor2.py`, `seed_floor3.py`)
- **Edge / Deployment**: Cloudflare Pages / D1 setup (`functions/`, `d1/`)

## Project Structure
```text
campus-nav/
├── frontend/
│   ├── d1/
│   ├── functions/
│   ├── public/
│   └── src/
├── apply_pintu.py
├── build_data.py
├── graph_builder.py
├── make_qr.py
├── routing.js
├── seed_floor.py
├── seed_floor2.py
├── seed_floor3.py
└── README.md