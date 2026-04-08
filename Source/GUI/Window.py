# GUI.py

# — Main application window
# — Ties together the Node, Tracker, and Torrent tabs with a shared log

import tkinter as tk
from tkinter import ttk, scrolledtext

from .NodeTab    import CNodeTab
from .TrackerTab import CTrackerTab
from .TorrentTab import CTorrentTab


class CWindow:
    """Main application window with tabbed interface."""

    # Constructor
    def __init__(self):
        self.m_root = tk.Tk()
        self.m_root.title("BitTorrent Clone")
        self.m_root.geometry("850x650")

        self._BuildUI()

    # UI initialization
    def _BuildUI(self):
        notebook = ttk.Notebook(self.m_root)
        notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Tabs
        node_frame    = ttk.Frame(notebook)
        tracker_frame = ttk.Frame(notebook)
        torrent_frame = ttk.Frame(notebook)

        notebook.add(node_frame,    text="Node")
        notebook.add(tracker_frame, text="Tracker")
        notebook.add(torrent_frame, text="Torrent Files")

        # Shared log panel
        log_frame = ttk.LabelFrame(self.m_root, text="Log")
        log_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.m_log_text = scrolledtext.ScrolledText(
            log_frame, height=10, state=tk.DISABLED
        )
        self.m_log_text.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)

        # Initialize tabs, pass shared log callback
        self.m_node_tab    = CNodeTab(node_frame,       self._Log)
        self.m_tracker_tab = CTrackerTab(tracker_frame, self._Log)
        self.m_torrent_tab = CTorrentTab(torrent_frame, self._Log)

    # Log helpers
    def _Log(self, a_message):
        self.m_root.after(0, self._AppendLog, a_message)

    def _AppendLog(self, a_message):
        self.m_log_text.config(state=tk.NORMAL)
        self.m_log_text.insert(tk.END, a_message + "\n")
        self.m_log_text.see(tk.END)
        self.m_log_text.config(state=tk.DISABLED)

    # Main loop
    def Run(self):
        self.m_root.mainloop()