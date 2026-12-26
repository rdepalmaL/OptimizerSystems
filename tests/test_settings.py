from gui.i18n import LANGUAGES, translate
from gui.settings import AppSettings, SettingsStore


def test_settings_round_trip(tmp_path):
    store = SettingsStore()
    store.path = tmp_path / "settings.json"

    expected = AppSettings(language="en-US", appearance="dark")
    store.save(expected)

    assert store.load() == expected
    assert not store.path.with_suffix(".tmp").exists()


def test_translation_has_a_safe_fallback():
    assert translate("not-a-language", "app_title") == "OptimizerSystems"
    assert translate("en-US", "not-a-key") == "not-a-key"
    assert "pt-BR" in LANGUAGES
