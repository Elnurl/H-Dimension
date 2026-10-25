from app.alerts.email import EmailMixin
from app.ui.mixins.agent_chat import AgentChatMixin
from app.ui.mixins.alert_dispatch import AlertDispatchMixin
from app.ui.mixins.custom_tabs import CustomTabsMixin
from app.ui.mixins.ops_drafts import OpsDraftsMixin


def test_email_mixin_exposes_send_and_admin_helpers():
    assert hasattr(EmailMixin, "send_email_alert")
    assert hasattr(EmailMixin, "load_email_config")
    assert hasattr(EmailMixin, "_send_email_via_config")


def test_alert_dispatch_mixin_exposes_channel_routes():
    assert hasattr(AlertDispatchMixin, "_dispatch_email_route")
    assert hasattr(AlertDispatchMixin, "_http_post_json")
    assert hasattr(AlertDispatchMixin, "_dispatch_pagerduty_route")


def test_agent_chat_mixin_exposes_ask_path():
    assert hasattr(AgentChatMixin, "send_agent_chat")
    assert hasattr(AgentChatMixin, "_start_instrumentation_agent")
    assert hasattr(AgentChatMixin, "show_agent_decisions_dialog")


def test_ops_drafts_mixin_exposes_fleet_and_approve():
    assert hasattr(OpsDraftsMixin, "refresh_fleet_dashboard")
    assert hasattr(OpsDraftsMixin, "refresh_retrain_signals_panel")
    assert hasattr(OpsDraftsMixin, "_execute_approved_agent_draft")
    assert hasattr(OpsDraftsMixin, "_create_custom_tab_from_config")


def test_custom_tabs_mixin_exposes_crud():
    assert hasattr(CustomTabsMixin, "add_custom_tab")
    assert hasattr(CustomTabsMixin, "load_custom_tabs")
    assert hasattr(CustomTabsMixin, "remove_custom_tab")
    assert hasattr(CustomTabsMixin, "setup_custom_tabs_button")
