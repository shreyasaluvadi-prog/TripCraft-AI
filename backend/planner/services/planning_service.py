
from planner.services.activity_classifier import (
    classify_activity,
    detect_activity_category,
)
from planner.services.budget_optimizer import optimize_budget


VALID_PRIORITIES = {
    "essential",
    "preferred",
    "optional",
}


def create_plan(user_message, activities, budget):
    """
    Classify activities and optimize the itinerary.

    Explicit user requests take precedence over Gemini's
    optional flag. Existing valid essential priorities
    are preserved for activities the user requested.
    """

    if not isinstance(user_message, str) or not user_message.strip():
        raise ValueError("User message cannot be empty.")

    if not isinstance(activities, list):
        raise TypeError("Activities must be a list.")

    classified_activities = []

    for activity in activities:
        if not isinstance(activity, dict):
            raise TypeError("Each activity must be a dictionary.")

        name = activity.get("name")

        if not isinstance(name, str) or not name.strip():
            raise ValueError("Every activity must have a valid name.")

        optional = activity.get("optional", False)

        if not isinstance(optional, bool):
            raise ValueError(
                "Activity optional value must be a boolean."
            )

        existing_requested = activity.get("requested", False)

        if not isinstance(existing_requested, bool):
            raise ValueError(
                "Activity requested value must be a boolean."
            )

        existing_priority = activity.get("priority")

        classification = classify_activity(
            activity_name=name,
            user_message=user_message,
            optional=optional,
        )

        # The user's explicit category request takes precedence.
        if classification["requested"]:
            requested = True

            if (
                existing_requested
                and existing_priority in VALID_PRIORITIES
                and existing_priority != "optional"
            ):
                priority = existing_priority
            else:
                priority = classification["priority"]

        # Preserve an existing requested flag from the AI planner
        # when the classifier cannot identify its category.
        elif existing_requested:
            requested = True

            if (
                existing_priority in VALID_PRIORITIES
                and existing_priority != "optional"
            ):
                priority = existing_priority
            else:
                priority = "preferred"

        else:
            requested = False
            priority = "optional"

        # Prefer an explicit valid category; otherwise detect it
        # from the activity name.
        existing_category = activity.get("category")

        if (
            isinstance(existing_category, str)
            and existing_category.strip()
            and existing_category != "other"
        ):
            category = existing_category
        else:
            category = classification["category"]

        if category == "other":
            category = detect_activity_category(name)

        classified_activity = {
            **activity,
            "name": name.strip(),
            "requested": requested,
            "priority": priority,
            "score": classification["score"],
            "category": category,
            "optional": priority == "optional",
        }

        classified_activities.append(classified_activity)

    result = optimize_budget(
        activities=classified_activities,
        budget=budget,
    )

    requested_activities = [
        activity
        for activity in classified_activities
        if activity["requested"]
    ]

    return {
    **result,
    "classified_activities": classified_activities,
    "requested_activities": requested_activities,
    "message": "Planning workflow completed.",
}