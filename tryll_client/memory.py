"""Memory-consumption snapshot types returned by GetMemoryConsumption."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum
from typing import Any, Mapping

__all__ = [
    "MemoryTier",
    "MemoryOwnerKind",
    "InferenceConsumerClass",
    "MemoryComponentDevice",
    "MemoryComponent",
    "MemoryDevice",
    "MemorySnapshot",
]


class MemoryTier(IntEnum):
    Measured = 0
    Derived = 1
    Estimated = 2


class MemoryOwnerKind(IntEnum):
    Process = 0
    Device = 1
    Model = 2
    AgentNode = 3
    Storage = 4
    Unattributed = 5


class InferenceConsumerClass(IntEnum):
    Unspecified = 0
    InteractiveVisible = 1
    InteractiveBuffered = 2
    Background = 3


@dataclass(frozen=True)
class MemoryComponentDevice:
    device_index: int = -1
    bytes: int = 0
    compute_bytes: int = 0


@dataclass(frozen=True)
class MemoryComponent:
    kind: str = ""
    name: str = ""
    owner: MemoryOwnerKind = MemoryOwnerKind.Model
    tier: MemoryTier = MemoryTier.Measured
    estimate_basis: str = ""
    ram_bytes: int = 0
    vram_bytes: int = 0
    ram_bytes_high: int = 0
    device_index: int = -1
    per_device: tuple[MemoryComponentDevice, ...] = ()
    session_id: int = 0
    agent_id: int = 0
    node_name: str = ""
    used_tokens: int = 0
    capacity_tokens: int = 0
    resident: bool = True
    occupancy_stale: bool = False
    compute_bytes: int = 0
    consumer_class: InferenceConsumerClass = InferenceConsumerClass.Unspecified
    last_turn_at_ms: int = 0


@dataclass(frozen=True)
class MemoryDevice:
    index: int = -1
    name: str = ""
    description: str = ""
    kind: str = ""
    total_bytes: int = 0
    free_bytes: int = 0
    self_model_bytes: int = 0
    self_context_bytes: int = 0
    self_compute_bytes: int = 0
    other_bytes: int = 0

    @property
    def self_bytes(self) -> int:
        return self.self_model_bytes + self.self_context_bytes + self.self_compute_bytes


@dataclass(frozen=True)
class MemorySnapshot:
    captured_at_ms: int = 0
    process_working_set_bytes: int = 0
    process_private_bytes: int = 0
    process_available: bool = False
    backend_initialized: bool = False
    unattributed_ram_bytes: int = 0
    devices: tuple[MemoryDevice, ...] = field(default_factory=tuple)
    components: tuple[MemoryComponent, ...] = field(default_factory=tuple)


def _as_dict(obj: Any) -> Mapping[str, Any]:
    if obj is None:
        return {}
    if isinstance(obj, Mapping):
        return obj
    if hasattr(obj, "__dict__"):
        return vars(obj)
    return {}


def _int_field(src: Mapping[str, Any], key: str, default: int) -> int:
    value = src.get(key, default)
    if value is None:
        return default
    return int(value)


def snapshot_from_fields(fields: Mapping[str, Any]) -> MemorySnapshot:
    """Build a public snapshot from a decoded GetMemoryConsumptionResponse fields dict."""
    raw = fields.get("snapshot")
    if raw is not None:
        src = _as_dict(raw)
    elif any(k in fields for k in (
        "captured_at_ms",
        "process_available",
        "process_working_set_bytes",
        "devices",
        "components",
    )):
        # Tests and callers may pass the snapshot dict directly.
        src = fields
    else:
        raise ValueError(
            "GetMemoryConsumptionResponse has no snapshot "
            "(decode fallback missing or response was empty)"
        )

    devices: list[MemoryDevice] = []
    for d in src.get("devices") or ():
        dd = _as_dict(d)
        devices.append(MemoryDevice(
            index=_int_field(dd, "index", -1),
            name=dd.get("name") or "",
            description=dd.get("description") or "",
            kind=dd.get("kind") or "",
            total_bytes=int(dd.get("total_bytes") or 0),
            free_bytes=int(dd.get("free_bytes") or 0),
            self_model_bytes=int(dd.get("self_model_bytes") or 0),
            self_context_bytes=int(dd.get("self_context_bytes") or 0),
            self_compute_bytes=int(dd.get("self_compute_bytes") or 0),
            other_bytes=int(dd.get("other_bytes") or 0),
        ))

    components: list[MemoryComponent] = []
    for c in src.get("components") or ():
        cd = _as_dict(c)
        per: list[MemoryComponentDevice] = []
        for p in cd.get("per_device") or ():
            pd = _as_dict(p)
            per.append(MemoryComponentDevice(
                device_index=_int_field(pd, "device_index", -1),
                bytes=int(pd.get("bytes") or 0),
                compute_bytes=int(pd.get("compute_bytes") or 0),
            ))
        owner = cd.get("owner", MemoryOwnerKind.Model)
        tier = cd.get("tier", MemoryTier.Measured)
        consumer = cd.get("consumer_class", InferenceConsumerClass.Unspecified)
        components.append(MemoryComponent(
            kind=cd.get("kind") or "",
            name=cd.get("name") or "",
            owner=MemoryOwnerKind(int(owner)),
            tier=MemoryTier(int(tier)),
            estimate_basis=cd.get("estimate_basis") or "",
            ram_bytes=int(cd.get("ram_bytes") or 0),
            vram_bytes=int(cd.get("vram_bytes") or 0),
            ram_bytes_high=int(cd.get("ram_bytes_high") or 0),
            device_index=_int_field(cd, "device_index", -1),
            per_device=tuple(per),
            session_id=int(cd.get("session_id") or 0),
            agent_id=int(cd.get("agent_id") or 0),
            node_name=cd.get("node_name") or "",
            used_tokens=int(cd.get("used_tokens") or 0),
            capacity_tokens=int(cd.get("capacity_tokens") or 0),
            resident=bool(cd.get("resident", True)),
            occupancy_stale=bool(cd.get("occupancy_stale", False)),
            compute_bytes=int(cd.get("compute_bytes") or 0),
            consumer_class=InferenceConsumerClass(int(consumer)),
            last_turn_at_ms=int(cd.get("last_turn_at_ms") or 0),
        ))

    return MemorySnapshot(
        captured_at_ms=int(src.get("captured_at_ms") or 0),
        process_working_set_bytes=int(src.get("process_working_set_bytes") or 0),
        process_private_bytes=int(src.get("process_private_bytes") or 0),
        process_available=bool(src.get("process_available", False)),
        backend_initialized=bool(src.get("backend_initialized", False)),
        unattributed_ram_bytes=int(src.get("unattributed_ram_bytes") or 0),
        devices=tuple(devices),
        components=tuple(components),
    )
