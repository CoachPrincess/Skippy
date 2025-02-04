"""Common utility functions shared between processing steps."""

from pathlib import Path

import lasio


def save(output: lasio.LASFile, name: str, cfg: dict):
    """Save output lasfile to configured  name/input_.name ."""
    save_location = Path(cfg["expert_config"]["save_location"]) / name
    save_location.mkdir(parents=True, exist_ok=True)
    new_name = save_location / cfg["input_"].name
    output.write(str(new_name), version=2.0)
