from app.ui.app_stylesheet import build_fusion_dark_stylesheet, fusion_nav_stylesheet


def test_fusion_stylesheet_contains_tokens():
    qss = build_fusion_dark_stylesheet()
    assert "#0696d7" in qss
    assert "QMainWindow" in qss
    nav = fusion_nav_stylesheet()
    assert "opsNav" in nav