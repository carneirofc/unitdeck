"""The systemd layer: parsing systemctl/journalctl output, telling units apart, commands."""

from __future__ import annotations

import asyncio
from collections.abc import Sequence

import pytest

from servicesmanager.core.systemd import (
    CommandError,
    Completed,
    Origin,
    Runner,
    Scope,
    Snapshot,
    Systemd,
    Unit,
    Verb,
    action_command,
    changed_names,
    display_name,
    exec_command,
    journal_command,
    origin_of,
    parse_journal_line,
    parse_show,
    run_command,
    unit_from,
)
from tests.fakes import HOME, FakeSystemd


def test_show_output_is_split_into_one_block_per_unit() -> None:
    blocks = parse_show("Id=a.service\nActiveState=active\n\nId=b.service\nX=1=2\n")
    assert blocks == [{"Id": "a.service", "ActiveState": "active"}, {"Id": "b.service", "X": "1=2"}]


@pytest.mark.parametrize(("path", "state", "origin"), [
    ("/usr/lib/systemd/system/sshd.service", "enabled", Origin.VENDOR),
    ("/etc/systemd/system/backup.service", "enabled", Origin.CUSTOM),
    (f"{HOME}/.config/systemd/user/syncthing.service", "disabled", Origin.CUSTOM),
    ("/usr/local/lib/systemd/system/thing.service", "disabled", Origin.CUSTOM),
    ("/run/user/1000/systemd/transient/app-x.service", "transient", Origin.TRANSIENT),
    ("/run/user/1000/systemd/generator.late/app-y@autostart.service", "generated",
     Origin.GENERATED),
    ("", "", Origin.MISSING),
])
def test_where_a_unit_file_lives_tells_whose_it_is(path: str, state: str, origin: Origin) -> None:
    assert origin_of(path, state) is origin


def test_properties_become_a_unit() -> None:
    unit = unit_from(Scope.SYSTEM, {
        "Id": "sshd.service", "ActiveState": "active", "SubState": "running",
        "UnitFileState": "enabled", "MemoryCurrent": "[not set]", "MainPID": "888",
        "CPUUsageNSec": "18446744073709551615", "ActiveEnterTimestamp": "@1791929903",
        "FragmentPath": "/usr/lib/systemd/system/sshd.service", "CanReload": "yes"})
    assert (unit.key, unit.status, unit.main_pid, unit.since) == (
        "system/sshd.service", "running", 888, 1791929903)
    assert unit.memory is None and unit.cpu_ns is None
    assert unit.is_enabled and unit.can(Verb.STOP) and unit.can(Verb.RELOAD)
    assert not unit.can(Verb.START) and not unit.can(Verb.ENABLE)


def test_a_masked_unit_only_offers_unmask() -> None:
    unit = Unit(Scope.USER, "x.service", file_state="masked", load="masked")
    assert [verb for verb in Verb if unit.can(verb)] == [Verb.UNMASK]


def test_escaped_names_read_as_people_wrote_them() -> None:
    name = r"app-arch\x2dupdate@autostart.service"
    assert display_name(name) == "app-arch-update@autostart.service"


def test_exec_start_shows_the_command_line() -> None:
    value = "{ path=/usr/bin/sshd ; argv[]=/usr/bin/sshd -D ; ignore_errors=no ; pid=888 }"
    assert exec_command(value) == "/usr/bin/sshd -D"


def test_journal_lines_parse_including_binary_messages() -> None:
    entry = parse_journal_line('{"MESSAGE":"boom","PRIORITY":"3","__REALTIME_TIMESTAMP":"5",'
                               '"SYSLOG_IDENTIFIER":"app","_PID":"7"}')
    assert entry is not None and (entry.message, entry.tone, entry.pid) == ("boom", "bad", "7")
    binary = parse_journal_line('{"MESSAGE":[104,105,255],"PRIORITY":"4"}')
    assert binary is not None and binary.message == "hi�" and binary.tone == "warn"
    assert parse_journal_line("not json") is None


def test_commands_never_go_through_a_shell() -> None:
    assert action_command(Scope.USER, Verb.START, "-rf.service") == [
        "systemctl", "--user", "--no-pager", "start", "--", "-rf.service"]
    journal = journal_command(Scope.SYSTEM, "sshd.service", 100)
    assert journal[:3] == ["journalctl", "-u", "sshd.service"]


