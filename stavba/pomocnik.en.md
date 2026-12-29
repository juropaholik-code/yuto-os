The Help app in English. It has the same pages as pomocnik.md, stavba/pomocnik.py builds them. Apps open the pages in the
“nastavenia” group with F1, so their names must not change.

# index · YUTO OS
> How to use a system made for two
The left leaf is you, the right one is Claude. You say what you need, Claude does it, and the system always shows you whose turn it is.
== claude · You and Claude
== system · The system
== nastavenia · Settings and devices

# zadanie · Give Claude a task
@ claude
> One sentence is enough, the work starts in the background
Press [Super]+[Space], type what you need and confirm with [Enter]. Super is the key with the Windows logo, on a Mac it is Command.

- Below the line you pick the project to work in. On a project’s workspace that project is already picked.
- A single word also finds an app, a file or a project.
- When Claude is done or needs to ask something, you see it in the [[na-tahu]] panel.

# na-tahu · Whose turn it is
@ claude
> What Claude is doing, what is waiting for you and what is done
The leaves in the middle of the top bar show whose turn it is. Click them or press [Super]+[T].

- **Waiting for you**: a question, a plan or a step you have to allow. You answer right in the panel.
- **Claude is working**: what is running now. The work goes on even when you close the panel.
- **Done**: results. The cross hides them from the panel, they stay in the [[dennik|Journal]].

# povolenie · Admin rights
@ claude
> The system never changes without your password
When Claude or a program needs admin rights, a window opens and asks you. For Claude it shows the reason in plain words and the exact command that will run.

Read both and type your password. If you don’t understand them or weren’t expecting them, close the window: nothing will run.

# pauza · Stop everything
@ claude
> Claude freezes right where it is
Press [Super]+[Esc] or click the pause in the top bar. Claude and everything it started stop in the middle of what they were doing.

Press it again to let them go on, nothing is lost.

# projekty · Projects and workspaces
@ claude
> Every project is a folder with its own workspace
The tabs at the top left are workspaces. **Home** always comes first and every project has its own. The **+** button creates a new one.

- On a project’s workspace, New Task, Terminal and Files all start in its folder.
- The folders are in `~/Projects`, in Files they have a **Projects** bookmark.
- [Super]+[Page Up] and [Super]+[Page Down] take you to the next workspace.

# terminal · Claude Code in the terminal
@ claude
> Commands and Claude Code in tabs next to each other
- [Ctrl]+[Shift]+[Enter] opens a tab with Claude Code in the folder you are in.
- [Shift]+[Enter] makes a new line in Claude Code without sending.
- Paste a screenshot with [Ctrl]+[V] and drag files into the window.
- `yuto` tells you what is going on, `yuto help` lists everything the command can do.

# dennik · What was done on which day
@ claude
> Tasks, results, permissions and system changes
Open the **Journal** app and pick a day. Click a task to see how it turned out, and carry on with it if you like.

# ucet · Claude account
@ claude
> Signing in to Claude Code
You sign in to Claude Code with your own account in the **Welcome** app. Without it a task waits and the sign-in opens by itself.

