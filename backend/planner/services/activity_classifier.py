
import re


# --------------------------------------------------
# ACTIVITY CATEGORY KEYWORDS
# --------------------------------------------------

CATEGORY_KEYWORDS = {
    "food": {
        "food", "eat", "eating", "dining",
        "restaurant", "restaurants", "cafe", "cafes",
        "café", "biryani", "breakfast", "lunch",
        "dinner", "snacks", "street food",
        "food trail", "food experience",
        "irani chai",
    },

    "sightseeing": {
        "sightseeing", "attraction", "attractions",
        "monument", "monuments", "landmark", "landmarks",
        "tourist place", "tourist places",
        "historical place", "historical places",
        "heritage site", "heritage sites",
        "places to visit", "historical monument",
        "historical monuments", "explore a landmark",
        "explore a monument",
    },

    "leisure": {
        "dance", "dancing", "garba", "dandiya",
        "leisure", "entertainment",
        "workshop", "dance workshop",
        "peaceful activity",
    },

    "shopping": {
        "shopping", "shop", "market", "markets",
        "bazaar", "bazaars", "bangles",
    },

    "transport": {
        "transport", "travel", "cab", "taxi",
        "rapido", "uber", "ola", "metro", "bus",
    },

    "event": {
        "event", "events", "concert", "concerts",
        "festival", "festivals", "exhibition",
        "exhibitions", "live show", "live performance",
        "movie", "movies", "cinema", "film", "films",
        "movie outing", "cinema outing",
        "movie theatre", "movie theater",
    },
}


# --------------------------------------------------
# KNOWN HYDERABAD PLACES
# --------------------------------------------------

KNOWN_SIGHTSEEING_PLACES = {
    "charminar",
    "golconda fort",
    "golconda",
    "hussain sagar",
    "tank bund",
    "salar jung museum",
    "salar jung",
    "qutb shahi tombs",
    "qutub shahi tombs",
    "chowmahalla palace",
    "birla mandir",
    "ramoji film city",
    "nehru zoological park",
    "zoo park",
    "shilparamam",
    "durgam cheruvu",
    "kbr park",
    "lumbini park",
    "snow world",
}


# --------------------------------------------------
# PRIORITY KEYWORDS
# --------------------------------------------------

ESSENTIAL_KEYWORDS = {
    "compulsory",
    "must include",
    "must have",
    "essential",
    "non negotiable",
    "cannot miss",
    "can't miss",
    "do not skip",
    "don't skip",
    "must visit",
    "must attend",
    "important",
    "mandatory",
}


# --------------------------------------------------
# NEGATIVE INTENT KEYWORDS
# --------------------------------------------------

NEGATIVE_PATTERNS = (
    r"\bwithout\b",
    r"\bno\b",
    r"\bnot include\b",
    r"\bdon't include\b",
    r"\bdo not include\b",
    r"\bexclude\b",
    r"\bexcluding\b",
    r"\bskip\b",
    r"\bavoid\b",
    r"\bnot interested in\b",
    r"\bexcept\b",
)


# --------------------------------------------------
# TEXT NORMALIZATION
# --------------------------------------------------

def normalize_text(value):
    """Normalize text for consistent keyword matching."""

    if not isinstance(value, str):
        return ""

    value = value.lower().strip()
    value = re.sub(r"[^a-z0-9\s']", " ", value)

    return " ".join(value.split())


def contains_keyword(text, keyword):
    """Match complete words or phrases."""

    pattern = (
        r"(?<!\w)"
        + re.escape(keyword)
        + r"(?!\w)"
    )

    return re.search(pattern, text) is not None


# --------------------------------------------------
# NEGATIVE INTENT DETECTION
# --------------------------------------------------

