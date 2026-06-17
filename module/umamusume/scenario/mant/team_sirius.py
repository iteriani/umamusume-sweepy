# Team Sirius Fixed Schedule Configuration
#
# This module defines the fixed schedule for Team Sirius runs in the MANT scenario.
# Team Sirius events are triggered by clicking the TRIP button on specific turns
# (same mechanism as Riko outings). The bot forces TRIP on event turns.
#
# Riko support can be "flexed" on designated turns when the bot needs to
# recover energy or mood (used as an alternative to rest).
#
# Reference: https://www.youtube.com/watch?v=eqF02AaUQvQ&t=70s

# ── Turn ↔ Date mapping reference ──
# Junior:  1-24  (Early Jul Y1 → Late Dec Y1)
# Classic: 25-48 (Early Jan Y2 → Late Dec Y2)
# Senior:  49-72 (Early Jan Y3 → Late Dec Y3)
#
# Each "half-month" = 1 turn.
# Early Jan = turn 1/25/49, Late Jan = turn 2/26/50, ...
# Early Jul = turn 13/37/61, Late Dec = turn 24/48/72


# ── Team Sirius Fixed Events ──
# These turns require the bot to click TRIP to trigger the Team Sirius card event.
# The bot MUST NOT rest/train on these turns.
TEAM_SIRIUS_EVENTS = {
    42: {
        "name": "I Shall Have the Last Laugh",
        "character": "Mejiro McQueen",
        "date": "Classic Late Sep",
    },
    45: {
        "name": "The 'Scenery' that Lies Beyond",
        "character": "Silence Suzuka",
        "date": "Classic Early Nov",
    },
    49: {
        "name": "The Secret to her Success",
        "character": "Rice Shower",
        "date": "Senior Early Jan",
    },
    52: {
        "name": "It's Tough Being a Little Sister",
        "character": "Narita Brian",
        "date": "Senior Late Feb",
    },
    59: {
        "name": "I Want to Share My Dream",
        "character": "Special Week",
        "date": "Senior Early Jun",
    },
    60: {
        "name": "The Meaning of Support",
        "character": "Team Sirius",
        "date": "Senior Late Jun",
    },
}


# ── Riko Flex Turns ──
# On these turns, the bot can use Riko (trip/outing) instead of training
# when it needs to recover energy or mood. These are the "spare" turns
# where neither a fixed event nor a mandatory race is scheduled.
TEAM_SIRIUS_RIKO_FLEX_TURNS = {
    # Classic year
    26,   # Classic Late Jan
    27,   # Classic Early Feb
    28,   # Classic Late Feb
    # Senior year
    51,   # Senior Early Feb
    53,   # Senior Early Mar
    54,   # Senior Late Mar
    55,   # Senior Early Apr
    56,   # Senior Late Apr
}


# ── Team Sirius Mandatory Race Schedule ──
# Race IDs the bot must enter. These populate extra_race_list.
# Format: {turn: [race_id, ...]}
TEAM_SIRIUS_RACES = {
    # Classic Year
    27: [2066],          # Early Feb:  Kisaragi Sho (G3)
    29: [2076],          # Early Mar:  Yayoi Sho (G2)
    30: [2080],          # Late Mar:   Spring Stakes (G2)
    31: [2086],          # Early Apr:  Satsuki Sho (G1)
    33: [2094],          # Early May:  NHK Mile Cup (G1)
    34: [2101],          # Late May:   Tokyo Yushun / Japanese Derby (G1)
    43: [2093],          # Early Oct:  Kyoto Shimbun Hai (G2) - after McQueen event
    44: [2171],          # Late Oct:   Kikka Sho (G1)
    46: [2192],          # Late Nov:   Mile Championship (G1)
    47: [2196],          # Early Dec:  Champions Cup (G1) or Queen Elizabeth II Cup
    48: [2205],          # Late Dec:   Arima Kinen (G1)

    # Senior Year
    57: [2275],          # Early May:  Victoria Mile (G1)
    58: [2281],          # Late May:   Meguro Kinen (G2) — flex race
    60: [2293],          # Late Jun:   Takarazuka Kinen (G1)
    66: [2328],          # Late Sep:   All Comers (G2)
    67: [2336],          # Early Oct:  Mainichi Okan (G2)
    68: [2347],          # Late Oct:   Tenno Sho Autumn (G1)
    70: [2361],          # Late Nov:   Japan Cup (G1)
    72: [2376],          # Late Dec:   Arima Kinen (G1)
}


def get_team_sirius_race_list():
    """Return a flat list of all race IDs in the Team Sirius schedule."""
    race_ids = []
    for turn_races in TEAM_SIRIUS_RACES.values():
        race_ids.extend(turn_races)
    return race_ids


def is_team_sirius_event_turn(turn):
    """Check if the given turn is a fixed Team Sirius event turn."""
    return turn in TEAM_SIRIUS_EVENTS


def is_team_sirius_riko_flex_turn(turn):
    """Check if the given turn is a Riko flex turn."""
    return turn in TEAM_SIRIUS_RIKO_FLEX_TURNS


def get_team_sirius_event(turn):
    """Get the Team Sirius event data for a turn, or None."""
    return TEAM_SIRIUS_EVENTS.get(turn)
