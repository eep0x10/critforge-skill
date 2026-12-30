# Verification

```sh
python scripts/validate.py
python scripts/public_audit.py --git
git diff --check
```

The suite uses synthetic data, no live Meshy requests and no printer commands. CI runs on Windows and Linux. A passing suite proves the tested contracts on those runners, not artistic fidelity, live API compatibility or physical print quality.

For rendering changes, create a synthetic STL outside the checkout and run `preview.py --blender EXECUTABLE`; open the resulting images. For transfer changes, test round-trip hashes, tampering, unsafe paths and refusal to overwrite a destination.

Review dependencies and tool versions are documented in [QUICKSTART.md](QUICKSTART.md). A doctor result without a Blender on PATH can still be used with an explicit executable. Missing pymeshlab means intersections were not checked; never report zero intersections in that case.
