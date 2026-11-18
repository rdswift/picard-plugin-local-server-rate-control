"""Local Server Rate Control Plugin"""
#
# Copyright (C) 2026 Bob Swift (rdswift)
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License along
# with this program; if not, see <https://www.gnu.org/licenses/>.

from PyQt6 import QtWidgets

from picard.plugin3.api import (
    OptionsPage,
    PluginApi,
    t_,
)
from picard.webservice import ratecontrol

from .ui_options_local_server_rate_control import Ui_LocalServerRateControlOptionsPage


USER_GUIDE_URL = 'https://picard-plugins-user-guides.readthedocs.io/en/latest/local_server_rate_control/user_guide.html'

RESERVED_URLS = [
    'musicbrainz.org',
    'musicbrainz.eu',
    'acoustid.org',
    'archive.org',
    'readthedocs.org',
    'githubusercontent.com'
]

RESERVED_IPS = [
    '142.132.241.153',          # MusicBrainz server IPv4
    '2a01:4f8:c011:f68::1',     # MusicBrainz server IPv6
]


def is_reserved(host: str) -> bool:
    """Check if the host is one of the reserved servers. This checks the
    list of reserved URLs and the list of reserved IP addresses.

    Args:
        host (str): Host to check.

    Returns:
        bool: True if the host is one of the reserved servers.
    """
    host = host.lower()
    # Check reserved URLs
    for url in RESERVED_URLS:
        if url in host:
            return True

    # Check reserved IPs
    if host in RESERVED_IPS:
        return True

    return False


class LocalServerRateControlOptionsPage(OptionsPage):
    """Local Server Rate Control Options Page"""

    TITLE = t_("ui.options_page_title", "Server Rate Control")
    OPTIONS = {
        'request_rate': {'widgets': ['minimum_delay_label', 'minimum_delay']},
    }
    HELP_URL = USER_GUIDE_URL

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.ui = Ui_LocalServerRateControlOptionsPage()
        self.ui.setupUi(self)

        self.ui.pb_set.clicked.connect(self.set_rate)

    def load(self):
        delay = self.api.plugin_config['request_rate']
        self.ui.minimum_delay.setValue(delay)

        server = str(self.api.global_config.setting['server_host']).strip()
        port = str(self.api.global_config.setting['server_port'])

        self.ui.server_host.setText(server)
        self.ui.server_port.setText(port)

        enabled = bool(server and not is_reserved(server))
        self.ui.pb_set.setEnabled(enabled)

    def save(self):
        delay = max(0, self.ui.minimum_delay.value())
        self.api.plugin_config['request_rate'] = delay

        set_rate(self.api)

    def set_rate(self):
        if set_rate(self.api):
            QtWidgets.QMessageBox.information(
                self.api.tagger.window,
                self.api.tr('ui.dialog.title', "Apply Rate Control Setting"),
                self.api.tr(
                    'ui.dialog.success.text',
                    "The rate control setting was successfully applied.",
                ),
                QtWidgets.QMessageBox.StandardButton.Ok,
                QtWidgets.QMessageBox.StandardButton.Ok,
            )
        else:
            QtWidgets.QMessageBox.warning(
                self.api.tagger.window,
                self.api.tr('ui.dialog.title', "Apply Rate Control Setting"),
                self.api.tr(
                    'ui.dialog.failure.text',
                    "There was an error applying the rate control setting.",
                ),
                QtWidgets.QMessageBox.StandardButton.Ok,
                QtWidgets.QMessageBox.StandardButton.Ok,
            )


def set_rate(api: PluginApi) -> bool:
    """Set the rate in the `ratecontrol` dictionary.

    Args:
        api (PluginApi): Plugin API.
    """
    server: str = api.global_config.setting['server_host']
    if not server.strip() or is_reserved(server.strip()):
        return False
    port: int = api.global_config.setting['server_port']
    rate: int = api.plugin_config['request_rate']
    key = (server, port)
    ratecontrol.set_minimum_delay(key, rate)

    if key not in ratecontrol.REQUEST_DELAY_MINIMUM:
        api.logger.warning(f"There was a problem setting the server delay for {server}, port {port} to {rate} ms.")
        return False

    return True


def enable(api: PluginApi):
    """Called when plugin is enabled."""

    # Initialize settings
    api.plugin_config.register_option(
        'request_rate',
        0,
        title=api.tr("ui.option.title.request_rate", "Request rate limit"),
        in_profile=True,
    )

    # Set the request rate
    set_rate(api)

    # Register the options page
    api.register_options_page(LocalServerRateControlOptionsPage)
