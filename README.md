# Campus Room Finder (`campus-nav`)

Indoor room-finding and QR-poster navigation system for **UTeM Factory 1, Factory 2, and Factory 3**, built to make multi-building routing easier for students and visitors.

## Why It Matters
In a campus survey of **334 respondents**, **83.5%** reported navigation difficulties and **70.7%** expressed high interest in a dedicated room-finder tool.

| Trouble Finding a Lab, Class, or Room | Interest in a QR-Based Room Finder |
| :---: | :---: |
| <img src="assets/survey-navigation-issues.png" alt="Survey chart showing trouble finding rooms on campus" width="380" /> | <img src="assets/survey-solution-interest.png" alt="Survey chart showing interest in QR-based indoor navigation" width="380" /> |

## Tech Stack
- **Frontend**: React, Vite, TypeScript, Three.js, `routing.js`
- **Data & Routing Pipeline**: Python (`build_data.py`, `graph_builder.py`, `apply_pintu.py`, `make_qr.py`, `seed_floor.py`, `seed_floor2.py`, `seed_floor3.py`)
- **Edge / Deployment**: Cloudflare Pages / D1 setup (`functions/`, `d1/`)

## Demo
| 2D Floor Plan View | 3D Navigation View | Room Search |
| :---: | :---: | :---: |
| <img src="assets/2d-view.png" alt="2D floor plan view" width="260" /> | <img src="assets/3d-view.png" alt="3D indoor navigation view" width="260" /> | <img src="assets/search-room-name.png" alt="Search room name interface" width="260" /> |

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