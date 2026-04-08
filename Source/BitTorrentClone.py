# Note in terms of my naming conventions:
# -> For variables:
#   - "a_" prefix just denotes "argument"
#   - "m_" prefix just denotes "member"
# -> For classes:
#   - "C" prefix just denotes "class"
#   - "I" prefix just denotes "interface" (or virtual class)
#   - "_" prefix just denotes a "private"/"protected"/internal function 
#       - Since Python doesn't allow for explicit public/private/protected access control (from what I've found)
#
# This is just a style-specific habit I picked up from making larger, low-level projects
# for clarity, collision-avoidance & narrowing down IDE auto-suggestions
# Kind of a "Hungarian-style" convention but easier (for me) to read


# BitTorrentClone.py

# - Main entry point
# - Launch with no args for GUI
#   - or use CLI modes: tracker, node

import sys

def main():
    if len(sys.argv) > 1:
        mode = sys.argv[1].lower()

        if mode == "tracker":
            from Client.Tracker import CTracker
            host = sys.argv[2] if len(sys.argv) > 2 else "127.0.0.1"
            port = int(sys.argv[3]) if len(sys.argv) > 3 else 5002
            CTracker(host, port).Start()

        elif mode == "node":
            from Client.Node import CNode
            host = sys.argv[2] if len(sys.argv) > 2 else "127.0.0.1"
            port = int(sys.argv[3]) if len(sys.argv) > 3 else 5000
            node = CNode(a_host=host, a_port=port)
            node.StartServer()
            if len(sys.argv) > 4:
                t_host = sys.argv[4]
                t_port = int(sys.argv[5]) if len(sys.argv) > 5 else 5002
                node.RegisterWithTracker(t_host, t_port)
            input("Press Enter to stop...\n")
            node.StopServer()

        else:
            print("Usage: python BitTorrentClone.py [gui | tracker | node] [args]")
    else:
        from GUI.Window import CWindow
        CWindow().Run()


if __name__ == "__main__":
    main()