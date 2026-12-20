"""Custom monitoring tab create / load / delete mix-in."""

from __future__ import annotations

import logging
import uuid

from PyQt5.QtWidgets import QDialog, QMenu, QMessageBox

from app.tabs.custom_tab.widget import CustomMonitoringTab
from app.ui.tab_configuration_dialog import TabConfigurationDialog

logger = logging.getLogger("SecureAnomalyDetection")


class CustomTabsMixin:
    def setup_custom_tabs_button(self):
        """Placeholder - button is now added to toolbar in setup_toolbar()"""
        pass

    def add_custom_tab(self):
        """Open dialog to create a new custom monitoring tab"""
        dialog = TabConfigurationDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            config = dialog.config
            
            # Generate unique tab ID
            tab_id = str(uuid.uuid4())
            
            # Save configuration
            self.tab_config_manager.add_config(tab_id, config)
            
            custom_tab = CustomMonitoringTab(tab_id, config, self)
            tab_index = self.tabs.addTab(custom_tab, config['title'])
            self.custom_tabs[tab_id] = custom_tab
            self.tabs.setCurrentIndex(tab_index)
            self.refresh_fleet_dashboard()
            self._refresh_ops_nav()
            
            logger.info(f"Created new custom monitoring tab: {config['title']} (ID: {tab_id})")
    
    def load_custom_tabs(self):
        """Load existing custom tabs from saved configurations"""
        config_ids = self.tab_config_manager.list_configs()
        total = max(1, len(config_ids))
        for index, tab_id in enumerate(config_ids):
            config = self.tab_config_manager.get_config(tab_id)
            if config:
                try:
                    custom_tab = CustomMonitoringTab(tab_id, config, self)
                    self.tabs.addTab(custom_tab, config['title'])
                    self.custom_tabs[tab_id] = custom_tab
                    logger.info(f"Loaded custom tab: {config['title']} (ID: {tab_id})")
                except Exception as e:
                    logger.error(f"Error loading custom tab {tab_id}: {str(e)}")
            from app.ui.splash_screen import pulse_splash

            pulse_splash(72 + int(16 * (index + 1) / total))
        if hasattr(self, "refresh_fleet_dashboard"):
            self.refresh_fleet_dashboard()
        self._hide_primary_tab_bar_entries()

    def on_tab_context_menu(self, position):
        """Show context menu for custom tabs (right-click)."""
        if not self.service_layer.authorize(self.current_username, "manage_users", resource="admin/users"):
            return

        tab_index = self.tabs.tabBar().tabAt(position)
        if tab_index < 0:
            return

        tab_widget = self.tabs.widget(tab_index)
        tab_id = None
        for tid, widget in self.custom_tabs.items():
            if widget == tab_widget:
                tab_id = tid
                break

        if not tab_id:
            return

        menu = QMenu(self)
        delete_action = menu.addAction("Delete Tab")
        delete_action.triggered.connect(lambda: self.remove_custom_tab(tab_id))
        menu.exec_(self.tabs.tabBar().mapToGlobal(position))
    
    def remove_custom_tab(self, tab_id):
        """Remove a custom tab (admin only)"""
        if not self.service_layer.authorize(self.current_username, "delete_tab", resource=f"tab:{tab_id}"):
            QMessageBox.warning(self, "Permission Denied", 
                              "Only administrators can remove custom tabs.")
            return False
        
        if tab_id in self.custom_tabs:
            # Stop monitoring if active
            custom_tab = self.custom_tabs[tab_id]
            if hasattr(custom_tab, 'monitoring_active') and custom_tab.monitoring_active:
                reply = QMessageBox.question(
                    self,
                    "Stop Monitoring?",
                    f"Tab '{custom_tab.config['title']}' is currently monitoring. "
                    "Stop monitoring and remove tab?",
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No
                )
                if reply == QMessageBox.No:
                    return False
                custom_tab.stop_monitoring()
            
            for i in range(self.tabs.count()):
                if self.tabs.widget(i) == custom_tab:
                    self.tabs.removeTab(i)
                    break
            
            # Remove from tracking
            del self.custom_tabs[tab_id]
            
            # Remove from config
            self.tab_config_manager.remove_config(tab_id)
            
            logger.info(f"Removed custom tab: {tab_id}")
            if hasattr(self, "_refresh_ops_nav"):
                self._refresh_ops_nav()
            return True
        
        return False
