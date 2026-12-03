"""Public teaching dataset defined by the SlicerLungCTAnalyzer project."""

import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
from urllib.request import urlopen


BASE = "https://github.com/Slicer/SlicerLungCTAnalyzer/releases/download/SampleData/"
FILES = ("LungCTAnalyzerChestCT.nrrd", "LungCTAnalyzerMaskSegmentation.seg.nrrd")
CHECKSUMS = (
    "SHA256:9bb74f4383bce0ced80243916e785ce564cc2c8f535e8273da8a04f80dff4287",
    "SHA256:79f151b42cf999c1ecf13ee793da6cf649b54fe8634ec07723e4a1f44e53b57c",
)
LUNG_NAMES = ("right lung", "left lung")


def digest(path):
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(chunk)
    return checksum.hexdigest()


def ensure_cached(cache, filename, checksum, log_message=None):
    """Bound the network wait and only publish hash-matching assets to the cache."""
    cache.mkdir(parents=True, exist_ok=True)
    target = cache / filename
    expected = checksum.split(":", 1)[1]
    if target.is_file() and digest(target) == expected:
        return
    if log_message:
        log_message("Downloading verified public sample: " + filename)
    with tempfile.NamedTemporaryFile(dir=cache, suffix=".partial", delete=False) as handle:
        partial = Path(handle.name)
    try:
        # macOS and Linux have curl on typical Slicer installs. Use the Python
        # fallback when it is unavailable. Neither path executes remote code.
        curl = shutil.which("curl")
        if curl:
            # Slicer's launcher changes shared-library paths for Qt/VTK.
            # Do not make the OS curl load Slicer's versions of those libraries.
            clean_env = {key: value for key, value in os.environ.items()
                         if key not in {"LD_LIBRARY_PATH", "DYLD_LIBRARY_PATH",
                                        "DYLD_FALLBACK_LIBRARY_PATH"}}
            subprocess.run(
                [curl, "--fail", "--location", "--silent", "--show-error",
                 "--proto", "=https", "--proto-redir", "=https", "--connect-timeout", "12",
                 "--max-time", "75", "--max-filesize", str(150 * 1024 * 1024),
                 "--output", str(partial), BASE + filename],
                check=True, timeout=82, capture_output=True, env=clean_env,
            )
        else:
            start = time.monotonic()
            size = 0
            with urlopen(BASE + filename, timeout=12) as response, partial.open("wb") as stream:
                while chunk := response.read(1024 * 1024):
                    size += len(chunk)
                    if time.monotonic() - start > 75 or size > 150 * 1024 * 1024:
                        raise ValueError("The public data download exceeded its time or size limit.")
                    stream.write(chunk)
        if digest(partial) != expected:
            raise ValueError("The public sample checksum does not match: " + filename)
        partial.replace(target)
    except subprocess.CalledProcessError as err:
        detail = err.stderr.decode("utf-8", "replace").strip().splitlines()
        reason = detail[-1][:160] if detail else f"status {err.returncode}"
        raise RuntimeError(f"Unable to download {filename} from GitHub ({reason}).") from err
    except (OSError, subprocess.SubprocessError) as err:
        raise RuntimeError(f"Unable to download {filename} from GitHub.") from err
    finally:
        partial.unlink(missing_ok=True)


def load_chest_demo(log_message=None):
    """Fetch and verify only public assets, via Slicer's own sample-data loader."""
    import SampleData
    import slicer

    cache = Path(slicer.mrmlScene.GetCacheManager().GetRemoteCacheDirectory())
    for name, checksum in zip(FILES, CHECKSUMS):
        ensure_cached(cache, name, checksum, log_message)
    loader = SampleData.SampleDataLogic(logMessage=log_message)
    nodes = loader.downloadFromURL(
        uris=[BASE + name for name in FILES],
        fileNames=list(FILES),
        nodeNames=["Demo chest CT", "Demo lung masks"],
        checksums=list(CHECKSUMS),
        loadFileTypes=["VolumeFile", "SegmentationFile"],
    )
    if (len(nodes) != 2 or not nodes[0] or not nodes[1]
            or not nodes[0].IsA("vtkMRMLScalarVolumeNode")
            or not nodes[1].IsA("vtkMRMLSegmentationNode")):
        for node in nodes:
            if node and hasattr(node, "GetScene") and node.GetScene() == slicer.mrmlScene:
                slicer.mrmlScene.RemoveNode(node)
        raise RuntimeError("The public CT and its masks could not both be loaded.")
    volume, segmentation = nodes
    if not all(segmentation.GetSegmentation().GetSegmentIdBySegmentName(n) for n in LUNG_NAMES):
        for node in (volume, segmentation):
            slicer.mrmlScene.RemoveNode(node)
        raise RuntimeError("The sample segmentation does not contain both lung masks.")
    return volume, segmentation
