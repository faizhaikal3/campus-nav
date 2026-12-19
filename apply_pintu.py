"""Switch the QR points to the Pintu doors (Factory 1: 4 doors, Factory 2: 4, Factory 3: 5).

    py apply_pintu.py        (run once)
    py build_data.py         (then rebuild the website data)

It edits seed_floor.py, seed_floor2.py and seed_floor3.py in place, and only the QR parts, so any other
change you made in those files is kept. A copy of each file is saved first as <name>.bak
"""
import os
import re
import shutil
import sys

HERE = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))

# file -> (prefix, corridor point where each Pintu door is, Pintu 1 first)
PINTU = {
    "seed_floor.py": ("f1", ["C4", "C3", "C2", "C1"]),
    "seed_floor2.py": ("f2", ["BB", "CB", "SD", "SE"]),
    "seed_floor3.py": ("f3", ["D1262", "D980", "D707", "D452", "D190"]),
}


def replace_block(src, name, new_text):
    """Replace the top-level  NAME = { ... }  block (it ends at the first line that is just a closing brace)."""
    pattern = re.compile(rf"^{name} = \{{.*?^\}}\n", re.S | re.M)
    if not pattern.search(src):
        raise SystemExit(f"Could not find {name} in the file. Nothing was changed there.")
    return pattern.sub(lambda m: new_text, src, count=1)


def main():
    for fname, (prefix, nodes) in PINTU.items():
        path = os.path.join(HERE, fname)
        if not os.path.exists(path):
            print(f"skipped {fname}: file not found")
            continue
        src = open(path, encoding="utf-8").read()

        points = "".join(f'    "{prefix}_pintu_{i}": "{n}",\n' for i, n in enumerate(nodes, 1))
        labels = "".join(f'    "{prefix}_pintu_{i}": "Pintu {i} / Door {i}",\n' for i in range(1, len(nodes) + 1))
        src = replace_block(src, "QR_POINTS", "QR_POINTS = {\n" + points + "}\n")
        src = replace_block(src, "QR_LABELS", "QR_LABELS = {\n" + labels + "}\n")

        if fname == "seed_floor.py":      # Factory 1 needs one new corridor end: the south end of the east spine (Pintu 1)
            if '"C4":' not in src:
                if '"M4": (1080, 530),' not in src:
                    raise SystemExit("seed_floor.py: could not find the corridor point M4 to add C4 after it.")
                src = src.replace('"M4": (1080, 530),', '"M4": (1080, 530), "C4": (1080, 570),', 1)
            if '"M4", "C4"' not in src:
                if '["E0", "M2", "J5", "M4"],' not in src:
                    raise SystemExit("seed_floor.py: could not find the east spine corridor to extend.")
                src = src.replace('["E0", "M2", "J5", "M4"],', '["E0", "M2", "J5", "M4", "C4"],', 1)

        if not os.path.exists(path + ".bak"):
            shutil.copyfile(path, path + ".bak")
        open(path, "w", encoding="utf-8").write(src)
        print(f"updated {fname}: {len(nodes)} Pintu points")
    print("\nNow run:  py build_data.py")


if __name__ == "__main__":
    main()
