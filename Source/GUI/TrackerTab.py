# TrackerTab.py

# — Tracker tab: start/stop tracker, view registered peers

import tkinter as tk
from tkinter import ttk
import threading

from Client.Tracker import CTracker


class CTrackerTab:
    """Builds and manages the Tracker tab within the main GUI."""

    # Constructor
    def __init__(self, a_parent, a_log_callback):
        self.m_parent  = a_parent
        self.m_log     = a_log_callback
        self.m_tracker = None

        self._BuildUI()

    # UI construction

    def _BuildUI(self):
        # Tracker settings
        settings = ttk.LabelFrame(self.m_parent, text="Tracker Settings")
        settings.pack(fill=tk.X, padx=5, pady=5)

        ttk.Label(settings, text="Host:").grid(row=0, column=0, padx=5, pady=2)
        self.m_host_var = tk.StringVar(value="127.0.0.1")
        ttk.Entry(settings, textvariable=self.m_host_var).grid(
            row=0, column=1, padx=5, pady=2
        )

        ttk.Label(settings, text="Port:").grid(row=0, column=2, padx=5, pady=2)
        self.m_port_var = tk.StringVar(value="5002")
        ttk.Entry(settings, textvariable=self.m_port_var).grid(
            row=0, column=3, padx=5, pady=2
        )

        # Buttons
        btn_frame = ttk.Frame(self.m_parent)
        btn_frame.pack(fill=tk.X, padx=5, pady=5)

        self.m_start_btn = ttk.Button(
            btn_frame, text="Start Tracker", command=self._OnStartTracker
        )
        self.m_start_btn.pack(side=tk.LEFT, padx=5)

        self.m_stop_btn = ttk.Button(
            btn_frame, text="Stop Tracker", command=self._OnStopTracker, state=tk.DISABLED
        )
        self.m_stop_btn.pack(side=tk.LEFT, padx=5)

        self.m_refresh_btn = ttk.Button(
            btn_frame, text="Refresh Peers", command=self._RefreshPeerTree, state=tk.DISABLED
        )
        self.m_refresh_btn.pack(side=tk.LEFT, padx=5)

        # Registered peers
        peer_frame = ttk.LabelFrame(self.m_parent, text="Registered Peers")
        peer_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.m_peer_tree = ttk.Treeview(
            peer_frame, columns=("Hash", "Peers"), show="headings"
        )
        self.m_peer_tree.heading("Hash", text="Chunk Hash")
        self.m_peer_tree.heading("Peers", text="Peers")
        self.m_peer_tree.pack(fill=tk.BOTH, expand=True)

    # Actions

    def _OnStartTracker(self):
        self.m_tracker = CTracker(
            a_host = self.m_host_var.get(),
            a_port = int(self.m_port_var.get()),
        )
        self.m_tracker.m_on_log = self.m_log
        threading.Thread(target=self.m_tracker.Start, daemon=True).start()
        self.m_start_btn.config(state=tk.DISABLED)
        self.m_stop_btn.config(state=tk.NORMAL)
        self.m_refresh_btn.config(state=tk.NORMAL)
        self._AutoRefreshPeerTree()

    def _OnStopTracker(self):
        if self.m_tracker:
            self.m_tracker.Stop()
            self.m_tracker = None
        self.m_start_btn.config(state=tk.NORMAL)
        self.m_stop_btn.config(state=tk.DISABLED)
        self.m_refresh_btn.config(state=tk.DISABLED)

    # Peer tree refresh 

    def _RefreshPeerTree(self):
        """Reads m_peers from the tracker and repopulates the Treeview."""
        self.m_peer_tree.delete(*self.m_peer_tree.get_children())

        if not self.m_tracker:
            return

        with self.m_tracker.m_lock:
            snapshot = {h: list(peers) for h, peers in self.m_tracker.m_peers.items()}

        for a_hash, a_peers in snapshot.items():
            peer_str = ", ".join(f"{h}:{p}" for h, p in a_peers)
            self.m_peer_tree.insert("", tk.END, values=(a_hash, peer_str))

    def _AutoRefreshPeerTree(self):
        """Polls the tracker's peer map every 2 seconds while running."""
        if not self.m_tracker:
            return
        self._RefreshPeerTree()
        self.m_parent.after(2000, self._AutoRefreshPeerTree)