# YUTO OS

**A Linux desktop built around Claude Code.** Say what you need in one sentence, Claude works on it in the background, and the system always shows whose turn it is.

![The YUTO OS desktop with the Your Turn panel open](dokumenty/snimky-en/na-tahu.png)

*[Slovenská verzia](README.sk.md)*

YUTO OS is an independent project. It is not made, endorsed or supported by Anthropic, the Fedora Project or Red Hat.

## Status

Version 0.1, an early preview.

- **Tested in virtual machines only.** It has not run on a real computer yet, so graphics drivers, Wi‑Fi, Bluetooth and sleep are untested.
- **No ready-made download.** You build the system from this repository.
- **The interface speaks English and Slovak.** Code comments, most file names and the notes Claude reads about the system are in Slovak. Claude still answers in the language you write in.

Don’t install it on a computer that holds anything you can’t afford to lose.

## What’s different

The logo is a Y made of two leaves: the left one is you, the right one is Claude. Purple belongs to you and the system, clay shows up only where Claude acts.

| | What it does | How to open it |
|---|---|---|
| **New Task** | One sentence is enough and Claude starts in the background. It also finds apps and files. | Super + Space |
| **Your Turn** | What Claude is doing, what is waiting for you and what is done. | Super + T |
| **Pause** | Freezes everything Claude is doing right where it is. Press it again to let it go on. | Super + Esc |
| **Permission** | Admin rights always go through a window with the reason, the exact command and your password. | opens by itself |
| **Projects** | Every project has its own workspace and a tab in the top bar. | the + button |
| **Rollback** | Versions of the system, the differences between them and the way back. | Rollback app |
| **Journal** | What was asked, finished, allowed and changed. | Journal app |

| | |
|---|---|
| ![New Task](dokumenty/snimky-en/zadanie.png) | ![Permission](dokumenty/snimky-en/povolenie.png) |
| ![Rollback](dokumenty/snimky-en/navrat.png) | ![Pause](dokumenty/snimky-en/pauza.png) |
| ![Journal](dokumenty/snimky-en/dennik.png) | ![Night](dokumenty/snimky-en/noc.png) |

### You change the system by asking

The running system is never rewritten in place. Say “I need a printer” and Claude edits the recipe in `~/Projects/System`. You confirm the exact change with your password and a new version is built next to the running one. It starts after a restart, and the previous version stays on the disk.

If a new version doesn’t make it to the desktop, the computer offers you the previous one the next time you turn it on.

Everything here can also be done from a terminal with the `yuto` command. `yuto help` lists what it can do.

## Try it in a window

Nothing gets installed and your own system isn’t touched. You need:

- a 64-bit Intel or AMD computer with virtualization turned on, ideally with 16 GB of memory
- Linux with Podman, Docker and QEMU (on Fedora: `sudo dnf install qemu-kvm`). Everything here was built and tested on Fedora 45.
- roughly 40 GB of free disk space and a good connection, the first build downloads several gigabytes

Build the system image, turn it into a virtual disk and start it:

```bash
./postav.sh image
```

```bash
./postav.sh disk
```

```bash
./vyskusaj.sh
```

The `disk` step runs a container with administrator rights, because it partitions and formats a disk inside a file.

On the first start, pick a language, a keyboard, a name and a password. This disk offers the Slovak keyboard first, so choose yours. The Welcome window then helps you sign in to Claude Code with your own account.

- Shortcuts with Super belong to your own system until you press **Ctrl + Alt + G**. Press it again to take them back.
- GNOME always keeps Super + Esc for itself, so in the window use the Pause button in the top bar.
- The virtual machine remembers everything. `./vyskusaj.sh --fresh` starts over.

## Install it on a computer

```bash
./postav.sh iso
```

This creates `vystup/yuto-os-0.1.iso`. Write it to a USB stick of at least 8 GB with Fedora Media Writer, which erases the stick. Start the computer from it and choose **YUTO OS in English**. The system runs straight from the stick, so you can look around before you install anything.

**Installing to a whole disk erases that disk.** Back up first, and use a disk with nothing on it if you can.

- **Other systems:** a system on another disk stays as it is. Windows shows up in the boot menu below YUTO OS.
- **Secure Boot:** turn it off. The NVIDIA module is signed with the Universal Blue key and won’t load otherwise.
- **NVIDIA:** the included open kernel module needs a GTX 16 or RTX 20 series card or newer.
- **iPhone videos (HEVC):** Fedora doesn’t ship this codec because of patents. VLC from the Software app plays them.

### In place of Fedora

If the disk holds Fedora Workstation, YUTO OS can take its place. Your files, account, networks, printers and Flathub apps stay, and the old Fedora is kept next to it so you can go back. To do that, pick Fedora in the boot menu and run `sudo back-to-fedora` in its terminal.

It works with Fedora partitioned the way its own installer does it (UEFI, btrfs, ext4 `/boot`) and needs 30 GB of free space. If something doesn’t fit, the installer changes nothing and tells you why. This path has also been tested in virtual machines only.

## Updates

`yuto update`, or **Update the system** in Rollback, downloads a fresh Fedora with new drivers and programs (about 3 GB) and builds a new version from it on your computer. The system never changes on its own.

There is no update server yet. New versions of YUTO OS’s own apps don’t arrive by themselves, you have to build them from this repository.

## What comes from where

| Part | Source |
|---|---|
| Kernel, GNOME, programs | Fedora 45 (`silverblue:45`) |
| NVIDIA driver | prebuilt kernel module from Universal Blue (`akmods-nvidia-open`), the rest from negativo17 |
| Claude Code | Anthropic’s official repository, unmodified |
| H.264 codec (MP4, video on the web) | OpenH264 as distributed by Cisco, from the repository Fedora points to |
| Desktop, apps, services, artwork, sounds, installation | this repository |
| Fonts | Playfair Display and Atkinson Hyperlegible, both under the Open Font License |

YUTO OS contains modified Fedora software. The original is at [fedoraproject.org](https://fedoraproject.org).

## Finding your way around the source

| Folder | What’s inside |
|---|---|
| `Containerfile`, `stavba/` | the recipe of the system and the steps that put it together, the built-in help, missing translations |
| `Containerfile.iso`, `nazivo/` | the installation medium |
| `system/` | apps, services, the GNOME Shell extension and settings, laid out as they are in the system |
| `system/usr/share/yuto/jazyk/` | the English dictionary, texts in the code are in Slovak |
| `vzhlad/` | the program that draws all the artwork, and its output |
| `testy/` | unit tests (`./postav.sh test`) and a tool that drives a test virtual machine |
| `dokumenty/` | screenshots |

`./postav.sh art` redraws the icons, cursors, wallpapers and sounds. You only need it if you change something in `vzhlad/`.

YUTO OS was designed and written together with Claude Code.

## License

YUTO OS’s own code, artwork, sounds and texts are free software under the [GNU General Public License](LICENSE), version 3 or any later version. The Playfair Display font in `vzhlad/` is under the [SIL Open Font License](vzhlad/pismo/OFL.txt).

Everything the build downloads keeps its own license. The NVIDIA driver and Claude Code are not open source, and Claude Code is covered by [Anthropic’s terms](https://code.claude.com/docs/en/legal-and-compliance). If you want to pass on a finished image or ISO, check the terms of Claude Code and of the [OpenH264 codec](https://www.openh264.org/BINARY_LICENSE.txt) first.

Claude and Claude Code are trademarks of Anthropic. Fedora is a trademark of Red Hat. Windows is a trademark of Microsoft.
