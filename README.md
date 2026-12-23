# Linux Wizard

When a download finishes, click it. The Wizard opens and tells you what it is. Press the big button.

That is the whole idea. You do not need a terminal.

## How to install Linux Wizard (once)

1. Unpack this zip (right-click it, choose Extract Here).
2. Double-click **Install-Linux-Wizard**.
3. You will see a message saying Linux Wizard is installed.

After that, Linux Wizard is in your Mint menu, and it is set to open
downloaded program files and packed files for you.

If double-clicking the installer only opens it as text, right-click it,
choose Properties, then Permissions, tick "Allow executing file as
program", close it, and double-click it again.

## qBittorrent (the AppImage)

The file is called something like `qbittorrent-5.3.0_x86_64.AppImage`.

Click it. Linux Wizard opens and says it is a ready-to-run program.

- **Run it now** — starts qBittorrent straight away.
- **Install it — add to my menu** — puts it in your Mint menu so you can
  find it again like any other program. This is usually the best choice.
- **Just make it runnable** — leaves the file where it is and makes it so
  double-clicking it works.

## Godot (the zip)

The file is called something like `Godot_v4.7.2-stable_linux.x86_64.zip`.

Click it. Linux Wizard looks inside first and shows you the Godot program
inside — it does not just unpack blindly.

- **Extract and run it** — unpacks it into a new folder next to the
  download and starts Godot.
- **Extract and install to menu** — unpacks it and adds Godot to your
  Mint menu.
- **Just extract it** — unpacks it into a new folder and stops there.

The unpacked files always go into a new folder whose name ends in
`-extracted`. Nothing you already have is overwritten.

## Other files

- **.deb files** — Linux Wizard can install them. A password box from
  your own computer may appear; that is normal.
- **.tar.gz and other packed files** — same as the zip: the Wizard looks
  inside first, then gives you the big buttons.
- **.run and .sh installers** — the Wizard warns you first, because these
  can change your computer. Only run ones you trust.
- **Anything else** — the Wizard explains what it can and offers to open
  the file with the usual app. There is no dead end.

## Removing Linux Wizard

Open Linux Wizard and press **Remove Linux Wizard** at the bottom.
That removes its menu entry. Programs you installed with it stay installed.
