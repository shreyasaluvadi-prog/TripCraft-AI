
import math


ALLOWED_PRIORITIES = {
    "essential",
    "preferred",
    "optional",
}

ALLOWED_COST_STATUSES = {
    "verified",
    "estimated",
    "unknown",
    "user_provided",
}


def _needs_confirmation(
    budget,
    activities,
    excluded_activities,
    estimated_total,
    planning_note,
):
    """Build a consistent confirmation response."""

    return {
        "status": "needs_confirmation",
        "activities": activities,
        "excluded_activities": excluded_activities,
        "budget": budget,
        "estimated_total": (
            round(estimated_total, 2)
            if estimated_total is not None
            else None
        ),
        "remaining_budget": (
            round(budget - estimated_total, 2)
            if estimated_total is not None
            else None
        ),
        "planning_note": planning_note,
        "requires_user_action": True,
    }


def _select_optional_activities(activities, available_budget):
    """
    Select the maximum number of activities within the budget.

    Tie-breakers:
    1. Prefer the lower total cost.
    2. Prefer activities appearing earlier in the request.
    """

    budget_paise = int(round(available_budget * 100))

    dp = {0: ()}

    for index, activity in enumerate(activities):
        cost_paise = int(
            round(activity["estimated_cost"] * 100)
        )

        updated_dp = dict(dp)

        for current_cost, selected_indexes in dp.items():
            new_cost = current_cost + cost_paise

            if new_cost > budget_paise:
                continue

            new_indexes = selected_indexes + (index,)
            existing = updated_dp.get(new_cost)

            if existing is None or new_indexes < existing:
                updated_dp[new_cost] = new_indexes

        dp = updated_dp

    best_indexes = min(
        dp.values(),
        key=lambda indexes: (
            -len(indexes),
            sum(
                int(round(
                    activities[i]["estimated_cost"] * 100
                ))
                for i in indexes
            ),
            indexes,
        ),
    )

    return [
        activities[index]
        for index in best_indexes
    ]


