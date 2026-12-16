<h1 align="center">XMB5</h1>

## Nick's development fork

This is a modified version of [mushidani's XMB5](https://github.com/mushidani/XMB5), based on [ZhiThemes by Zhi](https://github.com/itsRealZhi/ZhiThemes). Our development branch is `nick/xmb-home`; upstream release links below refer to the original project.

The first UI revision separates Photo, Music, and Video into their own categories. Photo browses screenshots and Video browses captured videos. Music currently shows an empty state because a music-library connection has not been added. Game continues to use XMB5's existing folder controls.

Revision `1.0-beta-nick.2` adds **Network → Internet Browser**, linked to the installed ProsperoWeb native Media app (`PRWB00001`). The shortcut uses the app's captured catalog launch link and stays inactive if the app or its link is unavailable.

A live check on firmware **12.70** launched ProsperoWeb from XMB, rendered DuckDuckGo over HTTPS, edited and submitted an address with the controller keyboard, and scrolled the page. Closing the app through the native PS Switcher returned to the same Network selection. These results cover those actions in the tested session.

Revision `1.0-beta-nick.3` shows **Nothing here yet.** with the configured icon in empty custom categories. This supports an empty Friends section while its content is undecided.

The stock focus outline follows XMB visibility through the existing UI callbacks even when the optional tick callback is unavailable. Hiding it in XMB and restoring selection in native Settings and Control Center were verified on firmware 12.70. See [Building](docs/BUILDING.md) for the explicit external-wave-pack build option.

## Optional PS3-style dashboard layout

The [optional layout](examples/ps3-dashboard/PS5XMB_columns.json) puts **PlayStation Store** and **Friends** after **Network**. It uses the existing shopping bag and Friends icons. Both columns start empty. Store groups apps you choose, and Friends is a placeholder without account or social features.

- **Fresh layout** — If you have no saved columns or custom category order, copy the example to `/user/data/XMB5/PS5XMB_columns.json` and reopen XMB5.
- **Existing layout** — Keep your saved files. Under **Game**, use **Triangle → New Column** to add any missing sections. Use **Column Icon** and **Move Column Left/Right** to set their icons and positions.

On an installed app, choose **Triangle → Move to Column → PlayStation Store**. The example leaves Game folders and app assignments alone. You can still use **New Folder** and **Add to Folder** under Game.

Keep theme packages, artwork, rendered media and personal configurations outside the repository. The example contains only names, icon references and empty lists. Run `node xmb_patch/tests/check_ps3_dashboard_layout.js` to check the layout locally.


<p align="center">
  <b>The classic PlayStation 3 experience, reimagined for PlayStation 5.</b>
</p>

<p align="center">
  <a href="https://github.com/mushidani/XMB5/releases">
    <img src="https://img.shields.io/github/v/release/mushidani/XMB5?include_prereleases&style=for-the-badge&label=VERSION&color=0070cc" alt="Version">
  </a>
  <a href="https://github.com/mushidani/XMB5/releases">
    <img src="https://img.shields.io/github/downloads/mushidani/XMB5/total?style=for-the-badge&label=DOWNLOADS&color=0070cc" alt="Downloads">
  </a>
  <a href="https://github.com/mushidani/XMB5/stargazers">
    <img src="https://img.shields.io/github/stars/mushidani/XMB5?style=for-the-badge&color=0070cc" alt="Stars">
  </a>
  <a href="LICENSE">
    <img src="https://img.shields.io/badge/LICENSE-GPL--3.0-0070cc?style=for-the-badge" alt="License">
  </a>
</p>

<p align="center">
  <a href="https://github.com/mushidani/XMB5/releases">Downloads</a> ·
  <a href="#installation">Installation</a> ·
  <a href="#screenshots">Screenshots</a> ·
  <a href="https://github.com/mushidani/XMB5/issues">Report an Issue</a>
</p>

<p align="center">
  <img src="docs/previews/preview-1.png" width="100%" alt="XMB5 Home Screen">
</p>

## Overview

XMB5 is a native recreation of the PlayStation 3 Cross Media Bar (XMB) for jailbroken PlayStation 5 consoles.

Designed to bring back the identity of the original XMB, XMB5 recreates its iconic layout, atmospheric wave backgrounds, navigation animations, sound effects and familiar visual style while integrating with the PS5's native Home interface.

XMB5 is more than a visual theme. It introduces a completely different way to navigate, organize and personalize your PlayStation 5 experience.

## Features

- Native XMB-style Home interface.
- Classic horizontal and vertical navigation.
- PS3-inspired startup experience.
- Animated wave backgrounds.
- Monthly wave colors with day and night variations.
- Custom categories, folders and icons.
- Custom game and application organization.
- Dynamic game backgrounds and background music.
- Classic navigation sound effects.
- PS3-inspired typography and text glow.
- PS3, PS4 and PS5 platform indicators.
- Photo, music and video browsing.
- Customizable interface and appearance.
- Classic date and animated clock display.
- Return to the original PS5 Home interface.

## Screenshots

<table>
  <tr>
    <td width="50%">
      <img src="docs/previews/preview-2.png" alt="Dynamic Game Background">
      <p align="center"><b>Dynamic Game Backgrounds</b></p>
    </td>
    <td width="50%">
      <img src="docs/previews/preview-4.png" alt="XMB Home">
      <p align="center"><b>Classic XMB Interface</b></p>
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="docs/previews/preview-3.png" alt="Folders">
      <p align="center"><b>Folders and Submenus</b></p>
    </td>
    <td width="50%">
      <img src="docs/previews/preview-5.png" alt="Custom Categories">
      <p align="center"><b>Custom Categories</b></p>
    </td>
  </tr>
</table>

## Compatibility

**Supported firmware versions:**

**4.03, 6.02, 7.00** and **9.00 to 13.60**

## Downloads

Available builds can be found on the [GitHub Releases](https://github.com/mushidani/XMB5/releases) page.

## Installation

1. Download `XMB5.elf` and the required `XMB5_Waves.zip` from the [GitHub Releases](https://github.com/mushidani/XMB5/releases) page.
2. Extract the wave archive on your PC.
3. Activate your PS5 jailbreak and connect to your console using FTP.
4. Upload the `xmbwaves` folder containing all 25 MP4 files to `/user/data/XMB5/`.
5. Make sure the files are located in `/user/data/XMB5/xmbwaves/`.
6. Load `XMB5.elf` using your preferred payload loader.
7. Return to the PS5 Home screen.

> [!IMPORTANT]
> All 25 MP4 files (24 monthly day/night waves and the startup intro) are required for XMB5 to launch.
>
> If any of these files are missing or invalid, XMB5 will display a notification and will not start.
>
> The wave pack only needs to be installed once and can be reused with future XMB5 updates unless otherwise specified.

To restore the original interface, navigate to **PS5 XMB Controls → Return to PS5 Home**.

## Development Status

XMB5 is currently in public beta.

Some features, animations and firmware-specific behavior may require further refinement. Community feedback and testing are appreciated.

If you encounter an issue, please include your firmware version, jailbreak environment, XMB5 version and relevant logs. Remove any personal information from logs before sharing them.

[Report a bug or request a feature](https://github.com/mushidani/XMB5/issues)

## Credits

**XMB5** is developed by [mushidani](https://github.com/mushidani).

Special thanks to:

| Project | Contribution |
| :--- | :--- |
| [ZhiThemes by Zhi](https://github.com/itsRealZhi/ZhiThemes) | Native PS5 theme engine |

XMB5 is a modified project based on ZhiThemes.

See [CREDITS.md](CREDITS.md) and [NOTICE](NOTICE) for full upstream and third-party attribution.

## License

XMB5 is licensed under the GNU General Public License version 3 or later, subject to the additional attribution requirements specified in NOTICE.

Third-party assets retain their respective licenses.

See [LICENSE](LICENSE) for more information.

## Disclaimer

XMB5 is an independent, unofficial homebrew project. It is not affiliated with, endorsed by or sponsored by Sony Interactive Entertainment.

Use at your own discretion.

---

<p align="center">
  If you enjoy XMB5, consider giving the repository a star.
</p>

<p align="center">
  <b>Developed by <a href="https://github.com/mushidani">mushidani</a></b>
</p>
