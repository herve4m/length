# orientation.py
#
# Copyright 2025, 2026 Hervé Quatremain
#
# This file is part of Length.
#
# Length is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software
# Foundation, either version 3 of the License, or (at your option) any later
# version.
#
# Length is distributed in the hope that it will be useful, but WITHOUT ANY
# WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR
# A PARTICULAR PURPOSE. See the GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License along with
# Length. If not, see <https://www.gnu.org/licenses/>.
#
# SPDX-License-Identifier: GPL-3.0-or-later

import logging

from gi.repository import Gdk, Gtk

logger = logging.getLogger(__name__)


@Gtk.Template(resource_path="/io/github/herve4m/Length/ui/orientation.ui")
class OrientationControl(Gtk.Box):
    __gtype_name__ = "OrientationControl"

    h_toggle = Gtk.Template.Child()
    v_toggle = Gtk.Template.Child()

    def __init__(self, application_window) -> None:
        """Initialize the object."""
        super().__init__()
        self.application_window = application_window

    def update_orientation(self) -> None:
        """Update the toggle buttons according to the current orientation."""
        w, h = self.application_window.get_default_size()
        self.h_toggle.set_active(w > h)
        self.v_toggle.set_active(w <= h)
        self._set_class(w, h)

    def on_map(self, surface) -> None:
        """Hook into the toplevel surface layout negotiation.

        Must be called after the window is mapped (the Gdk.Surface exists).
        """
        self._forced_size = None
        surface.connect_after("compute-size", self._on_compute_size)

    def _on_compute_size(self, toplevel, size) -> None:
        """Override the surface size computed by Gtk.Window.

        Gtk 4 provides no API to resize a visible window (once the user has
        resized it, Gtk.Window.set_default_size() has no effect). However,
        the size of a floating toplevel is negotiated through the
        Gdk.Toplevel::compute-size signal, which is emitted when the layout
        is requested. Connecting after the Gtk.Window handler lets us replace
        the size that Gtk computed with the rotated one.
        """
        if self._forced_size:
            size.set_size(*self._forced_size)
            self._forced_size = None

    def rotate(self) -> None:
        """Swap the width and the height of the window."""
        win = self.application_window
        surface = win.get_surface()
        if surface is None:
            return

        # Do not fight the compositor when it imposes the window size.
        state = surface.get_state()
        if state & (
            Gdk.ToplevelState.MAXIMIZED
            | Gdk.ToplevelState.FULLSCREEN
            | Gdk.ToplevelState.TILED
        ):
            logger.debug(f"Cannot rotate the window in state {state}")
            return

        w, h = win.get_default_size()
        win.set_default_size(h, w)

        # The surface size includes the client-side decoration shadow, which
        # is symmetrical, so swapping the dimensions preserves the content
        # size.
        self._forced_size = (surface.get_height(), surface.get_width())
        surface.request_layout()
        self._set_class(h, w)

        if (
            self.application_window.context.track_pointer
            and self.application_window.context.track_locked
        ):
            (
                self.application_window.context.track_pos_x,
                self.application_window.context.track_pos_y,
            ) = (
                self.application_window.context.track_pos_y,
                self.application_window.context.track_pos_x,
            )

    def _set_class(self, w: int, h: int):
        """Add the horizontal or vertical CSS class to the application window."""
        if w > h:
            self.application_window.remove_css_class("vertical")
            self.application_window.add_css_class("horizontal")
        else:
            self.application_window.remove_css_class("horizontal")
            self.application_window.add_css_class("vertical")

    @Gtk.Template.Callback()
    def _orientation_toggled(self, toggle) -> None:
        w, h = self.application_window.get_default_size()
        if toggle.get_active():
            if w < h:
                logger.debug(f"Going from vertical to horizontal w={w} h={h}")
                self.rotate()
        elif w > h:
            logger.debug(f"Going from horizontal to vertical w={w} h={h}")
            self.rotate()
