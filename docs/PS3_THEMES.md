# PS3 theme assets in XMB5

Open **Settings → Theme Settings → Theme** to select **Classic**,
**PlayStation 20th Anniversary** or **Warhawk Dynamic**. Classic restores the wave background
and icons, including the saved Colour and Day/Night choices.

## Warhawk Dynamic

Warhawk uses a looping video and eight category icons. Place a silent H.264
MP4 at `/user/data/XMB5/xmbwaves/XMB5_Wave_Warhawk.mp4`. The tested format is
1920 × 1080 at 30 fps with 4:2:0 chroma and fast start. Put the eight PNGs
listed below in `/user/data/XMB5/Themes/Warhawk/assets/icons/` using the same
filenames. The saved theme ID is `warhawk`.

Our local adaptation renders two aircraft from the original meshes, textures
and keyframes. The 94-second loop slows the closest passes and cycles through
day, sunset and night on a fixed timeline. Lighting and cloud movement are
recreated. XMB5 retains its own menu sounds and leaves PS3 scene scripts unused.

A missing icon uses the usual XMB5 artwork. If the video is unavailable or
playback fails to start within 15 seconds of mounting the player, Classic
appears. Select Warhawk again to retry. The intro and capture viewer take
priority over wallpaper playback.

## PlayStation 20th Anniversary

The anniversary preset uses the original static wallpaper and eight main PS3
category icons. A dark overlay keeps XMB5's white labels readable on the pale
wallpaper without changing the image file. It preserves folder contents, category order, Store membership
and personal image overrides. The original theme has no Store icon, so that
column keeps its current artwork. Selection is saved as `themeId` in
`/user/data/XMB5/PS5XMB_settings.txt`.

Supply the Anniversary assets separately at the following paths.

```text
/user/data/XMB5/Themes/PS20th/assets/wallpaper.jpg
/user/data/XMB5/Themes/PS20th/assets/icons/icon_user.png
/user/data/XMB5/Themes/PS20th/assets/icons/icon_setting.png
/user/data/XMB5/Themes/PS20th/assets/icons/icon_photo.png
/user/data/XMB5/Themes/PS20th/assets/icons/icon_music.png
/user/data/XMB5/Themes/PS20th/assets/icons/icon_video.png
/user/data/XMB5/Themes/PS20th/assets/icons/icon_game.png
/user/data/XMB5/Themes/PS20th/assets/icons/icon_network.png
/user/data/XMB5/Themes/PS20th/assets/icons/icon_friend.png
```

XMB5 keeps Classic visible while loading these files. If an asset fails to load,
the theme menu offers a retry. The theme artwork is not distributed in this
repository. See the [offline exporter](../xmb_patch/tools/export_p3t_static.py)
for converting a compatible, already-plain P3TF file supplied locally.

Both presets use separately prepared media. The console menu has no general
P3T importer. Submenu artwork, fonts and sounds retain their XMB5 behavior.
