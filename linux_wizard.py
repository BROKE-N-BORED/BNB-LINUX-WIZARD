#!/usr/bin/env python3
"""Linux Wizard - a plain-language helper for downloaded Linux files.
Python + Tkinter only (standard library). No terminal needed.
"""
import os
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import threading
import zipfile

APP_NAME = "Linux Wizard"

# ---------- plain-language descriptions ----------
EXT_DESCRIPTIONS = {
    ".appimage": "A complete program in a single file. It does not need a traditional install - you can run it, or add it to your menu.",
    ".zip": "A packed folder (a zip file). Programs inside it need to be unpacked before they can run.",
    ".tar": "A packed folder (a tar file). Programs inside it need to be unpacked before they can run.",
    ".tgz": "A packed folder. Programs inside it need to be unpacked before they can run.",
    ".gz": "A packed file. It needs to be unpacked before it can be used.",
    ".xz": "A packed folder. Programs inside it need to be unpacked before they can run.",
    ".bz2": "A packed folder. Programs inside it need to be unpacked before they can run.",
    ".7z": "A packed folder (a 7z file). Programs inside it need to be unpacked before they can run.",
    ".deb": "An install package for Linux Mint / Ubuntu / Debian. Installing it adds the program to your computer properly.",
    ".run": "An installer script. It can make changes to your computer, so only run it if you trust where it came from.",
    ".sh": "An installer / script file. It can make changes to your computer, so only run it if you trust where it came from.",
}

ARCHIVE_SUFFIXES = (".zip", ".tar.gz", ".tgz", ".tar.xz", ".tar.bz2", ".tar", ".7z")


