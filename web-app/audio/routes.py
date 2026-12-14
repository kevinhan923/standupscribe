from flask import Blueprint

# The playback and recording routes are added by the speech subsystem owner.
bp = Blueprint("audio", __name__)
