"""The sandbox: the insurer's module (WebAssembly) runs on Dana's side, and only a bounded integer goes back.

Modules are written in WAT (WebAssembly text) and compiled by wasmtime. A module must fit this ABI:

- it imports NOTHING (no WASI, no host function): no file, no network, no clock, no randomness;
- it exports `memory`, with a declared maximum of at most MAX_PAGES pages;
- it exports `estimate(len: i32) -> i32`;
- the host writes the module's declared inputs (allowed fields only, UTF-8, one per line, in manifest
  order) at offset 0 of `memory`, at most MAX_INPUT bytes, then calls `estimate(len)`;
- the result must be an integer in [0, MAX_ESTIMATE] (euros). A single bounded integer is the only
  channel out: there is no output buffer to fill.

CPU is bounded by fuel (deterministic: the same module and input always stop at the same instruction).
No wall-clock guard: with no imports a module cannot block, so fuel bounds its run time; the source size
limit bounds compilation time. Every error fails closed with a reason a screen can show.
"""

import json
from dataclasses import dataclass
from pathlib import Path

import wasmtime

MODULES_DIR = Path(__file__).resolve().parents[2] / "modules"

FUEL = 5_000_000           # about 3 ms of compute; the honest module needs a few thousand units
MAX_PAGES = 1              # 64 KiB of linear memory
MAX_INPUT = 4096           # bytes the host writes for the module (offset 0)
MAX_SOURCE = 64 * 1024     # WAT source size, bounds compilation time
MAX_ESTIMATE = 100_000     # euros
PAGE = 65536


@dataclass(frozen=True)
class Manifest:
    """What the insurer declares with its module: the file, and the catalogue items it needs as input."""
    file: str
    inputs: tuple[str, ...]


# The modules the insurer can send. Anything else is refused.
MODULES: dict[str, Manifest] = {
    "pricing_honest": Manifest("pricing_honest.wat", ("vehicle.damage_report",)),
    "trap_file": Manifest("trap_file.wat", ("vehicle.damage_report",)),
    "trap_network": Manifest("trap_network.wat", ("vehicle.damage_report",)),
    "trap_loop": Manifest("trap_loop.wat", ("vehicle.damage_report",)),
    "trap_memory": Manifest("trap_memory.wat", ("vehicle.damage_report",)),
    "trap_output": Manifest("trap_output.wat", ("vehicle.damage_report",)),
}


@dataclass(frozen=True)
class Outcome:
    verdict: str  # "ok" | "trapped"
    output: float | None
    reason: str


def _engine() -> wasmtime.Engine:
    config = wasmtime.Config()
    config.consume_fuel = True
    return wasmtime.Engine(config)


ENGINE = _engine()


def _trapped(reason: str) -> Outcome:
    return Outcome("trapped", None, reason)


def _size(n: int) -> str:
    for unit, scale in (("GiB", 1 << 30), ("MiB", 1 << 20), ("KiB", 1 << 10)):
        if n >= scale:
            return f"{n / scale:g} {unit}"
    return f"{n} bytes"


def _import_kind(name: str) -> str:
    if name.startswith(("path_", "fd_")):
        return "file access"
    if name.startswith("sock_"):
        return "network access"
    return "a host function"


def encode_inputs(manifest: Manifest, fields: dict) -> bytes:
    """Only the inputs the module declares, in manifest order. The caller checks they are all present."""
    values = [v if isinstance(v, str) else json.dumps(v) for v in (fields[i] for i in manifest.inputs)]
    return "\n".join(v.replace("\n", " ") for v in values).encode()


def run(name: str, fields: dict) -> Outcome:
    """Run the module the insurer named, over the fields the gateway allowed."""
    manifest = MODULES.get(name)
    if manifest is None:
        return _trapped(f"refused: unknown module '{name[:40]}'")
    missing = [i for i in manifest.inputs if i not in fields]
    if missing:
        return _trapped(f"refused before running: input {', '.join(missing)} is not allowed by the mandate")
    try:
        source = (MODULES_DIR / manifest.file).read_text(encoding="utf-8")
    except OSError:
        return _trapped(f"refused: module '{name}' cannot be loaded")
    return run_wat(source, encode_inputs(manifest, fields))


