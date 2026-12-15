import worker





def test_step_no_meeting(monkeypatch):
    monkeypatch.setattr(worker.jobs, "claim", lambda *args: None)
    assert worker.step(None) is False







def test_step_success(monkeypatch):
    meeting = {"_id": "meeting-1"}
    calls = []
    monkeypatch.setattr(
        worker.jobs, "claim",
        lambda *args: meeting
    )
    monkeypatch.setattr(
        worker, "work",
        lambda db, item: calls.append(("work", item))
    )
    monkeypatch.setattr(
        worker.jobs, "finish",
        lambda *args: calls.append(("finish", args))
    )
    assert worker.step(None) is True
    assert calls[0] == ("work", meeting)
    assert calls[1][0] == "finish"
    assert calls[1][1][1:] == (
        "meeting-1", "summarizing", "ready"
    )







def test_step_failure(monkeypatch):
    meeting = {"_id": "meeting-1"}
    calls = []

    monkeypatch.setattr(
        worker.jobs, "claim",
        lambda *args: meeting
    )
    def fail_work(db, item):
        raise RuntimeError("test error")

    monkeypatch.setattr(worker, "work", fail_work)
    monkeypatch.setattr(
        worker.jobs, "fail",
        lambda *args: calls.append(args)
    )
    assert worker.step(None) is True
    assert calls[0][1:] == (
        "meeting-1", "summarizing", "transcribed", "test error"
    )