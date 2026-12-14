"""Open a dedicated VTE terminal for the existing read-only status command."""

import os

import gi

gi.require_version('Gtk', '3.0')
gi.require_version('Vte', '2.91')
from gi.repository import GLib, Gtk, Pango, Vte


def main():
    terminal = Vte.Terminal()
    terminal.set_font(Pango.FontDescription.from_string('Monospace 13'))
    window = Gtk.Window(title='ISTUN Demo - Mission status')
    window.set_default_size(980, 130)
    window.add(terminal)
    window.connect('destroy', Gtk.main_quit)
    terminal.connect('child-exited', lambda *_: Gtk.main_quit())
    terminal.spawn_async(Vte.PtyFlags.DEFAULT, os.getcwd(), ['scripts/demo', 'status'], None,
                         GLib.SpawnFlags.DEFAULT, None, None, -1, None, None)
    window.show_all()
    Gtk.main()


if __name__ == '__main__':
    main()
