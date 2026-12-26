"""The clean round record.

Times are seconds after the end of freeze time, so buy-phase events are negative.
Positions are in centimetres. Every id is a string from the feed; join on ids, not names.
"""
from dataclasses import dataclass
from typing import Any, Literal, Self

XY = tuple[float, float]
XYZ = tuple[float, float, float]
KillKind = Literal["kill", "teamkill", "selfkill"]


def _tuple(value: Any) -> Any:
    return None if value is None else tuple(value)


@dataclass(frozen=True, slots=True)
class Team:
    id: str
    name: str
    score_before: int  # rounds won before this one


@dataclass(frozen=True, slots=True)
class Player:
    """An active player at the end of freeze time."""
    id: str
    name: str
    team_id: str
    agent: str
    loadout_value: int
    money: int
    armor: int
    items: tuple[str, ...]
    ability_charges: dict[str, int | None]
    ultimate_points: int | None
    position: XY | None


@dataclass(frozen=True, slots=True)
class Kill:
    t: float
    kind: KillKind
    killer_id: str
    victim_id: str
    weapon: str | None
    killer_position: XY | None
    victim_position: XY | None


@dataclass(frozen=True, slots=True)
class Cast:
    t: float
    player_id: str
    ability: str
    feed_position: XY | None  # can lag the real position by several metres
    position: XYZ | None  # exact, from the supplement; None if it has no reliable value
    view: XYZ | None  # aim direction, not an angle


@dataclass(frozen=True, slots=True)
class Plant:
    t: float
    player_id: str | None  # None when the feed credits the team only
    position: XY | None
    after_win: bool  # planted once the round was already won, so it did not affect the result


@dataclass(frozen=True, slots=True)
class Round:
    series_id: str
    game_id: str
    session: int
    event: str
    map: str
    patch: str
    map_started_at: str
    freeze_ended_at: str
    number: int  # void rounds are skipped
    feed_number: int  # the feed's own number, which counts void rounds
    pistol: bool
    awarded: bool  # given to a team without being played
    low_rate_positions: bool  # movement sampled about once a second, so cast positions are rougher
    attacker: Team
    defender: Team
    players: tuple[Player, ...]
    winner_id: str
    win_type: str | None
    won_at: float
    kills: tuple[Kill, ...]
    casts: tuple[Cast, ...]
    plant: Plant | None
    defused_at: float | None
    exploded_at: float | None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Self:
        plant = d["plant"]
        return cls(**{
            **d,
            "attacker": Team(**d["attacker"]),
            "defender": Team(**d["defender"]),
            "players": tuple(
                Player(**{**p, "items": tuple(p["items"]), "position": _tuple(p["position"])}) for p in d["players"]),
            "kills": tuple(
                Kill(**{**k, "killer_position": _tuple(k["killer_position"]),
                        "victim_position": _tuple(k["victim_position"])}) for k in d["kills"]),
            "casts": tuple(
                Cast(**{**c, "feed_position": _tuple(c["feed_position"]), "position": _tuple(c["position"]),
                        "view": _tuple(c["view"])}) for c in d["casts"]),
            "plant": Plant(**{**plant, "position": _tuple(plant["position"])}) if plant else None,
        })
