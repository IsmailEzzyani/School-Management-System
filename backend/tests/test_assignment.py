"""Rule A — alphabetical class assignment (surname-first, capacity fill)."""

from __future__ import annotations

from dataclasses import dataclass

from app.services.assignment_service import assign_alphabetically, name_sort_key, sort_students_by_name


@dataclass
class S:
    id: int
    full_name: str


@dataclass
class C:
    id: int
    name: str
    capacity: int


def test_name_sort_key_surname_first_then_first():
    # surname = last word, then first name
    assert name_sort_key("Marie Curie") < name_sort_key("Adam Smith")  # curie < smith
    assert name_sort_key("Adam Smith") < name_sort_key("Zoe Smith")  # same surname, first name
    assert name_sort_key("John Fitzgerald Kennedy")[0] == "kennedy"
    assert name_sort_key("John Fitzgerald Kennedy")[1] == "john"


def test_sort_students_surname_first():
    students = [S(1, "Adam Smith"), S(2, "Marie Curie"), S(3, "Zoe Smith"), S(4, "Adam Aaron")]
    ordered = sort_students_by_name(students)
    names = [s.full_name for s in ordered]
    # surnames: Aaron < Curie < Smith; within Smith, Adam < Zoe
    assert names[0] == "Adam Aaron"
    assert names[1] == "Marie Curie"
    assert names[2] == "Adam Smith"
    assert names[3] == "Zoe Smith"


def test_capacity_fill_in_class_name_order():
    students = [S(1, "Ann Zeta"), S(2, "Bob Alpha"), S(3, "Carl Beta"), S(4, "Dan Gamma"), S(5, "Eve Delta")]
    classes = [C(10, "10-B", 2), C(11, "10-A", 2)]  # name order: 10-A first
    mapping = assign_alphabetically(students, classes)
    # sorted by surname: Alpha(Bob), Beta(Carl), Delta(Eve), Gamma(Dan), Zeta(Ann)
    # 10-A gets first 2, 10-B next 2, 5th unplaced
    assert mapping[2] == 11  # Bob Alpha -> 10-A
    assert mapping[3] == 11  # Carl Beta -> 10-A
    assert mapping[5] == 10  # Eve Delta -> 10-B
    assert mapping[4] == 10  # Dan Gamma -> 10-B
    assert mapping[1] is None  # Ann Zeta -> no capacity


def test_existing_occupancy_counts_toward_capacity():
    students = [S(1, "Ann Zeta"), S(2, "Bob Alpha")]
    classes = [C(10, "10-A", 2)]
    # class already has 1 occupant -> only 1 free slot
    mapping = assign_alphabetically(students, classes, occupied={10: 1})
    placed = [sid for sid, cid in mapping.items() if cid == 10]
    assert len(placed) == 1
    # Bob Alpha (surname first) takes the slot
    assert mapping[2] == 10
    assert mapping[1] is None
