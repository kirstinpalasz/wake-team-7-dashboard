"""Sidebar filters the screens share (spec.md, Filters)."""

import streamlit as st

from dashboard import metrics


def game_type() -> tuple[str, ...]:
    """The Game type filter, first in the sidebar: All games (the default)
    or Regular season only. Returns the game types to pass to every loader
    on the screen; the loaders cache each choice separately."""
    choice = st.sidebar.radio("Game type", list(metrics.GAME_TYPE_CHOICES))
    return metrics.game_types_for(choice)
