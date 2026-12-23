# System

This project is the recipe of YUTO OS on this computer. It does not change the running system: `yuto build "what changed"` builds a new version from it that starts after a restart. The old version stays in Rollback.

- `FROM localhost/yuto-os:zaklad` has to stay. The whole YUTO OS is underneath it, its source code is in `/usr/share/yuto/zdroj`.
- Programs: `RUN dnf -y install name && dnf clean all`. Check the name with `dnf search` or `dnf info`, they need no admin rights.
- A newer version of a single program, for example Claude Code: find it with `dnf repoquery --latest-limit=1 --qf '%{version}\n' claude-code` and put the exact number in the recipe, `RUN dnf -y install claude-code-VERSION && dnf clean all`. A line without the number would be reused from the previous build and change nothing.
- An npm command for everyone: `RUN npm install -g --prefix=/usr name`. Without `--prefix` it would end up outside the system and disappear.
- Put your own files in this folder and add them with `COPY`. Settings belong in `/etc` or `/usr/lib`, not in `/var` or the home folder.
- Turn on a service with `RUN systemctl enable name.service`.
- Keep `RUN bootc container lint` as the last line.
- No passwords or keys in the recipe: anyone who signs in to this computer can read a version of the system.
- A build takes a few minutes, the first one takes the longest. Give `yuto build` the longest timeout allowed so it is not cut off halfway.
- Write the description for `yuto build` in the person's language and as a result: "Printer in the study", not "added hplip".
- When a build fails, read the last lines `yuto build` prints, fix the recipe and try again. Nothing happens to the running system.

## When YUTO OS replaced Fedora

This applies only when `/var/lib/yuto/fedora/stav.json` exists. The whole old Fedora is then in `/var/stara-fedora`, read only, and `yuto fedora` says what was moved and what stayed in it.

- **Programs that are missing here** are in `/var/lib/yuto/fedora/programy.txt` (name, repository), enabled services are in `sluzby.txt`. First check what already has a replacement here and what is on Flathub. Put only the rest in the recipe, all at once in a single `RUN` line.
- **A third-party repository**: the file is in `/var/stara-fedora/etc/yum.repos.d`, the key in `/var/stara-fedora/etc/pki/rpm-gpg`. Copy them to this folder and add them with `COPY`.
- **Program data** (Docker volumes, Ollama models, the Jellyfin library): get the program into the system first. After the restart stop its service and copy the data from `/var/stara-fedora` through `yuto admin` with `cp -a --reflink=auto`, then run `restorecon -R` on the new place. On the same disk the copy takes no extra space.
- **You may delete it** only when the person explicitly asks for it: `yuto fedora delete`. Tell them first what is still left in it. After that there is no way back to it.