def _category_is_excluded(category, message):
    """
    Check whether the user explicitly excluded a category.

    Examples:
        without sightseeing
        no shopping
        don't include movies
    """

    keywords = CATEGORY_KEYWORDS.get(category, set())

    for pattern in NEGATIVE_PATTERNS:
        for match in re.finditer(pattern, message):
            following_text = message[match.end():]

            # Inspect the text immediately following the
            # exclusion phrase, up to the next clause.
            clause = re.split(
                r"[,.;]|\bbut\b|\band\b",
                following_text,
                maxsplit=1,
            )[0]

            if any(
                contains_keyword(clause, keyword)
                for keyword in keywords
            ):
                return True

    return False


# --------------------------------------------------
# CATEGORY DETECTION
# --------------------------------------------------

def detect_activity_category(activity_name):
    """Identify an activity category from its name."""

    name = normalize_text(activity_name)

    # Check movie terms before general event terms.
    movie_keywords = {
        "movie", "movies", "cinema",
        "film", "films", "movie outing",
        "cinema outing",
    }

    if any(
        contains_keyword(name, keyword)
        for keyword in movie_keywords
    ):
        return "event"

    for category, keywords in CATEGORY_KEYWORDS.items():
        if any(
            contains_keyword(name, keyword)
            for keyword in keywords
        ):
            return category

    if any(
        contains_keyword(name, place)
        for place in KNOWN_SIGHTSEEING_PLACES
    ):
        return "sightseeing"

    return "other"


# --------------------------------------------------
# CATEGORY REQUEST DETECTION
# --------------------------------------------------

def category_requested(category, user_message):
    """Determine whether the user explicitly requested a category."""

    message = normalize_text(user_message)

    if category == "other":
        return False

    if _category_is_excluded(category, message):
        return False

    keywords = CATEGORY_KEYWORDS.get(category, set())

    if any(
        contains_keyword(message, keyword)
        for keyword in keywords
    ):
        return True

    if category == "sightseeing":
        return any(
            contains_keyword(message, place)
            for place in KNOWN_SIGHTSEEING_PLACES
        )

    return False


# --------------------------------------------------
# PRIORITY CLASSIFICATION
# --------------------------------------------------

def category_is_essential(category, user_message):
    """
    Determine whether a requested category is compulsory.

    The category and essential instruction must appear
    in the same sentence or clause.
    """

    message = normalize_text(user_message)

    clauses = re.split(
        r"[,.;]|\band\b|\bbut\b",
        message,
    )

    category_keywords = CATEGORY_KEYWORDS.get(
        category,
        set(),
    )

    if category == "sightseeing":
        category_keywords = (
            category_keywords
            | KNOWN_SIGHTSEEING_PLACES
        )

    for clause in clauses:
        if _category_is_excluded(category, clause):
            continue

        category_found = any(
            contains_keyword(clause, keyword)
            for keyword in category_keywords
        )

        essential_found = any(
            contains_keyword(clause, keyword)
            for keyword in ESSENTIAL_KEYWORDS
        )

        if category_found and essential_found:
            return True

    return False


# --------------------------------------------------
# MAIN CLASSIFIER
# --------------------------------------------------

def classify_activity(
    activity_name: str,
    user_message: str,
    optional: bool = False,
) -> dict:
    """
    Classify an activity using its category and user request.

    Explicit user requests take precedence over AI optional flags.

    Returns:
        requested
        priority
        score
        category
    """

    if not isinstance(activity_name, str):
        raise TypeError("Activity name must be a string.")

    if not activity_name.strip():
        raise ValueError("Activity name cannot be empty.")

    if not isinstance(user_message, str):
        raise TypeError("User message must be a string.")

    if not isinstance(optional, bool):
        raise TypeError("Optional must be a boolean.")

    category = detect_activity_category(activity_name)

    requested = category_requested(
        category,
        user_message,
    )

    if requested:
        if category_is_essential(category, user_message):
            return {
                "requested": True,
                "priority": "essential",
                "score": 100,
                "category": category,
            }

        return {
            "requested": True,
            "priority": "preferred",
            "score": 70,
            "category": category,
        }

    if optional:
        return {
            "requested": False,
            "priority": "optional",
            "score": 10,
            "category": category,
        }

    return {
        "requested": False,
        "priority": "optional",
        "score": 30,
        "category": category,
    }
