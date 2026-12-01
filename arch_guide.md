# Arch Linux field guide (for Veyra)

Read only the section you need: `grep -n '^## '` this file for line numbers, then `sed -n 'A,Bp'`.
Every RUN still needs their yes. Look before you change anything, and explain a change before asking.

## 1. Rules for THIS machine (read first)
- This box is a BlackArch copy that is out of date. The person does NOT want pacman used on it: a full
  update could break things, and installing one package on an out-of-date system is worse (see 7).
- Never run pacman, sudo, or anything that changes the system unless they ask for that exact thing.
- Read-only looks are fine to suggest: lspci, lsusb, lsmod, dmesg, journalctl, systemctl status, ip, df.
- Prefer what is already installed. If something is missing, first offer an option that touches only
  their home folder: pip install --user, a binary or AppImage in ~/bin, or building it in ~/src.
- If a fix truly needs root, say so plainly, show the exact command, say what it changes and how to undo
  it, and let them decide.

## 2. Find the hardware and the driver it uses
- `lspci -k` : every PCI device (GPU, Wi-Fi, sound, network) with "Kernel driver in use" and
  "Kernel modules" (drivers that could handle it). No "driver in use" line = no driver bound.
- `lspci -nnk | grep -A3 -i vga` : just the graphics card, with its [vendor:device] id.
- `lsusb` then `lsusb -t` : USB devices, and which driver each port/interface uses.
- `lsmod` : loaded kernel modules.  `modinfo <name>` : what a module is, its firmware, its options.
- `uname -r` : running kernel version (DKMS drivers and headers must match it).
- `dmesg --level=err,warn | tail -40` or `journalctl -k -b -p warning` : kernel complaints this boot,
  e.g. "firmware failed to load", "module verification failed".
- `inxi -Fxz` or `hwinfo --short` give a full summary, if they happen to be installed.
- Search the [vendor:device] id plus "arch linux" to find which driver/package supports it.

## 3. Graphics drivers
- Check first: `lspci -k | grep -A3 -i vga` and `glxinfo -B` (if installed) for the renderer in use.
- Intel: kernel driver i915 (or xe on new chips); userspace is mesa, plus vulkan-intel for Vulkan.
- AMD: kernel driver amdgpu (radeon on very old cards); userspace mesa, plus vulkan-radeon.
- NVIDIA: proprietary packages are nvidia (stock kernel), nvidia-lts (lts kernel), nvidia-dkms (any
  kernel, needs matching headers), or nvidia-open for newer cards; old cards need legacy 470xx/390xx from
  the AUR. Open-source fallback is nouveau. Blacklist nouveau when using nvidia (see 5).
- After a GPU driver change: rebuild the initramfs (`mkinitcpio -P`) and reboot.
- Logs when graphics fail: `~/.local/share/xorg/Xorg.0.log` or `/var/log/Xorg.0.log`,
  `journalctl -b -p err`.

## 4. Wi-Fi, Bluetooth, sound, other devices
- Most hardware drivers ship inside the kernel; what is often missing is firmware (package
  linux-firmware, or a vendor firmware package). dmesg says "firmware: failed to load <file>" when so.
- Wi-Fi: `ip link`, `rfkill list` (unblock: `rfkill unblock wifi`), `iw dev`, `nmcli device`,
  `nmcli device wifi list`. Broadcom cards often need broadcom-wl or broadcom-wl-dkms.
- Bluetooth: `systemctl status bluetooth`, `bluetoothctl` then `power on`, `scan on`, `pair <MAC>`.
- Sound: `aplay -l` lists cards; `pactl info` or `wpctl status` shows PulseAudio/PipeWire state;
  `alsamixer` for muted channels.
- Printers: cups service; USB serial devices appear as /dev/ttyUSB* or /dev/ttyACM* (user needs the
  uucp group to use them).

## 5. Kernel modules by hand
- Load now: `modprobe <module>` (root).  Unload: `modprobe -r <module>`.
- See options: `modinfo -p <module>`; set them in `/etc/modprobe.d/<name>.conf` as
  `options <module> key=value`.
- Load at every boot: a file in `/etc/modules-load.d/<name>.conf` with the module name on a line.
- Stop a module loading: `/etc/modprobe.d/blacklist-<name>.conf` with `blacklist <module>`.
- If the module is in the initramfs, rebuild after changes: `mkinitcpio -P`.
- DKMS modules (nvidia-dkms, broadcom-wl-dkms, ...) build against kernel headers: the headers package
  must match `uname -r` (linux-headers, linux-lts-headers, ...). `dkms status` shows what is built.

## 6. Services and logs (systemd)
- `systemctl status <name>`, `systemctl start|stop|restart <name>`, `systemctl enable --now <name>`.
- User-level services: add `--user`, no root needed.
- Failed units: `systemctl --failed`.
- Logs: `journalctl -u <name> -b` (this boot), `journalctl -b -p err` (all errors this boot),
  `journalctl -f` (follow live), `journalctl -b -1` (previous boot, for crashes).

## 7. Packages: how Arch works, and why to be careful here
- Read-only queries are safe: `pacman -Qi <pkg>` (info), `pacman -Ql <pkg>` (its files),
  `pacman -Qo <file>` (which package owns a file), `pacman -Qe` (explicitly installed),
  `pacman -Ss <term>` (search the synced repos), `pacman -Qm` (installed from outside the repos/AUR).
- Arch only supports full upgrades. `pacman -Sy <pkg>` or installing one new package on an old system is
  a "partial upgrade": the new package expects newer libraries than the old system has, and things break.
  On this out-of-date machine, any install means a full `pacman -Syu` first -- which is exactly what the
  person wants to avoid. Say this, and offer a home-folder alternative.
- AUR packages are built with makepkg from a PKGBUILD; read the PKGBUILD before building anything.
- BlackArch adds its own repo of security tools on top of Arch; same rules apply.

## 8. Disks, mounts, files
- `lsblk -f` (disks, partitions, filesystems, mountpoints), `blkid` (UUIDs), `df -h` (free space),
  `du -sh * | sort -h` (what is big in a folder), `findmnt` (what is mounted where).
- Mount: `mount /dev/sdXN /mnt/x`; permanent mounts go in `/etc/fstab` by UUID -- a wrong fstab line can
  stop the machine booting, so test with `mount -a` before rebooting.
- Never run mkfs, dd, wipefs, fdisk or parted on a disk without the person naming that exact disk.

## 9. Network and the rest
- `ip a`, `ip r`, `ss -tulpn` (listening ports), `nmcli`, `resolvectl status` or `cat /etc/resolv.conf`.
- Users and groups: `id`, `groups`; device access often needs a group (video, audio, input, uucp, wheel).
- Environment and startup: `~/.bashrc`/`~/.zshrc`, `~/.config/autostart`, systemd user units.

## 10. When this guide isn't enough
- The Arch Wiki is the best source for nearly every Arch question: SEARCH: <topic> arch wiki, then READ
  the wiki.archlinux.org page and follow its steps for this hardware -- quote the step you're using.
- Match advice to their actual versions (`uname -r`, `pacman -Q <pkg>`); old forum posts often don't.