def human_size(n):
    try:
        n = float(n)
    except Exception:
        return "unknown size"
    for unit in ("bytes", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "bytes" else f"{n:.1f} {unit}"
        n /= 1024.0


def archive_stem(filename):
    low = filename.lower()
    for suf in (".tar.gz", ".tar.xz", ".tar.bz2", ".tgz", ".zip", ".7z", ".tar"):
        if low.endswith(suf):
            return filename[: -len(suf)]
    return os.path.splitext(filename)[0]


def clean_app_name(filename):
    """Derive a menu name from a filename, stripping version / arch / OS bits."""
    stem = archive_stem(filename)
    stem = os.path.splitext(stem)[0]
    parts = re.split(r"[-_\s]+", stem)
    drop_words = {"linux", "stable", "x86", "64", "amd64", "x64", "release", "bin", "appimage"}
    kept = []
    for p in parts:
        low = p.lower()
        if not p:
            continue
        if low in drop_words:
            continue
        if low in ("x86_64",):
            continue
        if re.fullmatch(r"v?\d+(\.\d+)*([.-].*)?", p, flags=re.I):
            continue
        if re.fullmatch(r"\d+", p):
            continue
        kept.append(p)
    if not kept:
        kept = [parts[0]] if parts and parts[0] else ["App"]
    name = " ".join(kept)
    # Godot keeps its capitalisation; otherwise title-case the first word only sensibly
    if name.lower() == "godot":
        return "Godot"
    if name.lower() == "qbittorrent":
        return "qBittorrent"
    return name[:1].upper() + name[1:] if name else "App"


def slugify(name):
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return s or "app"


def detect_type(path):
    """Return dict: kind, ext, title, description."""
    name = os.path.basename(path)
    low = name.lower()
    if low.endswith(".appimage"):
        return {"kind": "appimage", "ext": ".appimage", "title": "A ready-to-run program (AppImage)",
                "description": EXT_DESCRIPTIONS[".appimage"]}
    if low.endswith(".deb"):
        return {"kind": "deb", "ext": ".deb", "title": "An install package (.deb)",
                "description": EXT_DESCRIPTIONS[".deb"]}
    if low.endswith((".run", ".sh")):
        ext = ".run" if low.endswith(".run") else ".sh"
        return {"kind": "script", "ext": ext, "title": "An installer script",
                "description": EXT_DESCRIPTIONS[ext]}
    if low.endswith(".zip"):
        return {"kind": "archive_zip", "ext": ".zip", "title": "A packed folder (.zip)",
                "description": EXT_DESCRIPTIONS[".zip"]}
    if low.endswith((".tar.gz", ".tgz", ".tar.xz", ".tar.bz2", ".tar")):
        return {"kind": "archive_tar", "ext": ".tar", "title": "A packed folder (tar archive)",
                "description": EXT_DESCRIPTIONS[".tar"]}
    if low.endswith(".7z"):
        return {"kind": "archive_7z", "ext": ".7z", "title": "A packed folder (.7z)",
                "description": EXT_DESCRIPTIONS[".7z"]}
    ext = os.path.splitext(low)[1]
    desc = EXT_DESCRIPTIONS.get(ext, "Linux Wizard does not recognise this kind of file. You can still open it with the usual app for it.")
    return {"kind": "unknown", "ext": ext, "title": f"A file ({ext or 'no extension'})",
            "description": desc}


def _is_candidate(name, mode=None):
    """Is this archive entry likely the main program?"""
    base = os.path.basename(name)
    if not base or name.endswith("/"):
        return False
    low = base.lower()
    if low.endswith(".appimage"):
        return True
    if low.startswith("godot"):
        return True
    # no extension + executable bit (or no mode info) = likely a Linux binary
    if "." not in base:
        if mode is None:
            return True
        return bool(mode & 0o111)
    return False


def peek_zip(path):
    result = {"entries": [], "candidate": None, "candidate_kind": None, "error": None}
    try:
        with zipfile.ZipFile(path) as z:
            for info in z.infolist():
                if info.is_dir():
                    continue
                mode = (info.external_attr >> 16) & 0xFFFF
                result["entries"].append(info.filename)
                if result["candidate"] is None and _is_candidate(info.filename, mode if mode else None):
                    result["candidate"] = info.filename
                    result["candidate_kind"] = "appimage" if info.filename.lower().endswith(".appimage") else "binary"
    except Exception as e:
        result["error"] = str(e)
    return result


def peek_tar(path):
    result = {"entries": [], "candidate": None, "candidate_kind": None, "error": None}
    try:
        with tarfile.open(path, "r:*") as t:
            for m in t.getmembers():
                if not m.isfile():
                    continue
                result["entries"].append(m.name)
                if result["candidate"] is None and _is_candidate(m.name, m.mode):
                    result["candidate"] = m.name
                    result["candidate_kind"] = "appimage" if m.name.lower().endswith(".appimage") else "binary"
    except Exception as e:
        result["error"] = str(e)
    return result


def peek_archive(path):
    kind = detect_type(path)["kind"]
    if kind == "archive_zip":
        return peek_zip(path)
    if kind == "archive_tar":
        return peek_tar(path)
    if kind == "archive_7z":
        if shutil.which("7z"):
            return {"entries": [], "candidate": None, "candidate_kind": None, "error": None, "note": "7z is available to unpack this."}
        return {"entries": [], "candidate": None, "candidate_kind": None,
                "error": "The 7z unpacking tool is not installed on this computer, so Linux Wizard cannot open .7z files yet."}
    return {"entries": [], "candidate": None, "candidate_kind": None, "error": None}


def extraction_target(archive_path, dest_dir=None):
    """Folder to extract into - never an existing folder."""
    folder = dest_dir or os.path.dirname(os.path.abspath(archive_path))
    stem = archive_stem(os.path.basename(archive_path))
    base = os.path.join(folder, f"{stem}-extracted")
    target = base
    i = 2
    while os.path.exists(target):
        target = f"{base}-{i}"
        i += 1
    return target


def extract_archive(archive_path, target):
    kind = detect_type(archive_path)["kind"]
    os.makedirs(target, exist_ok=True)
    if kind == "archive_zip":
        with zipfile.ZipFile(archive_path) as z:
            z.extractall(target)
    elif kind == "archive_tar":
        with tarfile.open(archive_path, "r:*") as t:
            try:
                t.extractall(target, filter="data")
            except TypeError:
                t.extractall(target)
    elif kind == "archive_7z":
        if not shutil.which("7z"):
            raise RuntimeError("The 7z unpacking tool is not installed on this computer.")
        subprocess.run(["7z", "x", "-y", f"-o{target}", archive_path], check=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    else:
        raise RuntimeError("That is not a packed folder Linux Wizard can unpack.")
    return target


def desktop_file_content(name, exec_path, comment="Added by Linux Wizard", mime_types=None):
    # Quote the exec path if it contains spaces
    exec_arg = f'"{exec_path}"' if " " in exec_path else exec_path
    lines = [
        "[Desktop Entry]",
        "Type=Application",
        f"Name={name}",
        f"Comment={comment}",
        f"Exec={exec_arg}",
        "Terminal=false",
        "Categories=Utility;",
    ]
    if mime_types:
        lines.append("MimeType=" + ";".join(mime_types) + ";")
    return "\n".join(lines) + "\n"


def write_desktop_launcher(app_name, exec_path, desktop_dir=None):
    desktop_dir = desktop_dir or os.path.expanduser("~/.local/share/applications")
    os.makedirs(desktop_dir, exist_ok=True)
    path = os.path.join(desktop_dir, slugify(app_name) + ".desktop")
    with open(path, "w", encoding="utf-8") as f:
        f.write(desktop_file_content(app_name, exec_path))
    try:
        os.chmod(path, 0o755)
    except OSError:
        pass
    return path


def make_runnable(path):
    st = os.stat(path)
    os.chmod(path, st.st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


def install_program_file(src, app_name=None, applications_dir=None, desktop_dir=None):
    """Copy a program file to ~/Applications, make runnable, add menu launcher."""
    applications_dir = applications_dir or os.path.expanduser("~/Applications")
    os.makedirs(applications_dir, exist_ok=True)
    dest = os.path.join(applications_dir, os.path.basename(src))
    if os.path.abspath(src) != os.path.abspath(dest):
        shutil.copy2(src, dest)
    make_runnable(dest)
    name = app_name or clean_app_name(os.path.basename(src))
    launcher = write_desktop_launcher(name, dest, desktop_dir=desktop_dir)
    return {"installed_path": dest, "launcher": launcher, "name": name}


def remove_wizard_files(home=None):
    home = home or os.path.expanduser("~")
    removed = []
    desktop = os.path.join(home, ".local", "share", "applications", "linux-wizard.desktop")
    if os.path.exists(desktop):
        os.remove(desktop)
        removed.append(desktop)
    folder = os.path.join(home, ".local", "share", "linux-wizard")
    if os.path.isdir(folder):
        shutil.rmtree(folder)
        removed.append(folder)
    return removed


# ---------- GUI (only imported/used when run as an app) ----------
def run_gui(argv):
    import tkinter as tk
    from tkinter import filedialog, messagebox, scrolledtext

    file_path = None
    installed_flag = "--installed" in argv
    args = [a for a in argv[1:] if not a.startswith("--")]
    if args:
        file_path = args[0]

    root = tk.Tk()
    root.title("Linux Wizard")
    root.geometry("640x560")
    root.minsize(560, 480)

    header = tk.Label(root, text="Linux Wizard", font=("Sans", 22, "bold"))
    header.pack(pady=(14, 2))
    sub = tk.Label(root, text="I will tell you what your download is, in plain words.",
                   font=("Sans", 11), wraplength=580)
    sub.pack(pady=(0, 10))

    body = tk.Frame(root)
    body.pack(fill="both", expand=True, padx=18)
    buttons_frame = tk.Frame(root)
    buttons_frame.pack(fill="x", padx=18, pady=6)
    log = scrolledtext.ScrolledText(root, height=8, font=("Monospace", 9))
    log.pack(fill="both", padx=18, pady=(4, 6))

    def say(msg):
        log.insert("end", str(msg) + "\n")
        log.see("end")
        root.update_idletasks()

    def clear_buttons():
        for w in buttons_frame.winfo_children():
            w.destroy()

    def big_button(text, cmd):
        b = tk.Button(buttons_frame, text=text, font=("Sans", 13, "bold"),
                      command=cmd, pady=8)
        b.pack(fill="x", pady=4)
        return b

    def run_detached(path):
        make_runnable(path)
        subprocess.Popen([path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
        say(f"Started: {path}")

    def stream_command(cmd, cwd=None):
        def worker():
            say("Running: " + " ".join(cmd))
            try:
                p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, text=True, bufsize=1)
                for line in p.stdout:
                    root.after(0, say, line.rstrip())
                p.wait()
                root.after(0, say, f"Finished (code {p.returncode}).")
            except Exception as e:
                root.after(0, say, f"Could not run it: {e}")
        threading.Thread(target=worker, daemon=True).start()

    def show_file(path):
        for w in body.winfo_children():
            w.destroy()
        clear_buttons()
        if not os.path.exists(path):
            tk.Label(body, text="That file cannot be found.", font=("Sans", 14, "bold"),
                     wraplength=580).pack(anchor="w")
            tk.Label(body, text=f"Looked for:\n{path}\n\nIt may have been moved. "
                                 "Pick it again with the button below.",
                     font=("Sans", 11), wraplength=580, justify="left").pack(anchor="w", pady=6)
            big_button("Pick a file", pick_file)
            return
        info = detect_type(path)
        size = human_size(os.path.getsize(path))
        name = clean_app_name(os.path.basename(path))
        tk.Label(body, text=info["title"], font=("Sans", 16, "bold"),
                 wraplength=580, justify="left").pack(anchor="w")
        tk.Label(body, text=f"File: {os.path.basename(path)}\nSize: {size}\nWhere: {path}",
                 font=("Sans", 11), wraplength=580, justify="left").pack(anchor="w", pady=6)
        tk.Label(body, text=info["description"], font=("Sans", 11),
                 wraplength=580, justify="left").pack(anchor="w", pady=4)

        kind = info["kind"]
        if kind == "appimage":
            big_button("Run it now", lambda: run_detached(path))
            def do_install():
                r = install_program_file(path)
                say(f"Installed to {r['installed_path']}")
                say(f"Menu entry added: {r['name']} - look for it in your Mint menu.")
                messagebox.showinfo("Linux Wizard", f"{r['name']} is now in your menu.")
            big_button("Install it - add to my menu", do_install)
            big_button("Just make it runnable", lambda: (make_runnable(path), say("It is now runnable. Double-click it any time.")))
        elif kind in ("archive_zip", "archive_tar", "archive_7z"):
            peek = peek_archive(path)
            if peek.get("error"):
                tk.Label(body, text=peek["error"], font=("Sans", 11), fg="red",
                         wraplength=580, justify="left").pack(anchor="w", pady=4)
            else:
                if peek["entries"]:
                    preview = "\n".join(peek["entries"][:12])
                    tk.Label(body, text=f"Inside it:\n{preview}", font=("Sans", 10),
                             wraplength=580, justify="left").pack(anchor="w", pady=4)
                if peek.get("candidate"):
                    tk.Label(body, text=f"The main program inside looks like: {peek['candidate']}",
                             font=("Sans", 11, "bold"), wraplength=580, justify="left").pack(anchor="w", pady=4)
                def do_extract(install=False, run=False):
                    target = extraction_target(path)
                    say(f"Unpacking into: {target}")
                    try:
                        extract_archive(path, target)
                    except Exception as e:
                        say(f"Unpacking failed: {e}")
                        return
                    cand = None
                    if peek.get("candidate"):
                        c = os.path.join(target, peek["candidate"])
                        if os.path.exists(c):
                            cand = c
                    if cand:
                        make_runnable(cand)
                    say(f"Done. Your unpacked files are in:\n{target}")
                    if cand and install:
                        r = install_program_file(cand, app_name=name)
                        say(f"Menu entry added: {r['name']}")
                        messagebox.showinfo("Linux Wizard", f"{r['name']} is now in your menu.")
                    elif cand and run:
                        run_detached(cand)
                    elif run and not cand:
                        say("No single main program was found inside, so nothing was run. Your files are unpacked above.")
                big_button("Extract and run it", lambda: do_extract(run=True))
                big_button("Extract and install to menu", lambda: do_extract(install=True))
                big_button("Just extract it next to the download", lambda: do_extract())
        elif kind == "deb":
            def do_deb():
                if shutil.which("pkexec"):
                    stream_command(["pkexec", "apt-get", "install", "-y", os.path.abspath(path)])
                    say("A password box from your computer may appear - that is normal. Type your computer password there.")
                else:
                    say("The secure password helper (pkexec) was not found. Use the other button instead.")
            big_button("Install it", do_deb)
            big_button("Open with Mint's installer instead",
                       lambda: subprocess.Popen(["xdg-open", path]))
        elif kind == "script":
            tk.Label(body, text="Careful: this is an installer script. Only run it if you trust where it came from.",
                     font=("Sans", 11, "bold"), wraplength=580, justify="left").pack(anchor="w", pady=4)
            big_button("Run the installer", lambda: (make_runnable(path), stream_command([os.path.abspath(path)])))
            big_button("Cancel", lambda: show_home())
        else:
            big_button("Open with the usual app", lambda: subprocess.Popen(["xdg-open", path]))
        big_button("Pick a different file", pick_file)

    def show_home():
        for w in body.winfo_children():
            w.destroy()
        clear_buttons()
        tk.Label(body, text="Pick a downloaded file and I will tell you what it is "
                            "and what to press.", font=("Sans", 12),
                 wraplength=580, justify="left").pack(anchor="w", pady=8)
        big_button("Pick a file", pick_file)

    def pick_file():
        p = filedialog.askopenfilename(title="Pick a downloaded file")
        if p:
            show_file(p)

    # footer: uninstall
    footer = tk.Frame(root)
    footer.pack(fill="x", padx=18, pady=(0, 12))
    def do_remove():
        if messagebox.askyesno("Remove Linux Wizard",
                               "Remove Linux Wizard's menu entry and its installed files?\n\n"
                               "This does NOT remove any programs you installed with it."):
            removed = remove_wizard_files()
            say("Removed: " + (", ".join(removed) if removed else "nothing was found to remove."))
            messagebox.showinfo("Linux Wizard", "Linux Wizard has been removed from the menu.")
    tk.Button(footer, text="Remove Linux Wizard", command=do_remove).pack(side="right")

    if installed_flag:
        messagebox.showinfo("Linux Wizard", "Linux Wizard is installed.\n\n"
                            "Now, when a download finishes, click the downloaded file and Linux Wizard will open and help you.")
    if file_path:
        show_file(file_path)
    else:
        show_home()
    root.mainloop()


def main():
    if "--help" in sys.argv:
        print("Usage: linux_wizard.py [file] [--installed]")
        return
    try:
        run_gui(sys.argv)
    except Exception as e:
        # No display available (or Tk failed) - say so in plain text instead of crashing.
        print(f"Linux Wizard could not open its window: {e}")
        if "--installed" in sys.argv:
            print("Linux Wizard is installed.")
        return


if __name__ == "__main__":
    main()
