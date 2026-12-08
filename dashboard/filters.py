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