def test_a_snapshot_lists_installed_and_loaded_services_but_not_templates() -> None:
    fake = FakeSystemd()
    snapshot = asyncio.run(Systemd(fake).snapshot(Scope.SYSTEM))
    assert snapshot.error == ""
    names = {u.name: u for u in snapshot.units}
    assert set(names) == {"sshd.service", "cups.service", "backup.service"}
    assert names["backup.service"].origin is Origin.CUSTOM
    assert names["backup.service"].is_failed


def test_polling_finds_what_changed() -> None:
    fake = FakeSystemd()
    systemd = Systemd(fake)
    units = {u.name: u for u in asyncio.run(systemd.snapshot(Scope.USER)).units}
    assert changed_names(units, asyncio.run(systemd.states(Scope.USER))) == set()
    fake.find("user", "syncthing.service").active = "failed"
    assert changed_names(units, asyncio.run(systemd.states(Scope.USER))) == {"syncthing.service"}


def test_an_action_returns_the_new_state_and_failures_carry_systemds_words() -> None:
    fake = FakeSystemd()
    systemd = Systemd(fake)
    unit = asyncio.run(systemd.act(Scope.USER, Verb.START, "webapp.service"))
    assert unit is not None and unit.status == "running"
    fake.fail["stop"] = "Interactive authentication required."
    with pytest.raises(CommandError, match="authentication"):
        asyncio.run(systemd.act(Scope.SYSTEM, Verb.STOP, "sshd.service"))


def test_the_owning_package_is_asked_for_once_until_a_refresh() -> None:
    fake = FakeSystemd()
    systemd = Systemd(fake)
    asked = lambda: sum(argv[0] == "pacman" for argv in fake.ran)  # noqa: E731
    details = asyncio.run(systemd.details(Scope.SYSTEM, "sshd.service"))
    for _ in range(3):
        assert asyncio.run(systemd.package_of(details.unit)) == "openssh"
    details = asyncio.run(systemd.details(Scope.SYSTEM, "sshd.service"))
    assert (details.package, asked()) == ("openssh", 1)
    systemd.forget_packages()
    assert asyncio.run(systemd.package_of(details.unit)) == "openssh" and asked() == 2
    own = asyncio.run(systemd.details(Scope.SYSTEM, "backup.service")).unit
    assert asyncio.run(systemd.package_of(own)) == "" and asked() == 2


def test_details_tell_the_command_line() -> None:
    details = asyncio.run(Systemd(FakeSystemd()).details(Scope.SYSTEM, "sshd.service"))
    assert details.exec_start == "/usr/bin/sshd.service --serve"


def slow(fake: FakeSystemd, *stuck: str) -> Runner:
    """``fake``, but commands containing one of ``stuck`` run out of time."""
    async def run(argv: Sequence[str], timeout: float) -> Completed:
        if any(word in argv for word in stuck):
            raise TimeoutError
        return await fake(argv, timeout)
    return run


def test_a_scope_that_does_not_answer_in_time_is_an_error_not_a_crash() -> None:
    systemd = Systemd(slow(FakeSystemd(), "--user"))
    stuck = asyncio.run(systemd.snapshot(Scope.USER))
    assert stuck.units == () and "did not answer" in stuck.error
    assert len(asyncio.run(systemd.snapshot(Scope.SYSTEM)).units) == 3


def test_a_program_that_runs_out_of_time_is_killed_and_named() -> None:
    with pytest.raises(CommandError, match="sleep did not answer within 0.05 s"):
        asyncio.run(run_command(["sleep", "30"], 0.05))


def test_a_first_snapshot_tells_the_loaded_units_early_and_ends_up_the_same() -> None:
    fake = FakeSystemd()
    early: list[Snapshot] = []
    staged = asyncio.run(Systemd(fake).snapshot(Scope.SYSTEM, early.append))
    assert [{u.name for u in s.units} for s in early] == [{"sshd.service", "backup.service"}]
    whole = asyncio.run(Systemd(fake).snapshot(Scope.SYSTEM))
    assert {u.name: u for u in staged.units} == {u.name: u for u in whole.units}


def test_what_was_read_before_a_timeout_is_kept() -> None:
    systemd = Systemd(slow(FakeSystemd(), "list-unit-files"))
    snapshot = asyncio.run(systemd.snapshot(Scope.SYSTEM, lambda _early: None))
    assert "did not answer" in snapshot.error
    assert {u.name for u in snapshot.units} == {"sshd.service", "backup.service"}
