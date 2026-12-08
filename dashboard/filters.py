"""Sidebar filters the screens share (spec.md, Filters)."""

import streamlit as st

from dashboard import metrics


def game_type(on_page: bool = False, label=metrics.season_label) -> tuple[str, ...]:
    """The Game type filter: All games (the default) or Regular season only.
    Returns the game types to pass to every loader on the screen; the
    loaders cache each choice separately.

    It sits first in the sidebar, or, with on_page, as a row of choices
    where it is called. label writes a season as that screen does.
    """
    where = st if on_page else st.sidebar
    choice = where.radio("Game type", list(metrics.GAME_TYPE_CHOICES), horizontal=on_page)
    game_types = metrics.game_types_for(choice)
    if game_types == metrics.ALL_GAME_TYPES:
        where.caption(f"{label(2026)} has no playoff games yet.")
    return game_types


def games_words(game_types: tuple[str, ...]) -> str:
    """How the Game type choice reads in a caption."""
    if game_types == metrics.ALL_GAME_TYPES:
        return "regular season and playoffs"
    return "regular season only"


def seasons() -> tuple[tuple[int, ...], str]:
    """The Seasons filter, second in the sidebar (all selected by default),
    and how the chosen span reads in a caption. Stops the page if no season
    is chosen."""
    chosen = st.sidebar.multiselect(
        "Seasons", list(metrics.ALL_SEASONS), default=list(metrics.ALL_SEASONS),
        format_func=metrics.season_label,
    )
    if not chosen:
        st.info("Choose at least one season under Seasons in the sidebar.")
        st.stop()
    chosen = tuple(sorted(chosen))
    if chosen == metrics.ALL_SEASONS:
        return chosen, f"all seasons 2023 to {metrics.season_label(2026)}"
    return chosen, "seasons " + ", ".join(metrics.season_label(s) for s in chosen)


def weeks() -> tuple[tuple[int, int], str]:
    """The Weeks filter, third in the sidebar (every week by default), and
    how the chosen span reads after the seasons in a caption ("" when every
    week is kept)."""
    first, last = metrics.ALL_WEEKS
    chosen = st.sidebar.slider("Weeks", first, last, (first, last))
    st.sidebar.caption("Weeks 19 to 22 are the playoffs.")
    return tuple(chosen), week_words(tuple(chosen))


def week_words(chosen: tuple[int, int]) -> str:
    """How a week range reads after a span: "" for every week, else
    ", week 3" or ", weeks 1 to 9"."""
    if tuple(chosen) == metrics.ALL_WEEKS:
        return ""
    lo, hi = chosen
    return f", week {lo}" if lo == hi else f", weeks {lo} to {hi}"


def all_three() -> tuple[tuple[str, ...], tuple[int, ...], tuple[int, int], str]:
    """Game type, Seasons and Weeks, in that order in the sidebar, as every
    screen shows them. Returns the game types, seasons, weeks and the span
    in words ("all seasons 2023 to 2026 (wk 1–9), weeks 1 to 9")."""
    game_types = game_type()
    chosen, span = seasons()
    week_range, week_words = weeks()
    return game_types, chosen, week_range, span + week_words


def not_applied(text: str) -> None:
    """A sidebar note naming a part of the page a filter does not change."""
    st.sidebar.caption(f":material/info: {text}")
