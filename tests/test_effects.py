"""When pictures may move: the setting, and a graphics card."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from PySide6.QtGui import QGuiApplication, QRhiDriverInfo

from unitdeck.qt.effects import Effects, drawn_by_the_processor, likely
from unitdeck.qt.settings import SettingsController

Kind = QRhiDriverInfo.DeviceType


@pytest.fixture
def devices(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, qapp: Any) -> Path:
    monkeypatch.setattr(QGuiApplication, "platformName", lambda: "wayland")
    monkeypatch.delenv("LIBGL_ALWAYS_SOFTWARE", raising=False)
    monkeypatch.delenv("QT_QUICK_BACKEND", raising=False)
    (tmp_path / "dri").mkdir()
    (tmp_path / "dri/renderD128").touch()
    return tmp_path


def test_a_graphics_card_is_expected_where_there_is_one(devices: Path) -> None:
    assert likely(devices)
    (devices / "dri/renderD128").unlink()
    assert not likely(devices)
    (devices / "nvidia0").touch()
    assert likely(devices)


@pytest.mark.parametrize(("name", "value"), [("LIBGL_ALWAYS_SOFTWARE", "1"),
                                             ("QT_QUICK_BACKEND", "software")])
def test_none_is_expected_where_software_was_asked_for(
        devices: Path, monkeypatch: pytest.MonkeyPatch, name: str, value: str) -> None:
    monkeypatch.setenv(name, value)
    assert not likely(devices)


@pytest.mark.parametrize(("name", "kind", "software"), [
    ("llvmpipe (LLVM 21.1.0, 256 bits)", Kind.UnknownDevice, True),
    ("SwiftShader Device", Kind.CpuDevice, True),
    ("a processor by another name", Kind.CpuDevice, True),
    ("NVIDIA GeForce RTX 5070 Ti/PCIe/SSE2", Kind.UnknownDevice, False),
    ("AMD Radeon 780M", Kind.IntegratedDevice, False),
])
def test_a_renderer_on_the_processor_is_recognised(name: str, kind: Kind, software: bool) -> None:
    assert drawn_by_the_processor(name, kind) is software


def test_the_level_follows_the_setting_and_needs_a_graphics_card(qapp: Any, xdg: Path) -> None:
    settings = SettingsController()
    effects = Effects(settings)
    told: list[int] = []
    effects.levelChanged.connect(lambda: told.append(effects.level))
    assert effects.level == 0
    effects.set_graphics(True)
    assert effects.level == 2
    settings.setEffects("subtle")
    settings.setEffects("off")
    settings.setEffects("full")
    effects.set_graphics(False)
    assert told == [2, 1, 0, 2, 0]


def test_an_unknown_effect_is_refused_and_the_choice_is_kept(qapp: Any, xdg: Path) -> None:
    settings = SettingsController()
    settings.setEffects("subtle")
    settings.setEffects("everything")
    assert settings.problem
    assert SettingsController().current.effects == "subtle"
