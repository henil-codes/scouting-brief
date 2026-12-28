"""Write the made-up version of the app's JSON to fixtures/synthetic/.

python -m pipeline.export.synthetic

Invents teams, maps and rounds, then runs them through the real engine and export. The seed is
fixed, so the files only change when the code does. Nothing here is based on the match data.
"""
import random
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from pipeline.export.build import build, write
from pipeline.paths import ROOT
from pipeline.schema import Cast, Kill, Plant, Player, Round, Team

OUT = ROOT / "fixtures" / "synthetic"
MAPS = ("lanternfall", "mirewood", "saltworks")
RARE_MAP = "underpass"  # too few league rounds, like Summit in the real data
MATCHES = 200
ROUNDS = 20
SPOTS = 6  # places on each map where things tend to happen
START = datetime(2030, 1, 1, tzinfo=timezone.utc)


@dataclass(frozen=True)
class Habits:
    id: str
    name: str
    operator: tuple[float, float]  # chance on a full buy: attack, defence
    early: tuple[float, float]  # average early abilities: attack, defence
    swing: float  # how much the habits change from match to match
    favourite: int  # the spot this team likes best


TEAMS = (
    Habits("s1", "Paper Comets", (0.05, 0.60), (5.2, 3.0), 0.5, 1),
    Habits("s2", "Velvet Anvils", (0.05, 0.15), (3.4, 4.1), 0.5, 2),
    Habits("s3", "Tin Lighthouse", (0.35, 0.45), (4.6, 2.4), 1.0, 3),
    Habits("s4", "Quiet Tractors", (0.10, 0.30), (4.0, 3.0), 1.5, 4),
    Habits("s5", "Marble Otters", (0.10, 0.40), (4.4, 3.4), 1.5, 5),
    Habits("s6", "Copper Umbrellas", (0.15, 0.35), (4.1, 3.1), 1.0, 0),
)
RETIRED = Habits("s7", "Sunday Glaciers", (0.05, 0.60), (5.0, 2.5), 0.5, 1)  # stops playing early: old evidence
NEWCOMER = Habits("s8", "Borrowed Kites", (0.50, 0.50), (5.0, 4.0), 0.5, 2)  # one match: not enough data


def rounds() -> Iterator[Round]:
    rng = random.Random(2030)
    for n in range(MATCHES):
        pool = TEAMS + ((RETIRED,) if n < MATCHES // 3 else ())
        a, b = rng.sample(pool, 2)
        if n == MATCHES - 1:
            a, b = NEWCOMER, TEAMS[0]
        yield from _match(rng, n, a, b, RARE_MAP if n % 67 == 40 else MAPS[n % len(MAPS)])


def _match(rng: random.Random, n: int, a: Habits, b: Habits, map: str) -> Iterator[Round]:
    when = START + timedelta(hours=36 * n)
    mood = {t.id: t.swing * rng.uniform(-1, 1) for t in (a, b)}
    score = {a.id: 0, b.id: 0}
    for number in range(1, ROUNDS + 1):
        attacker, defender = (a, b) if number <= ROUNDS // 2 else (b, a)
        winner = rng.choice((a, b)).id
        yield _round(rng, n, when, map, number, attacker, defender, mood, score, winner)
        score[winner] += 1


def _round(rng: random.Random, n: int, when: datetime, map: str, number: int, attacker: Habits, defender: Habits,
           mood: dict[str, float], score: dict[str, int], winner: str) -> Round:
    pistol = number in (1, ROUNDS // 2 + 1)
    full = not pistol and rng.random() < 0.8
    players: list[Player] = []
    casts: list[Cast] = []
    kills: list[Kill] = []
    for side, team in enumerate((attacker, defender)):
        # The third team changes three players late on, which triggers the roster warning.
        roster = "new" if team.id == "s3" and n > MATCHES * 0.9 else ""
        ids = [f"{team.id}-{roster if i < 3 else ''}p{i}" for i in range(5)]
        chance = min(1.0, max(0.0, team.operator[side] + 0.2 * mood[team.id]))
        held = full and rng.random() < chance
        players += [Player(p, f"Synthetic {p}", team.id, "fake-agent", 4200 if full else 1000, 0, 50,
                           ("operator",) if held and i == 0 else ("fake-rifle",), {}, None, None)
                    for i, p in enumerate(ids)]
        early = team.early[side] + mood[team.id]
        for _ in range(sum(rng.random() < early / 10 for _ in range(10))):
            x, y = _spot(rng, map, side, team)
            located = rng.random() < 0.97
            casts.append(Cast(round(rng.uniform(0, 20), 3), rng.choice(ids), "fake-smoke", None,
                              (x, y, 0.0) if located else None, None))
        rival = defender if side == 0 else attacker
        if held and rng.random() < 0.6:
            kills.append(Kill(round(rng.uniform(10, 60), 3), "kill", ids[0], f"{rival.id}-p4", "operator",
                              _spot(rng, map, side, team), None))
        kills.append(Kill(round(rng.uniform(15, 80), 3), "kill", ids[4], f"{rival.id}-p4", "fake-rifle", None, None))
    plant = Plant(round(rng.uniform(30, 90), 3), players[4].id, None, False) if rng.random() < 0.65 else None
    stamp = when.isoformat().replace("+00:00", "Z")
    return Round(
        f"synthetic-{n:03d}", f"synthetic-{n:03d}-1", 1, f"Synthetic Cup {when.year}", map, "0.1", stamp, stamp, number,
        number, pistol, False, False, Team(attacker.id, attacker.name, score[attacker.id]),
        Team(defender.id, defender.name, score[defender.id]), tuple(players), winner, "madeUpWin", 95.0,
        tuple(sorted(kills, key=lambda k: k.t)), tuple(sorted(casts, key=lambda c: c.t)), plant, None, None)


def _spot(rng: random.Random, map: str, side: int, team: Habits) -> tuple[float, float]:
    """A made-up position in centimetres, near one of the map's spots. Half the time it is the team's favourite."""
    spot = team.favourite if rng.random() < 0.5 else rng.randrange(SPOTS)
    place = random.Random(f"{map}-{side}-{spot}")  # the same place every time
    return place.uniform(-6000, 6000) + rng.gauss(0, 900), place.uniform(-6000, 6000) + rng.gauss(0, 900)


def main() -> int:
    files = build(rounds(), synthetic=True)
    size = write(OUT, files)
    print(f"Wrote {len(files)} synthetic files ({size / 1e6:.1f} MB) to {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