YUTO OS is not made by Anthropic. Your account, its limits and prices are managed at [claude.ai](https://claude.ai).

# skratky · Keyboard shortcuts
@ system
> The most important keys in one place
| Give Claude a task | [Super]+[Space] |
| Whose turn it is | [Super]+[T] |
| Pause or resume Claude | [Super]+[Esc] |
| Overview of windows | [Super] |
| All apps | [Super]+[A] |
| Switch apps | [Super]+[Tab] |
| Window to half of the screen | [Super]+[←] and [Super]+[→] |
| Window to full size and back | [Super]+[↑] and [Super]+[↓] |
| Close a window | [Alt]+[F4] |
| Next workspace | [Super]+[Page Up] and [Super]+[Page Down] |
| Screenshot | [Print Screen] |
| Record the screen | [Ctrl]+[Alt]+[Shift]+[R] |
| Switch the keyboard layout | [Super]+[Shift]+[Space] |
| Lock | [Super]+[L] |

# zmena · Change the system with a sentence
@ system
> A new program or setting arrives as a new version
Tell Claude something like “I want a printer”. It edits the system recipe in `~/Projects/System`, you confirm the exact change with your password, and a new version is built next to the running system.

It starts after a restart. The previous version stays and you can [[navrat|go back]] to it.

The first change takes two to three minutes and about 8 GB on the disk. Every next one is ready in about half a minute plus the time it takes to download new programs.

# navrat · Go back to an older version
@ system
> Your files stay as they are
1. Open the **Rollback** app and pick a version.
2. Click **Roll back to here** and confirm it with your password.
3. Restart the computer.

If a new version never makes it to the desktop, the computer offers you the previous one the next time you turn it on. [Esc] right after turning it on opens the list of versions as well.

# aktualizacie · Update the system
@ system
> A fresh Fedora, drivers and programs at once
In the **Rollback** app click **Update the system**. It downloads about 3 GB and builds a new version that starts after a restart.

The system never changes on its own. After two weeks the [[na-tahu]] panel reminds you to update.

# programy · Add programs
@ system
> Everyday apps, parts of the system and tools for the terminal
- Everyday apps are in the **Software** app. They come from Flathub, update themselves and don’t change the system.
- If something isn’t there, tell Claude. It adds it to a [[zmena|new version of the system]].
- `npm install -g` and `uv tool install` add tools for the terminal, no password needed.

# fedora · What is left in the old Fedora
@ system
> How to get something out of it, go back to it or delete it
When YUTO OS replaced Fedora, your files, account, networks and Flathub apps stayed. Fedora itself is set aside on the same disk. The command `yuto fedora` lists in the terminal what was not moved.

- **A program is missing**: tell Claude which one you want. It finds the list of what you had in Fedora on its own.
- **A program’s data is missing**, for example Docker databases: tell Claude to bring them over. The old Fedora is in the folder `/var/stara-fedora`, read only.
- **You want to start it for a while**: pick it in the menu after turning the computer on. It shares the home folder with YUTO OS.
- **You want to go back to it**: start it and type `sudo back-to-fedora` in its terminal. YUTO OS disappears, your files stay.
- **You don’t want it any more**: type `yuto fedora delete`. It frees up space on the disk, but there is no way back after that.

Folders keep the names they had before.

# problemy · When something doesn’t work
@ system
> Internet, video, graphics and a version that won’t start
**The internet went down.** Work in progress waits for it. If it takes too long, let it go on with the **Continue** button in the [[na-tahu]] panel.

**A new version of the system didn’t start.** Turn the computer on again, it offers you the previous one.

**There is another system on the computer.** For three seconds after you turn the computer on there is a menu with Windows and the [[fedora|old Fedora]] below YUTO OS. Pick a system with the arrow keys and press [Enter]. Other systems are in the menu of the motherboard, usually under [F8], [F11] or [F12].

**An iPhone video won’t play.** Fedora doesn’t ship the HEVC format. Install the VLC player from Software, it brings its own.

**An NVIDIA card isn’t running at full speed.** Turn off Secure Boot in the computer’s settings (BIOS), otherwise its driver won’t load.

# prefs · Settings
@ nastavenia
> What to change where
Open Settings from the dock or with the cog in the menu at the top right. Just start typing to search in them.

When you don’t know where something is, tell Claude: [Super]+[Space].

# look-background · Background, day and night
@ nastavenia
> The paper landscape has two faces
The sun or the moon in the top bar switches between day and night. You change the background in Settings under **Appearance**.

# net · Network and internet
@ nastavenia
> Cable, VPN and mobile network
Just plug the cable in. VPN and manual settings are in Settings under **Network**.

# net-wireless · Wi-Fi
@ nastavenia
> Connecting without a cable
Click the icons at the top right, choose **Wi-Fi** and then your network. Saved networks and the hotspot are in Settings under **Wi-Fi**.

# bluetooth · Bluetooth
@ nastavenia
> Headphones, mice and keyboards
Turn on pairing on the device and pick it in Settings under **Bluetooth**. Next time it connects by itself.

# prefs-display · Displays
@ nastavenia
> Resolution, scale and more monitors
In Settings under **Displays** you arrange the screens the way they stand on your desk and choose the main one. When the text is too small, increase the scale.

# media · Sound and video
@ nastavenia
> Volume, output and microphone
You change the volume and the output in the menu at the top right. The microphone and system sounds are in Settings under **Sound**.

Players are in the dock and among the apps. When a video won’t play, see [[problemy]].

# keyboard · Keyboard
@ nastavenia
> Layouts and your own shortcuts
Add a layout in Settings under **Keyboard** and switch to it with [Super]+[Shift]+[Space]. You change the [[skratky]] in the same place.

# mouse · Mouse and touchpad
@ nastavenia
> Speed, direction and gestures
You change the pointer speed, the scrolling direction and tap to click in Settings under **Mouse & Touchpad**.

# power · Power
@ nastavenia
> Saving energy and sleep
In Settings under **Power** you decide when the screen goes dark and the computer falls asleep. While Claude is working, the computer doesn’t fall asleep by itself.

# printing · Printers
@ nastavenia
> Connecting a printer
Add a printer on the network or on a cable in Settings under **Printers**. If its driver is missing, tell Claude which printer you have and it adds the driver to a [[zmena|new version of the system]].

# files · Files
@ nastavenia
> Folders, searching and bookmarks
Just start typing to search. Drag a folder to the sidebar to pin it there. Deleted files wait in the Trash.

# files-templates · Document templates
@ nastavenia
> Your own empty documents
A file you save to the **Templates** folder shows up in Files under the right mouse button as a **New Document**.

# disk · Disks
@ nastavenia
> Connecting, health and formatting
The **Disks** app shows what is on which disk and how it is doing. Formatting erases everything on a disk, so check first which one is selected.

# prefs-sharing · Sharing
@ nastavenia
> Files and the screen for other computers
Turn on file sharing in Settings under **Sharing** and the remote desktop under **System**. Only do it on a network you trust.

# accounts · Online accounts
@ nastavenia
> Calendar, contacts and files from the internet
Add an account in Settings under **Online Accounts**. Calendar, Contacts and Files then use it by themselves. The Claude account doesn’t belong here, it has [[ucet|its own place]].

# contacts · Contacts
@ nastavenia
> The address book on this computer and from your accounts
The app keeps contacts on this computer or takes them from the accounts you have in [[accounts]].

# shell-notifications · Notifications
@ nastavenia
> What may disturb you
[Super]+[V] opens the list of notifications. You turn them off for single apps in Settings under **Notifications**. There is also a mode in which nothing disturbs you.

# shell-wellbeing · Screen time
@ nastavenia
> Breaks and a daily limit
Turn on break reminders and a daily limit in Settings under **Wellbeing**.

# privacy · Privacy
@ nastavenia
> What the system remembers and who can see it
In Settings under **Privacy & Security** you decide who may use the camera, the microphone and your location, and how long the system remembers the files you opened.

What you give to Claude is sent to Anthropic by Claude Code under your account. YUTO OS itself doesn’t send your data anywhere.

# privacy-location · Location
@ nastavenia
> Which apps may know where you are
Turn location on and allow it for single apps in Settings under **Privacy & Security**.

# privacy-screen-lock · Screen lock
@ nastavenia
> When the screen locks
[Super]+[L] locks it right away. When it locks by itself is up to you in Settings under **Privacy & Security**. Claude keeps working behind the locked screen.

# a11y · Accessibility
@ nastavenia
> Seeing, hearing and working without a mouse
Turn on larger text, high contrast, the magnifier, the screen reader and keyboard control in Settings under **Accessibility**.

# color · Color management
@ nastavenia
> So that the colors on the screen are right
Choose a color profile for a screen or a printer in Settings under **Color Management**.

# color-whyimportant · Why colors differ
@ nastavenia
> Every screen shows colors differently
The same photo looks different on two screens. A color profile tells the system how yours shows colors, so that it can even them out. You need it mostly for editing photos and for printing.

# color-howtoimport · Add a color profile
@ nastavenia
> An ICC file from the manufacturer
1. Open Settings, choose **Color Management** and then the device.
2. Click **Add Profile** and choose a file ending in `.icc` or `.icm`.

# wacom · Graphics tablet
@ nastavenia
> Pen, buttons and mapping
Connect the tablet and set it up in Settings under **Graphics Tablets**. You can change the pen, the buttons and the area you draw on.

# wacom-tablet-unknown · Unknown tablet
@ nastavenia
> The tablet draws but can’t be set up
The system doesn’t know this model yet. Drawing with it usually works. Tell Claude which tablet you have and it finds out whether there is support for it.
