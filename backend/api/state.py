# -*- coding: utf-8 -*-
"""Game state API placeholder."""
from __future__ import annotations
from flask import Blueprint, jsonify

bp = Blueprint("state", __name__, url_prefix="/api/state")

# Simple in-memory placeholder until real persistence is wired
_game_state = {"round": 1, "player": {"gold": 500, "diamond": 50}}

@bp.get("/")
def get_state():
    return jsonify(_game_state)
