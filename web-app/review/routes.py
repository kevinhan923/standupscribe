from flask import Blueprint, abort, redirect, render_template, url_for

from db import change_meeting, meeting_by_id, meeting_edit
from meetings.routes import DELETE_STATES

bp = Blueprint("review", __name__, url_prefix="/meetings")
BUSY_STATES = {"uploaded", "transcribing", "transcribed", "summarizing", "approved", "posting"}


def require_state(meeting, states):
    if meeting["status"] not in states:
        abort(400, "This action is unavailable in the current meeting state.")


def save_meeting(meeting, values, extra=None):
    if not change_meeting(meeting, values, extra):
        abort(400, "Meeting changed. Refresh the page.")


def detail_url(meeting):
    return url_for("review.detail", meeting_id=meeting["_id"])


@bp.get("/<meeting_id>")
def detail(meeting_id):
    meeting = meeting_by_id(meeting_id)
    return render_template(
        "review/detail.html", meeting=meeting,
        busy=meeting["status"] in BUSY_STATES,
        can_delete=meeting["status"] in DELETE_STATES,
    )


@bp.post("/<meeting_id>/retry")
@meeting_edit
def retry(meeting_id):
    meeting = meeting_by_id(meeting_id)
    require_state(meeting, {"failed"})
    if meeting["step"] not in {"uploaded", "transcribed", "approved"}:
        abort(400, "This meeting has no retry step.")
    save_meeting(meeting, {
        "status": meeting["step"], "attempts": 0, "error": None, "step": None,
    })
    return redirect(detail_url(meeting))
