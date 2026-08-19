"""Helpers to read KiCAD symbol/footprint libraries from the snap install."""

from __future__ import annotations

import copy
from pathlib import Path

import sexpdata
from sexpdata import Symbol

KICAD_SHARE = Path("/snap/kicad/current/usr/share/kicad")
SYM_DIR = KICAD_SHARE / "symbols"
FP_DIR = KICAD_SHARE / "footprints"

_lib_cache: dict[str, list] = {}


def _load_symbol_lib(libname: str) -> list:
    if libname not in _lib_cache:
        text = (SYM_DIR / f"{libname}.kicad_sym").read_text()
        _lib_cache[libname] = sexpdata.loads(text)
    return _lib_cache[libname]


def _find_symbol(lib_sexpr: list, name: str) -> list | None:
    for item in lib_sexpr:
        if (
            isinstance(item, list)
            and len(item) >= 2
            and item[0] == Symbol("symbol")
            and item[1] == name
        ):
            return item
    return None


def _get_child(sx: list, key: str) -> list | None:
    for item in sx:
        if isinstance(item, list) and item and item[0] == Symbol(key):
            return item
    return None


def _get_children(sx: list, key: str) -> list[list]:
    return [i for i in sx if isinstance(i, list) and i and i[0] == Symbol(key)]


def resolve_symbol(libname: str, name: str) -> list:
    """Return a fully-resolved (no `extends`) copy of a library symbol.

    Derived symbols get the parent's drawing units renamed to the derived
    symbol's name, with the derived symbol's own properties taking priority.
    """
    lib = _load_symbol_lib(libname)
    sym = _find_symbol(lib, name)
    if sym is None:
        raise KeyError(f"symbol {name} not in {libname}")
    sym = copy.deepcopy(sym)
    ext = _get_child(sym, "extends")
    if ext is None:
        return sym
    parent = resolve_symbol(libname, ext[1])
    merged = copy.deepcopy(parent)
    merged[1] = name
    # Drop parent properties that the child overrides, then splice child's in.
    child_props = {p[1]: p for p in _get_children(sym, "property")}
    out = [merged[0], merged[1]]
    for item in merged[2:]:
        if isinstance(item, list) and item and item[0] == Symbol("property"):
            if item[1] in child_props:
                out.append(child_props.pop(item[1]))
                continue
        # Rename drawing sub-units PARENT_x_y -> CHILD_x_y
        if isinstance(item, list) and item and item[0] == Symbol("symbol"):
            item = copy.deepcopy(item)
            item[1] = name + item[1][len(parent[1]):]
        out.append(item)
    # any child-only properties
    out.extend(child_props.values())
    return out


def symbol_pins(sym: list) -> list[dict]:
    """All pins of a resolved symbol: number, name, x, y, angle, length, etype."""
    pins = []
    for unit in _get_children(sym, "symbol"):
        for pin in _get_children(unit, "pin"):
            at = _get_child(pin, "at")
            name = _get_child(pin, "name")
            number = _get_child(pin, "number")
            length = _get_child(pin, "length")
            pins.append(
                {
                    "number": str(number[1]),
                    "name": str(name[1]),
                    "x": float(at[1]),
                    "y": float(at[2]),
                    "angle": float(at[3]) if len(at) > 3 else 0.0,
                    "length": float(length[1]),
                    "etype": str(pin[1]),
                    "unit": str(unit[1]),
                }
            )
    return pins


def symbol_property(sym: list, key: str) -> str | None:
    for p in _get_children(sym, "property"):
        if p[1] == key:
            return p[2]
    return None


def footprint_exists(fp_id: str) -> bool:
    lib, name = fp_id.split(":")
    return (FP_DIR / f"{lib}.pretty" / f"{name}.kicad_mod").is_file()


def dumps(sx) -> str:
    return sexpdata.dumps(sx)
