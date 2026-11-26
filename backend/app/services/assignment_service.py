"""Rule A — alphabetical class assignment.

When assigning unassigned students to classes of a given level:
1. Sort by full_name alphabetically (surname = last word first, then first name).
2. Fill existing classes of that level in order of class name, up to capacity.

Pure function `assign_alphabetically` — no DB access — so it is trivially
testable. Admins may manually override any assignment afterwards.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence


def name_sort_key(full_name: str) -> tuple[str, str, str]:
    """Sort key: (surname = last word, first name, full name), case-insensitive.

    Examples:
        "Marie Curie"      -> ("curie", "marie", "marie curie")
        "Adam Smith"       -> ("smith", "adam", "adam smith")
        "John Fitzgerald Kennedy" -> ("kennedy", "john", "john fitzgerald kennedy")
    """
    parts = (full_name or "").split()
    if not parts:
        return ("", "", "")
    surname = parts[-1].lower()
    first = parts[0].lower()
    return (surname, first, full_name.lower())


def sort_students_by_name(students: Sequence) -> list:
    """Return students sorted surname-first, then first name."""
    return sorted(students, key=lambda s: name_sort_key(getattr(s, "full_name", "") or ""))


def assign_alphabetically(
    students: Sequence,
    classes: Sequence,
    occupied: Mapping[int, int] | None = None,
) -> dict[int, int | None]:
    """Assign students to classes per Rule A.

    `students`: objects with `.id` and `.full_name`.
    `classes`: objects with `.id`, `.name`, `.capacity`, same level.
    `occupied`: class_id -> current number of students already in the class.
    Returns a mapping student_id -> class_id (or None if no capacity anywhere).

    Students are placed in name order; classes are filled in class-name order up
    to remaining capacity. Existing occupants count toward capacity.
    """
    occupied = occupied or {}
    ordered_students = sort_students_by_name(students)
    ordered_classes = sorted(classes, key=lambda c: (getattr(c, "name", "") or "").lower())

    remaining: dict[int, int] = {}
    for c in ordered_classes:
        capacity = int(getattr(c, "capacity", 0) or 0)
        remaining[c.id] = max(capacity - int(occupied.get(c.id, 0) or 0), 0)

    assignments: dict[int, int | None] = {}
    for s in ordered_students:
        placed = None
        for c in ordered_classes:
            if remaining.get(c.id, 0) > 0:
                placed = c.id
                remaining[c.id] -= 1
                break
        assignments[s.id] = placed
    return assignments
