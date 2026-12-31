"""Én backup af alle Mate-apps: en zip-fil med hver apps egen backup i. Filen er ens i alle syv.

Hver app laver og læser selv sin del (se backup, look_backup og use_backup i mates.py). Ligger der
også billeder eller andre filer i den, er den en zip med <app>.json og files/, ellers bare en json.
"""

from __future__ import annotations

import json
import lzma
import re
import shutil
import tempfile
import time
import zipfile
import zlib
from collections.abc import Callable, Mapping
from contextlib import suppress
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

NAME = "mates.json"
VERSION = 1
MAX_JSON = 100 * 1024 * 1024
MAX_ALL = 4 * 1024 * 1024 * 1024
KEPT = "mates_backup"  # mappen i Home Assistant med de ugentlige
MOST, ROOM = 4, 500 * 1024 * 1024  # så mange bliver gemt, og så meget må de fylde i alt
BEFORE = "mate-backup-before.zip"
NAMED = re.compile(r"mate-backup-(\d{4}-\d\d-\d\d)\.zip")
STEP = 1024 * 1024
BROKEN = (zipfile.BadZipFile, zlib.error, lzma.LZMAError, EOFError, LookupError, TypeError,
          ValueError, RuntimeError, OverflowError)  # fmt: skip


class CopyError(ServiceValidationError):
    """Teksten er en nøgle, skærmen oversætter."""


@dataclass
class Box:
    """En samlet backup, der er pakket ud og set, men ikke brugt endnu."""

    folder: Path
    made: str
    settings: dict[str, Any]
    parts: dict[str, Path] = field(default_factory=dict)


def clean(folder: Path) -> None:
    shutil.rmtree(folder, ignore_errors=True)


def sweep() -> None:
    """Gik strømmen, eller blev Home Assistant genstartet, mens der lå en backup, er den her endnu.

    Kun vores egne mapper, og kun dem, der ikke er rørt i et døgn."""
    for folder in Path(tempfile.gettempdir()).glob("mates-*"):
        with suppress(OSError):
            if time.time() - folder.stat().st_mtime > 86400:
                clean(folder)


async def _run[T](hass: HomeAssistant, work: Callable[[], T]) -> T:
    """Læs eller skriv ved siden af. Det, der går galt, får en grund, man kan forstå."""
    try:
        return await hass.async_add_executor_job(work)
    except CopyError:
        raise
    except BROKEN as err:
        raise CopyError("backup") from err
    except OSError as err:
        raise CopyError("disk") from err


# --- den enkelte apps del ------------------------------------------------------------------


async def save(
    hass: HomeAssistant,
    app: str,
    version: int,
    data: Any,
    files: Mapping[str, Path] | None = None,
) -> Path:
    """Læg appens data i en fil i sin egen mappe. Den, der kalder, sletter mappen bagefter."""
    head = {"app": app, "version": version, "made": dt_util.now().isoformat(), "data": data}
    text = json.dumps(head, ensure_ascii=False)  # her, så intet ændrer sig, mens der skrives

    def write() -> Path:
        folder = Path(tempfile.mkdtemp(prefix="mates-"))
        try:
            if files is None:
                path = folder / f"{app}.json"
                path.write_text(text, encoding="utf-8")
                return path
            path = folder / f"{app}.zip"
            # En fil fra før 1980 (en computer uden ur) må ikke stoppe hele backuppen
            with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED, strict_timestamps=False) as box:
                box.writestr(f"{app}.json", text, zipfile.ZIP_DEFLATED)
                for name, file in files.items():
                    if file.is_file():
                        box.write(file, f"files/{name}")
        except BaseException:
            clean(folder)
            raise
        return path

    return await _run(hass, write)


async def load(hass: HomeAssistant, path: Path, app: str, version: int) -> Any:
    """Appens data fra en fil, som save har lavet. Indholdet skal appen selv tjekke."""

    def read() -> Any:
        if path.suffix == ".zip":
            with zipfile.ZipFile(path) as box:
                raw = _small(box, f"{app}.json")
        else:
            if path.stat().st_size > MAX_JSON:
                raise CopyError("backup")
            raw = path.read_bytes()
        head = json.loads(raw)
        if head["app"] != app:
            raise CopyError("backup")
        if int(head["version"]) > version:
            raise CopyError("newer")
        return head["data"]

    return await _run(hass, read)


async def unpack(
    hass: HomeAssistant,
    path: Path,
    wanted: Mapping[str, Path],
    limit: int,
    good: Callable[[bytes], Any],
) -> set[str]:
    """Skriv de filer, der mangler. wanted er {navn: hvor den skal ligge}. Svarer med de skrevne.

    Stedet kommer fra appen og aldrig fra zip-filen. Går det galt, bliver intet liggende."""

    def write() -> set[str]:
        done: set[str] = set()
        try:
            with zipfile.ZipFile(path) as box:
                inside = {i.filename: i for i in box.infolist()}
                for name, target in wanted.items():
                    info = inside.get(f"files/{name}")
                    if info is None or info.file_size > limit or target.exists():
                        continue
                    raw = _read(box, info, limit)
                    if raw is None or not good(raw):
                        continue
                    target.parent.mkdir(parents=True, exist_ok=True)
                    done.add(name)
                    target.write_bytes(raw)
        except BaseException:
            for name in done:
                wanted[name].unlink(missing_ok=True)
            raise
        return done

    return await _run(hass, write)


