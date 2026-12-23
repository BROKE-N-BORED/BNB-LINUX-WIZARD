#!/usr/bin/env bash
set -euo pipefail

# Linux Wizard installer - run with bash, normally by double-clicking
# Install-Linux-Wizard.desktop. No terminal is needed.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INSTALL_DIR="$HOME/.local/share/linux-wizard"
APPS_DIR="$HOME/.local/share/applications"

plain_error() {
  local msg="$1"
  if command -v zenity >/dev/null 2>&1; then
    zenity --error --title="Linux Wizard" --text="$msg" || true
  else
    python3 -c "import tkinter,tkinter.messagebox as m; r=tkinter.Tk(); r.withdraw(); m.showerror('Linux Wizard', '''$msg'''); r.destroy()" || printf '%s\n' "$msg"
  fi
}

plain_info() {
  local msg="$1"
  if command -v zenity >/dev/null 2>&1; then
    zenity --info --title="Linux Wizard" --text="$msg" || true
  else
    python3 "$INSTALL_DIR/linux_wizard.py" --installed || printf '%s\n' "$msg"
  fi
}

if ! command -v python3 >/dev/null 2>&1; then
  plain_error "Python 3 was not found on this computer, so Linux Wizard cannot run yet."
  exit 1
fi

if ! python3 -c "import tkinter" >/dev/null 2>&1; then
  plain_error "Linux Wizard needs the Tkinter part of Python, and it is missing on this computer. It is usually installed with the package called python3-tk from the Software Manager."
  exit 1
fi

mkdir -p "$INSTALL_DIR" "$APPS_DIR" "$HOME/Applications"
cp "$SCRIPT_DIR/linux_wizard.py" "$INSTALL_DIR/linux_wizard.py"
chmod +x "$INSTALL_DIR/linux_wizard.py" || true

cat > "$APPS_DIR/linux-wizard.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Linux Wizard
Comment=Opens downloaded programs and packed files and helps you run or install them
Exec=python3 "$INSTALL_DIR/linux_wizard.py" %f
Icon=utilities-terminal
Terminal=false
Categories=Utility;
MimeType=application/vnd.appimage;application/x-executable;application/zip;application/x-tar;application/gzip;application/x-xz;application/x-bzip2;application/x-7z-compressed;application/vnd.debian.binary-package;application/x-deb;
EOF
chmod +x "$APPS_DIR/linux-wizard.desktop" || true

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$APPS_DIR" || true
fi

if command -v xdg-mime >/dev/null 2>&1; then
  xdg-mime default linux-wizard.desktop application/vnd.appimage || true
  xdg-mime default linux-wizard.desktop application/x-executable || true
  xdg-mime default linux-wizard.desktop application/zip || true
  xdg-mime default linux-wizard.desktop application/x-tar || true
  xdg-mime default linux-wizard.desktop application/gzip || true
  xdg-mime default linux-wizard.desktop application/x-xz || true
  xdg-mime default linux-wizard.desktop application/x-bzip2 || true
  xdg-mime default linux-wizard.desktop application/x-7z-compressed || true
  xdg-mime default linux-wizard.desktop application/vnd.debian.binary-package || true
  xdg-mime default linux-wizard.desktop application/x-deb || true
fi

plain_info "Linux Wizard is installed. Now, when a download finishes, click the downloaded file and Linux Wizard will open and help you."
