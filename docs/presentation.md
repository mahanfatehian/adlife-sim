# Presentation bring-up

This is the path for a new computer. It follows `main`. The `defense-ready` branch is the frozen university snapshot and is not updated by these commands.

## What you need

- Git
- uv
- A network for the first `uv sync` only
- A browser

You do not need an API key for the first demonstration. Practice answers are fixed offline labels, not an AI.

## Windows

Open PowerShell.

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Close that window. Open a new PowerShell so `uv` is on the path. Install Git from https://git-scm.com/downloads if `git` is not found.

## Start

```bash
git clone https://github.com/mahanfatehian/adlife-sim.git
cd adlife-sim
uv sync
uv run adlife present
```

`uv run adlife present --card-only` prints the same card and does not start the server.

If a browser does not open, use the address the terminal prints: `http://127.0.0.1:8765/guide`.

If that port is taken, `adlife present` exits before the server starts and prints the next free port. Run that command and open the address it prints.

```bash
uv run adlife present --port 9000
```

Then open `http://127.0.0.1:9000/guide`.

Leave the terminal open. Ctrl+C stops the app. Saved runs stay in `./adlife-workspace` next to the folder where you started it.

## The two clicks

1. Click New simulation.
2. On card 3, keep Practice answers. If another choice is selected, click Change and pick Practice answers.
3. Click Run simulation.

The story and the report open from that run. They use fictional people, a fictional town, and a fictional product. The numbers are simulated.

If two saved runs share the town, product, seed, days, and number of people, the start page can open a pair sheet. Practice answers belong on the left and a local or online run on the right. The sheet does not claim a cause, a sale, or a launch. `uv run adlife pair --workspace ./adlife-workspace --card` prints that pair and does not start the server.

## What a fresh clone contains

The guided setup can combine:

- seven fictional towns, including Fictional Market Square and Fictional Campus Ring
- ten fictional products, including Lantern Tea Tin and Night Tram Pass
- twelve fictional people, including Mira and Soren

All personas still sums to 24 people, under the 30-person cap. The default contrasting groups are unchanged.

## If the university machine cannot reach the network

`uv sync` cannot finish. Copy a folder that has already been synced on a machine that can reach GitHub and the package index, including the `.venv` uv created, and run `uv run adlife present` from that copy. Do not commit that environment. Do not checkout `defense-ready` unless the talk must be the frozen snapshot at `abf0474`.
