from flask import Blueprint, render_template

from db import meeting_by_id
from meetings.routes import DELETE_STATES

bp = Blueprint("review", __name__, url_prefix="/meetings")
BUSY_STATES = {"uploaded", "transcribing", "transcribed", "summarizing", "approved", "posting"}


@bp.get("/<meeting_id>")
def detail(meeting_id):
    meeting = meeting_by_id(meeting_id)
    return render_template(
        "review/detail.html", meeting=meeting,
        busy=meeting["status"] in BUSY_STATES,
        can_delete=meeting["status"] in DELETE_STATES,
    )
