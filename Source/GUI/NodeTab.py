# NodeTab.py

# — Node tab: start/stop server, register with tracker, download torrents

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading

from Client.Node        import CNode
from Client.TorrentFile import CTorrentFile


class CNodeTab:
    """Builds and manages the Node tab within the main GUI."""

    # Constructor
    def __init__(self, a_parent, a_log_callback):
        self.m_parent       = a_parent
        self.m_log          = a_log_callback
        self.m_node         = None

        self._BuildUI()

    # UI construction

    def _BuildUI(self):
        # Node settings
        settings = ttk.LabelFrame(self.m_parent, text="Node Settings")
        settings.pack(fill=tk.X, padx=5, pady=5)

        ttk.Label(settings, text="Host:").grid(row=0, column=0, padx=5, pady=2)
        self.m_host_var = tk.StringVar(value="127.0.0.1")
        ttk.Entry(settings, textvariable=self.m_host_var).grid(
            row=0, column=1, padx=5, pady=2
        )

        ttk.Label(settings, text="Port:").grid(row=0, column=2, padx=5, pady=2)
        self.m_port_var = tk.StringVar(value="5000")
        ttk.Entry(settings, textvariable=self.m_port_var).grid(
            row=0, column=3, padx=5, pady=2
        )

        ttk.Label(settings, text="Files Dir:").grid(row=1, column=0, padx=5, pady=2)
        self.m_files_dir_var = tk.StringVar(value="./Files/")
        ttk.Entry(settings, textvariable=self.m_files_dir_var, width=30).grid(
            row=1, column=1, columnspan=3, padx=5, pady=2, sticky=tk.W
        )

        self.m_use_udp_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(settings, text="Use UDP (flooding)", variable=self.m_use_udp_var).grid(
            row=1, column=4, padx=5, pady=2
        )

        # Buttons
        btn_frame = ttk.Frame(self.m_parent)
        btn_frame.pack(fill=tk.X, padx=5, pady=5)

        self.m_start_btn = ttk.Button(btn_frame, text="Start Node", command=self._OnStartNode)
        self.m_start_btn.pack(side=tk.LEFT, padx=5)

        self.m_stop_btn = ttk.Button(
            btn_frame, text="Stop Node", command=self._OnStopNode, state=tk.DISABLED
        )
        self.m_stop_btn.pack(side=tk.LEFT, padx=5)

        self.m_register_btn = ttk.Button(
            btn_frame, text="Register with Tracker",
            command=self._OnRegisterNode, state=tk.DISABLED,
        )
        self.m_register_btn.pack(side=tk.LEFT, padx=5)

        # Tracker connection
        tracker_frame = ttk.LabelFrame(self.m_parent, text="Tracker Connection")
        tracker_frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Label(tracker_frame, text="Tracker Host:").grid(row=0, column=0, padx=5, pady=2)
        self.m_tracker_host_var = tk.StringVar(value="127.0.0.1")
        ttk.Entry(tracker_frame, textvariable=self.m_tracker_host_var).grid(
            row=0, column=1, padx=5, pady=2
        )

        ttk.Label(tracker_frame, text="Tracker Port:").grid(row=0, column=2, padx=5, pady=2)
        self.m_tracker_port_var = tk.StringVar(value="5002")
        ttk.Entry(tracker_frame, textvariable=self.m_tracker_port_var).grid(
            row=0, column=3, padx=5, pady=2
        )

        # Download
        dl_frame = ttk.LabelFrame(self.m_parent, text="Download")
        dl_frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Button(
            dl_frame, text="Load .torrent & Download", command=self._OnDownloadTorrent
        ).pack(padx=5, pady=5)

        self.m_progress = ttk.Progressbar(dl_frame, mode="determinate")
        self.m_progress.pack(fill=tk.X, padx=5, pady=5)

    # Actions

    def _OnStartNode(self):
        try:
            self.m_node = CNode(
                a_host      = self.m_host_var.get(),
                a_port      = int(self.m_port_var.get()),
                a_files_dir = self.m_files_dir_var.get(),
                a_use_udp   = self.m_use_udp_var.get(),
            )
            self.m_node.m_on_log = self.m_log
            self.m_node.StartServer()
            self.m_start_btn.config(state=tk.DISABLED)
            self.m_stop_btn.config(state=tk.NORMAL)
            self.m_register_btn.config(state=tk.NORMAL)
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _OnStopNode(self):
        if self.m_node:
            self.m_node.StopServer()
            self.m_node = None
        self.m_start_btn.config(state=tk.NORMAL)
        self.m_stop_btn.config(state=tk.DISABLED)
        self.m_register_btn.config(state=tk.DISABLED)

    def _OnRegisterNode(self):
        if self.m_node:
            threading.Thread(
                target=self.m_node.RegisterWithTracker,
                args=(self.m_tracker_host_var.get(), int(self.m_tracker_port_var.get())),
                daemon=True,
            ).start()

    def _OnDownloadTorrent(self):
        if not self.m_node:
            messagebox.showwarning("Warning", "Start a node first!")
            return

        path = filedialog.askopenfilename(
            title="Select .torrent to download",
            filetypes=[("Torrent files", "*.torrent"), ("All files", "*.*")],
        )
        if not path:
            return

        try:
            torrent = CTorrentFile.Deserialize(path)
        except Exception as e:
            messagebox.showerror("Error", str(e))
            return

        root = self.m_parent.winfo_toplevel()

        def on_progress(a_current, a_total):
            root.after(
                0, lambda: self.m_progress.config(value=a_current / a_total * 100)
            )

        def do_download():
            result = self.m_node.DownloadTorrent(torrent, a_progress_callback=on_progress)
            if result:
                root.after(0, lambda: messagebox.showinfo("Done", f"Saved to:\n{result}"))
            else:
                root.after(0, lambda: messagebox.showerror("Error", "Download incomplete"))

        threading.Thread(target=do_download, daemon=True).start()