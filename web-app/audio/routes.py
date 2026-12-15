import io

from flask import Blueprint, abort, render_template, send_file
from flask_login import current_user

from db import files, meeting_by_id


bp=Blueprint("audio",__name__)


@bp.get("/meetings/<id>/audio")
def play(id):
    meeting=meeting_by_id(id)

    if meeting["audio"]["play"] is None:
        abort(404)

    file=files().open_download_stream(meeting["audio"]["play"])
    return send_file(io.BytesIO(file.read()),mimetype="audio/mp4")




@bp.get("/meetings/<id>/record")
def record(id):
    meeting=meeting_by_id(id)


    if str(meeting["owner"])!=current_user.id:
        abort(403, "Ask its creator to record this meeting")


    if meeting["status"]!="new":
        abort(400,"meeting already has audio.")


    return render_template("audio/record.html", meeting=meeting)
