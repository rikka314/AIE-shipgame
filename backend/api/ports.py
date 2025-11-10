# -*- coding: utf-8 -*-
"""Ports API blueprint."""
from __future__ import annotations
from flask import Blueprint, jsonify
from backend.services.game_service import list_ports

bp = Blueprint("ports", __name__, url_prefix="/api/ports")

@bp.get("/")
def get_ports():
    return jsonify(list_ports())
