def is_night(hour: int) -> bool:
    """True for transactions between 22:00 and 05:59."""
    return hour >= 22 or hour < 6
