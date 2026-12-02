"""Lab 2: two recursive algorithms for the greenhouse domain."""

from datetime import date

from .domain import Zone


def collect_descendant_zones(
    zones: tuple[Zone, ...], root_id: str
) -> tuple[str, ...]:
    """Return descendants, excluding the root, from an acyclic tree."""
    children = tuple(zone for zone in zones if zone.parent_id == root_id)
    result = ()
    for child in children:
        result = result + (child.id,)
        result = result + collect_descendant_zones(zones, child.id)
    # A leaf has no children, so the result is an empty tuple.
    return result


def expand_schedule(
    schedule: tuple[tuple[str, str], ...], day: str
) -> tuple[str, ...]:
    """Recursively expand each operating window into one-minute slots."""
    date.fromisoformat(day)
    if not schedule:
        return ()
    start, end = schedule[0]
    start_hour, start_minute = map(int, start.split(":"))
    end_hour, end_minute = map(int, end.split(":"))
    start_index = start_hour * 60 + start_minute
    end_index = end_hour * 60 + end_minute
    if not (
        0 <= start_hour < 24
        and 0 <= end_hour < 24
        and 0 <= start_minute < 60
        and 0 <= end_minute < 60
    ):
        raise ValueError("Invalid time")
    if start_index == end_index:
        raise ValueError("A window must have different start and end times")
    if start_index < end_index:
        minutes = tuple(range(start_index, end_index))
    else:
        minutes = tuple(range(start_index, 1440)) + tuple(range(end_index))
    slots = tuple(
        f"{day}T{minute // 60:02d}:{minute % 60:02d}" for minute in minutes
    )
    remaining = expand_schedule(schedule[1:], day)
    # frozenset is unnecessary here: dictionary keys preserve window order.
    return tuple(dict.fromkeys(slots + remaining))
