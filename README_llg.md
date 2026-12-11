# QuCAD installation on macOS

QuCAD was developed with Python 3.9. Its pinned dependencies, including NumPy
1.24.2, do not support Python 3.14. Use a separate Python 3.9 Conda
environment instead of the existing Python 3.14 `.venv`.

The commands below assume the terminal is in the `QuCAD` project folder.

## Set up the environment

With Conda installed, create and activate a dedicated environment:

```bash
conda create -n qucad python=3.9 pip
conda activate qucad
python -m pip install -r scripts/requirements.txt
```

If an environment named `qucad` already exists, choose another name or inspect
it before using it. In VS Code, use **Python: Select Interpreter** and select
the `qucad` Conda environment.

Verify the installation:

```bash
python --version
python -m pip check
python -c "import numpy, pandas, scipy, matplotlib, statsmodels; print('Imports OK')"
```

## Run the simulation

With the Conda environment activated, from the `QuCAD` project folder:

```bash
cd scripts
PYTHONPATH=tools python run_sim.py --configFile ../inputs/config.dat
```

Run from `scripts` because the example configuration uses paths relative to
that directory. `PYTHONPATH=tools` makes the tool modules available on macOS.
The example writes results under `outputs/`.

When using an ROC file, set `FPFThresh None` in the configuration, as in
`inputs/config.dat`.

## Read the saved results

After running the simulation, with the Conda environment activated, run the
results reader from the `scripts` folder:

```bash
python ../read_stats_llg.py
```

Alternatively, from the `QuCAD` project folder, run `python read_stats_llg.py`.
The reader locates `outputs/stats/stats.p` relative to the script, regardless
of the current folder. Run the simulation first if that file does not exist.

The table reports mean waiting times in minutes for AI-positive, AI-negative,
and all cases. `without` is the first-in-first-out queue; `with` uses AI
triage. `change` is with minus without: a negative value means a shorter wait.
AI-positive and AI-negative indicate the AI's call, not the true diagnosis.
The values are simulated results based on the configured assumptions.

Only read pickle files from sources you trust.
