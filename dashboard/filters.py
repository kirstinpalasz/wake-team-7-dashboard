"""Sidebar filters the screens share (spec.md, Filters)."""

import streamlit as st

from dashboard import metrics


def game_type() -> tuple[str, ...]:
    """The Game type filter, first in the sidebar: All games (the default)
    or Regular season only. Returns the game types to pass to every loader
    on the screen; the loaders cache each choice separately."""
    choice = st.sidebar.radio("Game type", list(metrics.GAME_TYPE_CHOICES))
    game_types = metrics.game_types_for(choice)
    if game_types == metrics.ALL_GAME_TYPES:
        st.sidebar.caption(f"{metrics.season_label(2026)} has no playoff games yet.")
    return game_types


def games_words(game_types: tuple[str, ...]) -> str:
    """How the Game type choice reads in a caption."""
    if game_types == metrics.ALL_GAME_TYPES:
        return "regular season and playoffs"
    return "regular season only"
