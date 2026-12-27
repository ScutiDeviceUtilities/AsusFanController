from asusfancontrol.history import KEEP_S, History


def engine(temp=60, ready=True):
    return {"ready": ready, "temp": temp, "gpuTemp": None, "fans": [{"rpm": 2000}, {"rpm": 2100}]}


def test_keeps_at_most_one_reading_a_second_for_an_hour():
    now = [1000.0]
    history = History(lambda: now[0])
    history.record(engine(60))
    history.record(engine(61))  # a change right after the poll
    now[0] += 2
    history.record(None)
    history.record(engine(ready=False))
    history.record(engine(None))
    history.record(engine(62))
    assert history.view() == [
        {"at": 1000.0, "temp": 60, "gpu": None, "rpms": [2000, 2100]},
        {"at": 1002.0, "temp": 62, "gpu": None, "rpms": [2000, 2100]},
    ]
    now[0] = 1000.0 + KEEP_S
    assert [reading["temp"] for reading in history.view()] == [62]


def test_recording_goes_on_after_the_clock_is_set_back():
    now = [5000.0]
    history = History(lambda: now[0])
    history.record(engine(60))
    now[0] = 1000.0
    history.record(engine(61))
    assert [reading["temp"] for reading in history.view()] == [61]
