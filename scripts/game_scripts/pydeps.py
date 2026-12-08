"""pygame-ce for the dungeon game's tests, from the wheels in ``vendor/``: no pip, no network.

The Halo image has no pygame and the competition rerun installs nothing, so ``ensure_pydeps`` unpacks the wheel for
this interpreter into a user-site tree in the temp folder (``<base>/lib/python3.X/site-packages``). The sandbox hands
its programs ``PYTHONUSERBASE=<base>``, and Python puts that folder on ``sys.path`` itself, whatever PYTHONPATH a
command sets. The wheels are manylinux builds that carry their own SDL (``pygame_ce.libs``), so unpacking is the whole
install. The version is ``game/pyproject.toml``'s pin.
"""

import hashlib
import logging
import os
import platform
import shutil
import sys
import sysconfig
import tempfile
import zipfile
from pathlib import Path

logger = logging.getLogger(__name__)

VENDOR = Path(__file__).resolve().parent / "vendor"
# (interpreter tag, machine) -> (wheel in VENDOR, its sha256 on PyPI)
WHEELS = {
    ("cp312", "x86_64"): (
        "pygame_ce-2.5.2-cp312-cp312-manylinux_2_17_x86_64.manylinux2014_x86_64.whl",
        "e457343c1916c8e9655263d692150edee237b6041ec61758338294d6b3db9e85",
    ),
    ("cp312", "aarch64"): (
        "pygame_ce-2.5.2-cp312-cp312-manylinux_2_17_aarch64.manylinux2014_aarch64.whl",
        "e97479753f303e481d210f44d2df48d81cb86da5b6becbfca520f674e345b30a",
    ),
}


def site_packages(base: str) -> str:
    """The folder Python adds to ``sys.path`` for ``PYTHONUSERBASE=base``."""
    return sysconfig.get_path("purelib", f"{os.name}_user", vars={"userbase": base})


def _ready(base: str) -> bool:
    return os.path.isfile(os.path.join(site_packages(base), "pygame", "__init__.py"))


def ensure_pydeps() -> str | None:
    """The user base holding pygame-ce for this interpreter, unpacked on first use; None, with a warning, where no
    vendored wheel fits (the tests then run without pygame, as before)."""
    key = (f"cp{sys.version_info.major}{sys.version_info.minor}", platform.machine())
    if key not in WHEELS:
        logger.warning("no vendored pygame-ce wheel for %s on %s: the game's pygame tests will not run", *key)
        return None
    name, sha256 = WHEELS[key]
    base = os.path.join(tempfile.gettempdir(), f"dungeon-pydeps-{sha256[:12]}")
    if _ready(base):
        return base
    wheel = VENDOR / name
    if not wheel.is_file():
        raise FileNotFoundError(f"{wheel} is missing: the checkout must hold the vendored pygame-ce wheels")
    digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
    if digest != sha256:
        raise ValueError(f"{wheel} has sha256 {digest}, expected {sha256}")
    # Unpack beside the target and rename it into place: the rename is atomic, so parallel actors never see half a
    # package, and one that loses the race uses the winner's copy.
    staging = tempfile.mkdtemp(prefix=f"{os.path.basename(base)}-", dir=os.path.dirname(base))
    try:
        with zipfile.ZipFile(wheel) as archive:
            archive.extractall(site_packages(staging))
        try:
            os.rename(staging, base)
        except OSError:
            if not _ready(base):
                raise
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    logger.info("unpacked %s into %s", name, base)
    return base
