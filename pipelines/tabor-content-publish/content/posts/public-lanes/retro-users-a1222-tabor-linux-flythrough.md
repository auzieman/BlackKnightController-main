---
title: AmigaOne A1222+ Desktop Fly-Through — GIMP, LibreOffice, Games & Web on Tabor Linux
slug: a1222-tabor-linux-desktop-flythrough
summary: A 15-minute tour of Tabor Linux on the AmigaOne A1222+ — running LibreOffice 25.2, GIMP 3, Enaptic, E-Jamz, Rage, accelerated Midori, Doom, Quake II, and FS-UAE on PowerPC SPE.
tags: [amigaone, a1222, tabor-linux, powerpc, retro-users, enlightenment, linux]
theme_variant: retro-users
status: published
seo_title: AmigaOne A1222+ Desktop Fly-Through on Tabor Linux
seo_description: See the AmigaOne A1222+ running LibreOffice, GIMP 3, Enaptic, E-Jamz, Midori, Doom, Quake II, and FS-UAE on Tabor Linux (PowerPC SPE).
hero_image_url: /content-files/assets/tabor/tabor-gimp-libreoffice-impress.jpg
---

We just wrapped a huge week on the **AmigaOne A1222+** running **Tabor Linux** (Debian Trixie rebuilt for `powerpcspe` with Enlightenment/EFL) and recorded a quick ~15-minute fly-through of what's working today.

Watch the video here: [AmigaOne A1222+ Tabor Linux Fly-Through (YouTube)](https://youtu.be/Dacx_OzHmUo)

## Highlights from the desktop

![GIMP 3.0.4 and LibreOffice Impress on the AmigaOne A1222+](/content-files/assets/tabor/tabor-gimp-libreoffice-impress.jpg)

- **Office & Graphics:** The full **LibreOffice 25.2** suite (Writer, Calc, Impress, Draw, Base, Math + offline Help) with big-endian ICU fixes so saving ODTs and exporting PDFs works cleanly, plus **GIMP 3.0.4** and **Ephoto**.
- **Enlightenment Native Apps:** **Enaptic** (our Synaptic-style package manager on APT with a native EFL password prompt), **E-Jamz** for tracker modules and music, **Rage** for video playback, **Ecrire**, and **Evisum**.
- **Web Browsing:** Accelerated **Midori** (WebKitGTK 2.52 + JavaScriptCore JIT work) — takes a moment on heavy pages, but Google Search and even YouTube are working.
- **Games & Emulation:** **Doom** (Chocolate/Crispy/DSDA), **Quake II** (Yamagi Quake II), **OpenArena**, **DOSBox**, **FS-UAE**, and early **E-UAE** testing (still squashing a few E-UAE bugs).

![Midori rendering a live Google search on the AmigaOne A1222+](/content-files/assets/tabor/tabor-midori-google-search.jpg)

![Enaptic, E-Jamz, and Evisum on the A1222+ desktop](/content-files/assets/tabor/tabor-efl-desktop-enaptic-ejamz.jpg)

## What's coming next

We're finishing up the mirror of our consolidated, signed **4,884-package** `tabor-trixie` APT repository so A1222+ users can pull updates directly through Enaptic, packaging a few more everyday apps (music player, mail client), and getting ready to cut a fresh bootable thumb-drive image.