def optimize_budget(activities, budget):
    """
    Select the best combination of activities within the budget.

    Rules:
    1. Essential activities must be included.
    2. Explicitly requested activities must be preserved.
    3. Unknown costs for required activities need confirmation.
    4. Other preferred activities are optimized.
    5. Optional activities use the remaining budget.

    Unknown prices are never treated as zero.
    """

    # --------------------------------------------------
    # STEP 1: VALIDATE INPUT
    # --------------------------------------------------

    if (
        isinstance(budget, bool)
        or not isinstance(budget, (int, float))
        or not math.isfinite(budget)
        or budget <= 0
    ):
        raise ValueError(
            "Budget must be a valid positive number."
        )

    if not isinstance(activities, list):
        raise TypeError("Activities must be a list.")

    known_activities = []
    excluded_activities = []
    unknown_required_activities = []
    normalized_activities = []



    # --------------------------------------------------
    # STEP 2: VALIDATE AND NORMALIZE ACTIVITIES
    # --------------------------------------------------

    for activity in activities:

        if not isinstance(activity, dict):
            raise TypeError(
                "Each activity must be a dictionary."
            )

        name = activity.get("name")
        priority = activity.get("priority")
        cost = activity.get("estimated_cost")
        cost_status = activity.get(
            "cost_status",
            "estimated",
        )
        requested = activity.get("requested", False)

        if not isinstance(name, str) or not name.strip():
            raise ValueError(
                "Every activity must have a name."
            )

        name = name.strip()

        if priority not in ALLOWED_PRIORITIES:
            raise ValueError(
                f"Invalid priority for {name}."
            )

        if cost_status not in ALLOWED_COST_STATUSES:
            raise ValueError(
                f"Invalid cost status for {name}."
            )

        if not isinstance(requested, bool):
            raise ValueError(
                f"Requested value must be a boolean for {name}."
            )

        # A requested activity must never be silently removed.
        if requested and priority == "optional":
            priority = "preferred"

        # Validate any supplied cost, even if its status is unknown.
        if cost is not None:
            if (
                isinstance(cost, bool)
                or not isinstance(cost, (int, float))
                or not math.isfinite(cost)
                or cost < 0
            ):
                raise ValueError(
                    f"Invalid estimated cost for {name}."
                )

        normalized_activity = {
            **activity,
            "name": name,
            "priority": priority,
            "requested": requested,
        }
        normalized_activities.append(normalized_activity)

        # Unknown prices must never be treated as zero.
        if cost_status == "unknown" or cost is None:

            if priority == "essential" or requested:
                unknown_required_activities.append(
                    normalized_activity
                )
            else:
                excluded_activities.append({
                    **normalized_activity,
                    "reason": (
                        "Price is unknown. Cannot confirm "
                        "budget fit."
                    ),
                })

            continue

        known_activities.append({
            **normalized_activity,
            "estimated_cost": float(cost),
        })

    # --------------------------------------------------
    # STEP 3: SEPARATE ACTIVITIES BY PRIORITY
    # --------------------------------------------------

    essential = [
        activity
        for activity in known_activities
        if activity["priority"] == "essential"
    ]

    requested_preferred = [
        activity
        for activity in known_activities
        if (
            activity["priority"] == "preferred"
            and activity["requested"]
        )
    ]

    preferred = [
        activity
        for activity in known_activities
        if (
            activity["priority"] == "preferred"
            and not activity["requested"]
        )
    ]

    optional = [
        activity
        for activity in known_activities
        if activity["priority"] == "optional"
    ]

    # Essential and explicitly requested activities are protected.
    protected_activities = (
        essential + requested_preferred
    )

    # --------------------------------------------------
    # STEP 4: UNKNOWN REQUIRED COSTS NEED CONFIRMATION
    # --------------------------------------------------


    if unknown_required_activities:

        # Preserve all essential and explicitly requested activities.
        required_ids = {
            id(activity)
            for activity in (
                protected_activities
                + unknown_required_activities
            )
        }

        # Preserve the original itinerary order.
        visible_required_activities = [
            activity
            for activity in normalized_activities
            if id(activity) in required_ids
        ]

        # Other known activities must not silently disappear.
        known_required_ids = {
            id(activity)
            for activity in protected_activities
        }

        for activity in known_activities:
            if id(activity) in known_required_ids:
                continue

            excluded_activities.append({
                **activity,
                "reason": (
                    "Budget optimization is pending because "
                    "a required activity has an unknown price. "
                    "Review this activity after confirming "
                    "the required activity costs."
                ),
            })

        return _needs_confirmation(
            budget=budget,
            activities=visible_required_activities,
            excluded_activities=excluded_activities,
            estimated_total=None,
            planning_note=(
                "One or more required activities have unknown "
                "prices. They are still included in the response, "
                "but the total cannot be confirmed until their "
                "prices are known. Other activities are listed "
                "for review and have not been silently discarded. "
                "Please confirm the costs before finalizing "
                "your itinerary."
            ),
        )


    # --------------------------------------------------
    # STEP 5: CHECK ESSENTIAL AND REQUESTED COSTS
    # --------------------------------------------------

    protected_total = sum(
        activity["estimated_cost"]
        for activity in protected_activities
    )

    if protected_total > budget:

        protected_ids = {
            id(activity)
            for activity in protected_activities
        }

        # Preserve the original itinerary order.
        ordered_protected = [
            activity
            for activity in known_activities
            if id(activity) in protected_ids
        ]

        return _needs_confirmation(
            budget=budget,
            activities=ordered_protected,
            excluded_activities=excluded_activities,
            estimated_total=protected_total,
            planning_note=(
                "Your essential and explicitly requested "
                "activities exceed the available budget. "
                "No requested activity has been silently "
                "removed. Please increase your budget or "
                "choose which activities you would like to change."
            ),
        )

    remaining_budget = budget - protected_total

    # --------------------------------------------------
    # STEP 6: OPTIMIZE OTHER PREFERRED ACTIVITIES
    # --------------------------------------------------

    best_preferred = _select_optional_activities(
        preferred,
        remaining_budget,
    )

    preferred_total = sum(
        activity["estimated_cost"]
        for activity in best_preferred
    )

    remaining_budget -= preferred_total

    # --------------------------------------------------
    # STEP 7: SELECT OPTIONAL ACTIVITIES
    # --------------------------------------------------

    best_optional = _select_optional_activities(
        optional,
        remaining_budget,
    )

    # --------------------------------------------------
    # STEP 8: COMBINE IN ORIGINAL ITINERARY ORDER
    # --------------------------------------------------

    selected_activities = (
        protected_activities
        + best_preferred
        + best_optional
    )

    selected_ids = {
        id(activity)
        for activity in selected_activities
    }

    selected_activities = [
        activity
        for activity in known_activities
        if id(activity) in selected_ids
    ]

    # --------------------------------------------------
    # STEP 9: EXPLAIN EXCLUDED ACTIVITIES
    # --------------------------------------------------

    for activity in known_activities:

        if id(activity) in selected_ids:
            continue

        excluded_activities.append({
            **activity,
            "reason": (
                "Not selected because higher-priority "
                "activities were preferred within the "
                "available budget."
            ),
        })

    # --------------------------------------------------
    # STEP 10: CALCULATE FINAL BUDGET
    # --------------------------------------------------

    total = sum(
        activity["estimated_cost"]
        for activity in selected_activities
    )

    remaining = round(budget - total, 2)

    return {
        "status": "success",
        "activities": selected_activities,
        "excluded_activities": excluded_activities,
        "budget": budget,
        "estimated_total": round(total, 2),
        "remaining_budget": remaining,
        "planning_note": (
            "All explicitly requested activities were preserved. "
            "Additional activities were selected within your budget."
        ),
        "requires_user_action": False,
    }
