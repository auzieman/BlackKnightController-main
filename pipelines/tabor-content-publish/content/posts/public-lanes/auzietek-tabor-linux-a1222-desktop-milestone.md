---
title: Tabor Linux on the AmigaOne A1222+ — Desktop Milestone & Signed APT Consolidation
slug: tabor-linux-a1222-desktop-milestone
summary: A week of bringing up a full Debian Trixie PowerPC SPE desktop on the AmigaOne A1222+ — LibreOffice 25.2, GIMP 3.0.4, Ephoto, Enaptic on APT, accelerated Midori, Rage, and 4,884 consolidated packages heading to a signed public repository.
tags: [tabor-linux, a1222, powerpcspe, debian, enlightenment, auzietek, release]
theme_variant: auzietek
status: published
seo_title: Tabor Linux on the AmigaOne A1222+ — Desktop Milestone
seo_description: Full LibreOffice 25.2, GIMP 3.0.4, Ephoto, Enaptic on APT, accelerated Midori, and Rage running natively on the AmigaOne A1222+ PowerPC SPE desktop.
hero_image_url: /content-files/assets/tabor/tabor-efl-desktop-enaptic-ejamz.jpg
---

Over the past week, **Tabor Linux** (our custom Debian Trixie `powerpcspe` port with an Enlightenment/EFL desktop) crossed the line from a bring-up root into a genuinely usable daily desktop on the **AmigaOne A1222+**.

Watch the ~15-minute desktop fly-through: [Tabor Linux on the A1222+ (YouTube)](https://youtu.be/Dacx_OzHmUo)

## What is working now

![Enaptic, E-Jamz, Evisum, and Terminology on the A1222+ Enlightenment desktop](/content-files/assets/tabor/tabor-efl-desktop-enaptic-ejamz.jpg)

- **Native EFL desktop & package management:** **Enaptic** (our Synaptic-style Enlightenment package manager) now runs natively on APT with reviewed `python3-apt` transactions and a native EFL sudo password prompt (`enaptic-askpass`) for sessions without a `logind` polkit agent. **E-Jamz**, **Ephoto**, **Ecrire**, **Evisum**, **Rage**, and **Terminology** all run natively on the desktop.
- **Full LibreOffice 25.2 & GIMP 3.0.4:** Writer, Calc, Impress, Draw, Base, Math, and English offline Help are installed and verified on the board. Fixing little-endian ICU text-layout data embedded during cross-compilation cleared the Writer Open/Save As crash, so ODT save/reopen and PDF export work natively alongside **GIMP 3.0.4**.

![GIMP 3.0.4 and LibreOffice Impress running side by side on the A1222+](/content-files/assets/tabor/tabor-gimp-libreoffice-impress.jpg)

![LibreOffice Calc and Writer side by side on Tabor Linux](/content-files/assets/tabor/tabor-libreoffice-calc-writer.jpg)

- **Accelerated Web & Media:** **Rage** video playback is much smoother, and **Midori** (WebKitGTK 2.52 with JavaScriptCore JIT work) renders modern pages — including Google Search and even YouTube playback (heavy, but workable).

![Midori rendering a live Google search on the AmigaOne A1222+](/content-files/assets/tabor/tabor-midori-google-search.jpg)

- **Games, Emulation & Dev:** **Doom** (Chocolate/Crispy/DSDA), **Yamagi Quake II**, **OpenArena**, **DOSBox**, **FS-UAE**, and early **E-UAE** testing (still tracking down a few E-UAE bugs), plus **Zed** over OpenGL on the RX 550 talking to our local lab AI server.

## Pending & next up

- **Signed APT repository mirror:** We consolidated **4,884** `powerpcspe` packages (newest-wins across build pools, signed `InRelease` + `Release.gpg`) and are mirroring them into Gitea's Debian package registry ahead of public HTTPS publication and a fresh bootable thumb-drive image.
- **Next apps in the queue:** GTK3 **Audacious**, **Claws Mail** (`libetpan` already built), and evaluating the GTK4 (`6.0`) flavor of our existing `webkit2gtk` 2.52.6 build for **Evolution**.
- **Release polish:** Baking the `libreoffice-common` launcher execute bit and big-endian ICU data fix into rebuilt `.deb`s before cutting the public thumb-drive image.