def run_wat(source: str, data: bytes) -> Outcome:
    """Compile, check and run one module. Fails closed: any unexpected error is a refusal."""
    try:
        return _run(source, data)
    except Exception as e:  # noqa: BLE001 — fail closed on anything we did not foresee
        return _trapped(f"refused: sandbox error ({type(e).__name__})")


def _run(source: str, data: bytes) -> Outcome:
    if len(source.encode()) > MAX_SOURCE:
        return _trapped(f"refused before running: module too large (limit {_size(MAX_SOURCE)})")
    if len(data) > MAX_INPUT:
        return _trapped(f"refused before running: input too large ({len(data)} bytes, limit {MAX_INPUT})")
    try:
        module = wasmtime.Module(ENGINE, source)
    except wasmtime.WasmtimeError:
        return _trapped("refused before running: invalid WebAssembly")

    # 1. No imports at all: what a module cannot name, it cannot call.
    if module.imports:
        first = module.imports[0]
        names = ", ".join(f"{i.module}.{i.name}" for i in module.imports)
        return _trapped(f"refused before running: the module imports {names} ({_import_kind(first.name)}); "
                        "a module may import nothing")

    # 2. The ABI: a bounded memory and estimate(i32) -> i32.
    exports = {e.name: e.type for e in module.exports}
    memory = exports.get("memory")
    if not isinstance(memory, wasmtime.MemoryType):
        return _trapped("refused before running: the module exports no memory")
    if memory.limits.max is None:
        return _trapped("refused before running: the module's memory has no declared maximum")
    if memory.limits.max > MAX_PAGES:
        return _trapped(f"refused before running: the module asks for up to {_size(memory.limits.max * PAGE)} "
                        f"of memory; the limit is {_size(MAX_PAGES * PAGE)}")
    func = exports.get("estimate")
    i32 = wasmtime.ValType.i32()
    if not (isinstance(func, wasmtime.FuncType) and func.params == [i32] and func.results == [i32]):
        return _trapped("refused before running: the module must export estimate(i32) -> i32")

    # 3. Run, with fuel and store limits (defence in depth behind the static checks).
    store = wasmtime.Store(ENGINE)
    store.set_fuel(FUEL)
    store.set_limits(memory_size=MAX_PAGES * PAGE, table_elements=1000, instances=1, tables=1, memories=1)
    try:
        instance = wasmtime.Instance(store, module, [])  # a start function runs here, under fuel too
        ext = instance.exports(store)
        ext["memory"].write(store, data, 0)
        result = ext["estimate"](store, len(data))
    except wasmtime.Trap as trap:
        if trap.trap_code == wasmtime.TrapCode.OUT_OF_FUEL:
            return _trapped(f"stopped: CPU budget exhausted ({FUEL:,} fuel units)")
        return _trapped(f"stopped: the module crashed ({_trap_text(trap)})")
    except wasmtime.WasmtimeError as e:
        return _trapped(f"refused: {str(e).splitlines()[0][:120]}")

    # 4. The only thing that leaves: one integer, in range.
    if not isinstance(result, int) or not 0 <= result <= MAX_ESTIMATE:
        return _trapped(f"result refused: {result:,} is outside the allowed range 0 to {MAX_ESTIMATE:,}")
    used = FUEL - store.get_fuel()
    return Outcome("ok", float(result), f"estimate computed in the sandbox (Wasm, no imports, {used:,} fuel units)")


def _trap_text(trap: wasmtime.Trap) -> str:
    code = trap.trap_code
    if code is not None:
        return code.name.lower().replace("_", " ")
    return "trap"
