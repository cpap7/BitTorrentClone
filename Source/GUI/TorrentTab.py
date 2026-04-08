# TorrentTab.py

# — Torrent tab: create .torrent files, load and inspect them

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext

from Client.TorrentFile import CTorrentFile


class CTorrentTab:
    """Builds and manages the Torrent Files tab within the main GUI."""

    # Constructor
    def __init__(self, a_parent, a_log_callback):
        self.m_parent = a_parent
        self.m_log    = a_log_callback

        self._BuildUI()

    # UI construction 

    def _BuildUI(self):
        # Create .torrent section
        create_frame = ttk.LabelFrame(self.m_parent, text="Create .torrent File")
        create_frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Label(create_frame, text="Chunk Size:").grid(row=0, column=0, padx=5, pady=2)
        self.m_chunk_size_var = tk.StringVar(value="4096")
        ttk.Entry(create_frame, textvariable=self.m_chunk_size_var).grid(
            row=0, column=1, padx=5, pady=2
        )

        ttk.Label(create_frame, text="Tracker Host:").grid(row=1, column=0, padx=5, pady=2)
        self.m_tracker_host_var = tk.StringVar(value="127.0.0.1")
        ttk.Entry(create_frame, textvariable=self.m_tracker_host_var).grid(
            row=1, column=1, padx=5, pady=2
        )

        ttk.Label(create_frame, text="Tracker Port:").grid(row=1, column=2, padx=5, pady=2)
        self.m_tracker_port_var = tk.StringVar(value="5002")
        ttk.Entry(create_frame, textvariable=self.m_tracker_port_var).grid(
            row=1, column=3, padx=5, pady=2
        )

        ttk.Button(
            create_frame, text="Select File & Create .torrent",
            command=self._OnCreateTorrent,
        ).grid(row=0, column=2, columnspan=2, padx=5, pady=5)

        # View .torrent section
        info_frame = ttk.LabelFrame(self.m_parent, text="Torrent Info")
        info_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        ttk.Button(info_frame, text="Load .torrent", command=self._OnLoadTorrentInfo).pack(
            padx=5, pady=5
        )
        self.m_torrent_info = scrolledtext.ScrolledText(
            info_frame, height=10, state=tk.DISABLED
        )
        self.m_torrent_info.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)

    # Actions

    def _OnCreateTorrent(self):
        src = filedialog.askopenfilename(title="Select file to split into chunks")
        if not src:
            return
        try:
            t = CTorrentFile.CreateFromFile(
                src,
                a_chunk_length = int(self.m_chunk_size_var.get()),
                a_tracker_host = self.m_tracker_host_var.get(),
                a_tracker_port = int(self.m_tracker_port_var.get()),
            )
            dst = filedialog.asksaveasfilename(
                title="Save .torrent",
                defaultextension=".torrent",
                filetypes=[("Torrent files", "*.torrent")],
            )
            if dst:
                t.Serialize(dst)
                self.m_log(f"[GUI] Created {dst} ({len(t.m_chunks)} chunks)")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _OnLoadTorrentInfo(self):
        path = filedialog.askopenfilename(
            title="Load .torrent",
            filetypes=[("Torrent files", "*.torrent"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            t = CTorrentFile.Deserialize(path)
            text = (
                f"File:     {t.m_file_name}\n"
                f"Chunk:    {t.m_chunk_length} bytes\n"
                f"Tracker:  {t.m_tracker_host}:{t.m_tracker_port}\n"
                f"Chunks ({len(t.m_chunks)}):\n"
            )
            for i, h in enumerate(t.m_chunks):
                text += f"  [{i}] {h}\n"
            self.m_torrent_info.config(state=tk.NORMAL)
            self.m_torrent_info.delete("1.0", tk.END)
            self.m_torrent_info.insert(tk.END, text)
            self.m_torrent_info.config(state=tk.DISABLED)
        except Exception as e:
            messagebox.showerror("Error", str(e))