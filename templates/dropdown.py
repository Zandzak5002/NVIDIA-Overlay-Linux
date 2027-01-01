import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk


class Dropdown(Gtk.MenuButton):
    def __init__(self):
        super().__init__()
        self._items = []
        self._active = -1
        self._callbacks = []
        self._popover = Gtk.Popover()
        self._listbox = Gtk.ListBox()
        self._listbox.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self._listbox.connect("row-activated", self._on_row_activated)
        self._scroll = Gtk.ScrolledWindow()
        self._scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self._scroll.set_propagate_natural_height(True)
        self._scroll.set_max_content_height(320)
        self._scroll.add(self._listbox)
        self._popover.add(self._scroll)
        self._scroll.show_all()
        self.set_popover(self._popover)
        self.set_hexpand(True)
        content = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self._label = Gtk.Label(xalign=0)
        self._label.set_ellipsize(3)
        arrow = Gtk.Image.new_from_icon_name("pan-down-symbolic", Gtk.IconSize.BUTTON)
        content.pack_start(self._label, True, True, 0)
        content.pack_end(arrow, False, False, 0)
        self.add(content)
        self._popover.connect("show", self._on_popover_show)

    def connect(self, signal, callback, *args):
        if signal == "changed":
            self._callbacks.append((callback, args))
            return 0
        return super().connect(signal, callback, *args)

    def _emit_changed(self):
        for callback, args in list(self._callbacks):
            callback(self, *args)

    def append(self, item_id, text):
        row = Gtk.ListBoxRow()
        label = Gtk.Label(label=text, xalign=0)
        label.set_margin_start(8)
        label.set_margin_end(8)
        label.set_margin_top(6)
        label.set_margin_bottom(6)
        row.add(label)
        self._items.append((item_id, text, row))
        self._listbox.add(row)
        row.show_all()
        self._listbox.show_all()
        if self._active < 0:
            self._active = 0
            self._update_label()

    def remove_all(self):
        for _item_id, _text, row in self._items:
            self._listbox.remove(row)
        self._items = []
        self._active = -1
        self._update_label()

    def set_active_id(self, item_id):
        for index, (value, _text, _row) in enumerate(self._items):
            if value == item_id:
                self.set_active(index)
                return True
        return False

    def get_active_id(self):
        if 0 <= self._active < len(self._items):
            return self._items[self._active][0]
        return None

    def get_active(self):
        return self._active

    def get_active_text(self):
        if 0 <= self._active < len(self._items):
            return self._items[self._active][1]
        return ""

    def set_active(self, index):
        if index < 0 or index >= len(self._items):
            changed = self._active != -1
            self._active = -1
            self._update_label()
            if changed:
                self._emit_changed()
            return
        if index != self._active:
            self._active = index
            self._update_label()
            self._emit_changed()

    def _update_label(self):
        if 0 <= self._active < len(self._items):
            self._label.set_text(self._items[self._active][1])
        else:
            self._label.set_text("")

    def _on_row_activated(self, listbox, row):
        index = row.get_index()
        self._popover.popdown()
        if 0 <= index < len(self._items):
            GLib.idle_add(self._select_index, index)

    def _select_index(self, index):
        self.set_active(index)
        return False

    def _on_popover_show(self, popover):
        if 0 <= self._active < len(self._items):
            row = self._items[self._active][2]
            self._listbox.select_row(row)