def _read(box: zipfile.ZipFile, info: zipfile.ZipInfo, limit: int) -> bytes | None:
    """En zip kan lyve om størrelsen, så der bliver aldrig læst mere end grænsen."""
    with box.open(info) as data:
        raw = data.read(limit + 1)
    return raw if len(raw) <= limit else None


def _small(box: zipfile.ZipFile, name: str) -> bytes:
    if (raw := _read(box, box.getinfo(name), MAX_JSON)) is None:
        raise CopyError("backup")
    return raw


# --- alle på én gang -----------------------------------------------------------------------


async def pack(hass: HomeAssistant, parts: Mapping[str, Path], settings: Any) -> Path:
    head = {"app": "mates", "version": VERSION, "made": dt_util.now().isoformat()}
    text = json.dumps({**head, "settings": settings}, ensure_ascii=False)

    def write() -> Path:
        folder = Path(tempfile.mkdtemp(prefix="mates-"))
        try:
            path = folder / "backup.zip"
            with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED, strict_timestamps=False) as box:
                box.writestr(NAME, text)
                for app, part in parts.items():
                    packed = zipfile.ZIP_STORED if part.suffix == ".zip" else zipfile.ZIP_DEFLATED
                    box.write(part, f"{app}{part.suffix}", packed)
        except BaseException:
            clean(folder)
            raise
        return path

    return await _run(hass, write)


async def look(hass: HomeAssistant, path: Path, apps: Mapping[str, str]) -> Box:
    """Pak ud ved siden af filen, hver app i sin egen mappe. Kun dem i apps bliver læst."""

    def read() -> Box:
        with zipfile.ZipFile(path) as box:
            head = json.loads(_small(box, NAME))
            if head["app"] != "mates":
                raise CopyError("backup")
            if int(head["version"]) > VERSION:
                raise CopyError("newer")
            settings = head.get("settings")
            made = datetime.fromisoformat(head["made"]).isoformat()
            out = Box(path.parent, made, settings if isinstance(settings, dict) else {})
            inside, left = {i.filename: i for i in box.infolist()}, MAX_ALL
            for app in apps:
                for kind, limit in (("json", MAX_JSON), ("zip", MAX_ALL)):
                    if (info := inside.get(f"{app}.{kind}")) is None:
                        continue
                    target = path.parent / app / f"{app}.{kind}"
                    target.parent.mkdir(exist_ok=True)
                    left = _copy(box, info, target, min(left, limit))
                    out.parts[app] = target
                    break
        return out

    return await _run(hass, read)


def _copy(box: zipfile.ZipFile, info: zipfile.ZipInfo, target: Path, left: int) -> int:
    with box.open(info) as source, target.open("wb") as file:
        while chunk := source.read(STEP):
            left -= len(chunk)
            if left < 0:
                raise CopyError("backup")
            file.write(chunk)
    return left


# --- den ugentlige -------------------------------------------------------------------------


async def kept(hass: HomeAssistant) -> list[dict[str, Any]]:
    """De ugentlige, der ligger her, den nyeste først."""

    def read() -> list[dict[str, Any]]:
        folder = Path(hass.config.path(KEPT))
        files = [f for f in folder.glob("mate-backup-*.zip") if NAMED.fullmatch(f.name)]
        rows = [
            {"name": f.name, "day": NAMED.fullmatch(f.name)[1], "size": f.stat().st_size}
            for f in files
        ]
        rows.sort(key=lambda r: r["day"], reverse=True)
        before = folder / BEFORE
        if before.is_file():
            stat = before.stat()
            rows.append(
                {
                    "name": BEFORE,
                    "before": True,
                    "size": stat.st_size,
                    "day": dt_util.as_local(dt_util.utc_from_timestamp(stat.st_mtime))
                    .date()
                    .isoformat(),
                }
            )
        return rows

    return await _run(hass, read)


async def keep(hass: HomeAssistant, path: Path, *, before: bool = False) -> None:
    """Gem den, og smid de ældste ud. Den nyeste bliver altid."""
    name = BEFORE if before else f"mate-backup-{dt_util.now():%Y-%m-%d}.zip"

    def write() -> None:
        folder = Path(hass.config.path(KEPT))
        folder.mkdir(exist_ok=True)
        size = path.stat().st_size
        if shutil.disk_usage(folder).free < 2 * size + ROOM:
            raise CopyError("disk")  # Home Assistant selv skal også have plads
        part = folder / f"{name}.part"
        try:
            shutil.copyfile(path, part)
            part.replace(folder / name)
        finally:
            part.unlink(missing_ok=True)
        if before:
            return
        files = sorted((f for f in folder.glob("*.zip") if NAMED.fullmatch(f.name)), reverse=True)
        total = 0
        for i, file in enumerate(files):
            total += file.stat().st_size
            if i and (i >= MOST or total > ROOM):
                file.unlink()

    await _run(hass, write)


async def borrow(hass: HomeAssistant, name: str) -> Path:
    """En kopi af en af de ugentlige i sin egen mappe, så den selv ikke bliver rørt."""

    def write() -> Path:
        if name != BEFORE and not NAMED.fullmatch(name):
            raise CopyError("again")
        file = Path(hass.config.path(KEPT)) / name
        if not file.is_file():
            raise CopyError("again")
        folder = Path(tempfile.mkdtemp(prefix="mates-"))
        try:
            shutil.copyfile(file, folder / "all.zip")
        except BaseException:
            clean(folder)
            raise
        return folder / "all.zip"

    return await _run(hass, write)
