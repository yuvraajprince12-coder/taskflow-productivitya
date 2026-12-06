"""Task data model, field rules and validation (Phase 1: design / Phase 4: input checks)."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, datetime

from .exceptions import ValidationError

CATEGORIES = ["Work", "Study", "Personal", "Health", "Finance", "Other"]
PRIORITIES = ["Low", "Medium", "High"]
STATUSES = ["Pending", "In Progress", "Completed"]
TITLE_MAX = 80
MIN_MINUTES, MAX_MINUTES = 1, 1440
FIELDS = ["id", "title", "description", "category", "priority", "status",
          "due_date", "estimated_minutes", "created_at", "completed_at"]


def parse_date(value, field: str = "date") -> date:
    """Strict YYYY-MM-DD parser (rejects 06/12/2026, 2026-02-30, empty strings ...)."""
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    try:
        return datetime.strptime(str(value).strip(), "%Y-%m-%d").date()
    except ValueError:
        raise ValidationError(f"{field} must be a real date in YYYY-MM-DD format, got {value!r}") from None


def _choice(value, options: list[str], field: str) -> str:
    for opt in options:
        if str(value).strip().lower() == opt.lower():
            return opt
    raise ValidationError(f"{field} must be one of {options}, got {value!r}")


def suggest_priority(due: date, today: date | None = None) -> str:
    """Priority rule: due within 2 days -> High, within 7 days -> Medium, otherwise Low."""
    days = (due - (today or date.today())).days
    return "High" if days <= 2 else "Medium" if days <= 7 else "Low"


@dataclass
class Task:
    id: int
    title: str
    category: str
    due_date: str
    priority: str = "Medium"
    status: str = "Pending"
    estimated_minutes: int = 30
    description: str = ""
    created_at: str = ""
    completed_at: str | None = None

    def __post_init__(self):
        """Normalise and validate. Raises ValidationError on any bad field."""
        try:
            self.id = int(self.id)
        except (TypeError, ValueError):
            raise ValidationError(f"id must be a whole number, got {self.id!r}") from None
        if self.id < 1:
            raise ValidationError("id must be 1 or greater")
        self.title = str(self.title or "").strip()
        if not 1 <= len(self.title) <= TITLE_MAX:
            raise ValidationError(f"title must be 1-{TITLE_MAX} characters (got {len(self.title)})")
        self.description = str(self.description or "").strip()[:500]
        self.category = _choice(self.category, CATEGORIES, "category")
        self.priority = _choice(self.priority, PRIORITIES, "priority")
        self.status = _choice(self.status, STATUSES, "status")
        self.due_date = parse_date(self.due_date, "due_date").isoformat()
        try:
            minutes = int(self.estimated_minutes)
        except (TypeError, ValueError):
            raise ValidationError(f"estimated_minutes must be a whole number, got {self.estimated_minutes!r}") from None
        if not MIN_MINUTES <= minutes <= MAX_MINUTES:
            raise ValidationError(f"estimated_minutes must be between {MIN_MINUTES} and {MAX_MINUTES}")
        self.estimated_minutes = minutes
        if self.created_at:
            self.created_at = parse_date(self.created_at, "created_at").isoformat()
        if self.completed_at in ("", None) or self.completed_at != self.completed_at:  # '' / None / NaN
            self.completed_at = None
        else:
            self.completed_at = parse_date(self.completed_at, "completed_at").isoformat()
        if self.status == "Completed" and not self.completed_at:
            raise ValidationError("a Completed task needs a completed_at date")

    def to_dict(self) -> dict:
        return asdict(self)

    def is_overdue(self, today: date) -> bool:
        return self.status != "Completed" and parse_date(self.due_date) < today
