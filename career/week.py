"""The week: ten half-days, two late nights, and a cost to burning them.

The hour budget on its own stopped you doing more *today*. It did nothing about doing
every piece of work on every name for a month, which was still the dominant strategy and
still the thing the design most needed to prevent. A day you cannot extend is a
constraint; a month you can grind flat is not.

So the week is the frame. Five days, ten half-days, forty hours. Two late nights a week
will buy you four hours each, and they are the only way to exceed forty. Burnout is the
price: it rises with the hours, rises faster with the late nights, and falls on a quiet
week. Past seventy you lose a half-day the following week — the tired week is the one
where you get less done, which is the true part. Sit at a hundred for two weeks running
and you are signed off for a week and your credibility takes the hit.

The threat is deliberately severe and deliberately not terminal. Desk Wars ends the
career; a campaign here can be six real months old and ending it over a pace mistake
would be a punishment out of proportion to the lesson. A forced week off teaches the same
thing and costs a week.

Nothing here touches analysis. Burnout decides how much work you can do, never whether
any of it is right — the same line the three reputation stats hold.
"""
from __future__ import annotations

from dataclasses import dataclass, field

DAYS_PER_WEEK = 5
HOURS_PER_DAY = 8.0
BASE_WEEK_HOURS = DAYS_PER_WEEK * HOURS_PER_DAY      # 40
LATE_NIGHT_HOURS = 4.0
LATE_NIGHTS_PER_WEEK = 2

TIRED = 70          # above this at week end, next week is a half-day shorter
SPENT = 100         # at this for two weeks running, you are signed off
HALF_DAY = HOURS_PER_DAY / 2


@dataclass
class Week:
    """One working week, and what it has cost you so far."""
    index: int = 0                  # weeks since the campaign opened
    hours_used: float = 0.0
    late_nights: int = 0
    burnout: float = 0.0
    spent_weeks: int = 0            # consecutive weeks finished at the ceiling
    penalty_hours: float = 0.0      # taken off this week's allowance by the last one
    on_leave: bool = False          # signed off: this week has no hours at all
    late_nights_on: list[int] = field(default_factory=list)   # world days already used

    # ---- what the week allows
    @property
    def allowance(self) -> float:
        if self.on_leave:
            return 0.0
        return BASE_WEEK_HOURS - self.penalty_hours

    @property
    def ceiling(self) -> float:
        """The allowance plus whatever the late nights could still add."""
        return self.allowance + LATE_NIGHT_HOURS * LATE_NIGHTS_PER_WEEK

    @property
    def hours_left(self) -> float:
        return max(0.0, self.allowance + LATE_NIGHT_HOURS * self.late_nights
                   - self.hours_used)

    @property
    def late_nights_left(self) -> int:
        return max(0, LATE_NIGHTS_PER_WEEK - self.late_nights)

    @property
    def half_days_left(self) -> float:
        return self.hours_left / HALF_DAY

    @property
    def half_days_total(self) -> float:
        """Including any late nights already bought, or the count reads 12 of 10."""
        return (self.allowance + LATE_NIGHT_HOURS * self.late_nights) / HALF_DAY

    def can_spend(self, hours: float) -> bool:
        return hours <= self.hours_left + 1e-9

    def spend(self, hours: float) -> None:
        self.hours_used += hours

    def work_late(self, day: int = -1) -> tuple[bool, str]:
        """Buy four more hours. Two a week, one a night, and they are the expensive hours."""
        if self.on_leave:
            return False, "You are signed off this week."
        if self.late_nights_left <= 0:
            return False, (f"You have already worked {LATE_NIGHTS_PER_WEEK} late nights "
                           f"this week. There is not a third.")
        if day >= 0 and day in self.late_nights_on:
            return False, ("You are already staying late tonight. The second late night "
                           "has to be another night.")
        if day >= 0:
            self.late_nights_on.append(day)
        self.late_nights += 1
        return True, (f"Late night {self.late_nights} of {LATE_NIGHTS_PER_WEEK}. "
                      f"Four more hours, and they cost more than four hours' worth.")


# --------------------------------------------------------------------------- the rules
def burnout_change(hours_used: float, late_nights: int) -> float:
    """How a week's pace moves the meter.

    Forty hours is roughly flat — a full week is the job, not an injury. The late nights
    are what actually hurt, which is why they are the only thing that can take you past
    forty and why two is the limit. Below about thirty-five hours the meter falls, so a
    deliberately quiet week is a real move and not just a wasted one.
    """
    from_hours = 20.0 * (hours_used / BASE_WEEK_HOURS) - 18.0
    from_nights = 10.0 * late_nights
    return from_hours + from_nights


def settle(week: Week) -> tuple[Week, list[str]]:
    """Close a week and open the next one. Returns the new week and what to tell the player."""
    notes: list[str] = []
    change = burnout_change(week.hours_used, week.late_nights)
    burnout = max(0.0, min(100.0, week.burnout + change))

    spent_weeks = week.spent_weeks
    on_leave = False
    penalty = 0.0

    # The half-day penalty applies to any week that ends tired, the ceiling included.
    # Leaving it off at a hundred made the worst state the least penalised.
    if burnout > TIRED:
        penalty = HALF_DAY

    if burnout >= SPENT:
        spent_weeks += 1
        if spent_weeks >= 2:
            on_leave = True
            spent_weeks = 0
            burnout = 45.0
            penalty = 0.0       # the leave is the penalty; the week after it starts clean
            notes.append("You have been at the ceiling for two weeks. You are signed off "
                         "for the next one: no hours, and the desk notices.")
        else:
            notes.append("Burnout is at the ceiling. One more week like this and you are "
                         "signed off.")
    else:
        spent_weeks = 0
        if burnout > TIRED:
            notes.append(f"Burnout {burnout:.0f}. Next week is a half-day shorter — a "
                         f"tired week is the one where you get less done.")

    if change < -4:
        notes.append(f"A quieter week. Burnout {week.burnout:.0f} to {burnout:.0f}.")

    return Week(index=week.index + 1, hours_used=0.0, late_nights=0, burnout=burnout,
                spent_weeks=spent_weeks, penalty_hours=penalty, on_leave=on_leave), notes


def leave_penalty() -> int:
    """What being signed off costs with your own committee."""
    return -8


def label(burnout: float) -> tuple[str, str]:
    """A word and a colour for the meter."""
    if burnout >= SPENT:
        return "at the ceiling", "r"
    if burnout > TIRED:
        return "tired", "r"
    if burnout > 45:
        return "pushing it", "a"
    return "fine", "g"
