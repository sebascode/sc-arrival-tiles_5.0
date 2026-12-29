"""Actualización de Windows desde las publicaciones de GitHub (solo biblioteca estándar).

La suma SHA-256 detecta una descarga rota; la confianza en el contenido es la de la cuenta de GitHub.
"""
import hashlib, json, pathlib, re, shutil, time, urllib.request, zipfile

from version import VERSION

REPO = "sebascode/sc-arrival-tiles_5.0"
LATEST = f"https://api.github.com/repos/{REPO}/releases/latest"
ZIP = "ArrivalTitles-windows.zip"
MSI = "ArrivalTitles-windows.msi"


def _numbers(tag):
    found = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", tag)
    return tuple(map(int, found.groups())) if found else None


def newer(tag, current=VERSION):
    return bool(_numbers(tag)) and _numbers(tag) > (_numbers(current) or (0, 0, 0))


def _get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "arrival-titles"})
    return urllib.request.urlopen(request, timeout=20)


def check(current=VERSION, asset=ZIP):
    """(etiqueta, url, url de la suma) si hay una versión más nueva; si no, None."""
    with _get(LATEST) as response:
        release = json.load(response)
    assets = {a["name"]: a["browser_download_url"] for a in release.get("assets", [])}
    tag = release.get("tag_name", "")
    if newer(tag, current) and asset in assets and asset + ".sha256" in assets:
        return tag, assets[asset], assets[asset + ".sha256"]
    return None


def download(found, folder):
    """Baja y comprueba. Devuelve el MSI, o la carpeta extraída si es un zip."""
    _, url, sum_url = found
    name = MSI if url.endswith(".msi") else ZIP
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    archive = folder / name
    with _get(url) as response, open(archive, "wb") as out:
        shutil.copyfileobj(response, out)
    with _get(sum_url) as response:
        expected = response.read().decode().split()[0].lower()
    with open(archive, "rb") as data:
        if hashlib.file_digest(data, "sha256").hexdigest() != expected:
            raise ValueError("la descarga no coincide con su suma")
    if name == MSI:
        return archive
    with zipfile.ZipFile(archive) as content:
        content.extractall(folder / "new")
    return folder / "new" / "ArrivalTitles"


def _remove(path):
    if path.is_dir():
        shutil.rmtree(path, ignore_errors=True)
    else:
        path.unlink(missing_ok=True)


def _aside(path, tries):
    old = path.with_name(path.name + ".old")
    _remove(old)
    for attempt in range(tries):  # Windows tarda en soltar los archivos
        try:
            path.rename(old)
            return old
        except OSError:
            if attempt == tries - 1:
                raise
            time.sleep(0.5)


def install(source, target, tries=20):
    """Sustituye el contenido de target; si algo falla, deja lo que había."""
    source, target = pathlib.Path(source), pathlib.Path(target)
    moved = []
    try:
        for item in source.iterdir():
            path = target / item.name
            old = _aside(path, tries) if path.exists() else None
            moved.append((path, old))
            (shutil.copytree if item.is_dir() else shutil.copy2)(item, path)
    except OSError:
        for path, old in reversed(moved):
            _remove(path)
            if old:
                old.rename(path)
        raise
    for _, old in moved:
        if old:
            _remove(old)
