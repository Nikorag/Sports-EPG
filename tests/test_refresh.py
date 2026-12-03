import asyncio

import pytest

from app import espn, main

from .conftest import channel


@pytest.fixture
def env(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "CONFIG_PATH", tmp_path / "config.json")
    calls = []

    async def fake_refresh(league, team_id, comps):
        calls.append((league, team_id, tuple(comps)))
        if team_id == "boom":
            raise RuntimeError("espn exploded")
        return {"at": 0, "games": []}

    monkeypatch.setattr(espn, "refresh_team", fake_refresh)
    monkeypatch.setitem(main.status, "errors", [])
    monkeypatch.setitem(main.status, "last_refresh", None)
    monkeypatch.setitem(main.status, "next_refresh", None)
    monkeypatch.setattr(main, "wake", asyncio.Event())    # an Event binds to the loop that first waits on it
    return calls


def save(**settings):
    chans = [main.Channel(**channel())]
    main.save_config(main.Config(settings=main.Settings(**settings), channels=chans))


def test_refresh_all_fetches_each_team_once_and_merges_cup_choices(env):
    a = channel(extra_comps=["eng.fa"])
    b = channel(id="arsenal2", extra_comps=["uefa.champions"])            # same team, different channel
    c = channel(id="off", team_id="999", enabled=False)
    main.save_config(main.Config(channels=[main.Channel(**x) for x in (a, b, c)]))
    asyncio.run(main.refresh_all())
    assert env == [("eng.1", "359", ("eng.fa", "uefa.champions"))]       # disabled channel skipped
    assert main.status["last_refresh"] and main.status["errors"] == []


def test_one_failing_team_does_not_stop_the_others(env):
    chans = [main.Channel(**channel()), main.Channel(**channel(id="bad", team_id="boom"))]
    main.save_config(main.Config(channels=chans))
    asyncio.run(main.refresh_all())
    assert len(env) == 2
    assert any("espn exploded" in e for e in main.status["errors"])
    assert main.status["refreshing"] is False


def test_refresher_runs_then_waits_and_reacts_to_setting_changes(env):
    save(auto_refresh=True, refresh_hours=2)

    async def scenario():
        task = asyncio.create_task(main.refresher())
        for _ in range(100):                                             # initial refresh on start-up
            if main.status["next_refresh"]:
                break
            await asyncio.sleep(0.01)
        assert len(env) == 1 and main.status["next_refresh"]

        save(auto_refresh=False)                                         # switch off + wake
        main.wake.set()
        for _ in range(100):
            if main.status["next_refresh"] is None:
                break
            await asyncio.sleep(0.01)
        assert main.status["next_refresh"] is None and len(env) == 1     # no extra fetch

        save(auto_refresh=True, refresh_hours=0.25)                      # back on: timer restarts
        main.wake.set()
        for _ in range(100):
            if main.status["next_refresh"]:
                break
            await asyncio.sleep(0.01)
        assert main.status["next_refresh"] and len(env) == 1
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(scenario())


def test_refresher_with_auto_refresh_off_only_refreshes_on_startup(env):
    save(auto_refresh=False)

    async def scenario():
        task = asyncio.create_task(main.refresher())
        await asyncio.sleep(0.2)
        assert len(env) == 1 and main.status["next_refresh"] is None
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(scenario())
