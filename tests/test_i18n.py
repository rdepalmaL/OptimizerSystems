from gui.i18n import CATALOG, LANGUAGES, translate


def test_all_languages_have_dashboard_and_menu_labels():
    required = {
        "tab_dashboard", "dashboard_title", "dashboard_actions",
        "menu_file", "menu_view", "menu_help", "menu_exit", "menu_about",
    }
    for language in LANGUAGES:
        assert required <= CATALOG[language].keys()
        assert translate(language, "dashboard_title")
