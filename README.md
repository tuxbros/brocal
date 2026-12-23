<div align="center">

<img src="data/brocal.svg" alt="BroCal icon" width="96" height="96">

<h1>BroCal</h1>

<p><strong>A frosted calendar popup for the Xfce panel.</strong><br>
Week numbers, quick month and year jumps, and little day notes — one click away.</p>

<p>
<img src="https://img.shields.io/badge/Debian%20%2F%20Xfce-0f766e?style=flat-square&logo=debian&logoColor=white" alt="Debian / Xfce">
<img src="https://img.shields.io/badge/Python%203%20%C2%B7%20GTK%203-6d28d9?style=flat-square&logo=python&logoColor=white" alt="Python 3 · GTK 3">
<a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-0ea5e9?style=flat-square" alt="License: MIT"></a>
<img src="https://img.shields.io/badge/by-Tux%20Bros-334155?style=flat-square" alt="Tux Bros">
</p>

<img src="screenshots/winter.png" alt="BroCal in the Icy Winter theme" width="420"><br>
<b>Icy Winter</b> · frosted and calm

</div>

## Highlights

- **Panel popup** — a rounded, semi-transparent card above the panel; closes on `Esc` or a click outside.
- **Toggle** — run `brocal` again to close it, perfect for the panel clock or a keyboard shortcut.
- **Pin** — keep it open while you plan.
- **Calendar views** — Monday-first days with ISO week numbers, Months and Years views, mouse-wheel month stepping.
- **Day notes** — short local notes per day, saved in `~/.local/share/brocal/notes.json`.

## Quick start

Download `brocal_1.0.0_all.deb` from [Releases](https://github.com/tuxbros/brocal/releases), then:

```bash
sudo apt install ./brocal_1.0.0_all.deb
```

<details>
<summary><b>Usage</b></summary>

```
brocal            # open, or close if already open
brocal --center   # open in the middle of the screen
brocal --preview  # sample notes, notes file untouched
```
</details>

<details>
<summary><b>Dependencies</b></summary>

`python3`, `python3-gi`, `python3-gi-cairo`, `gir1.2-gtk-3.0`
</details>

<details>
<summary><b>Build from source</b></summary>

```bash
./build.sh
```
</details>

---

<div align="center"><sub>MIT License · © 2026 Tux Bros</sub></div>
