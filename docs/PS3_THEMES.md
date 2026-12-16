# PS3 theme assets in XMB5

Open **Settings → Theme Settings → Theme** to select **Classic** or
**PlayStation 20th Anniversary**. Classic restores the existing wave background
and icons, including the saved Colour and Day/Night choices.

The anniversary preset uses the original static wallpaper and eight main PS3
category icons. A dark overlay keeps XMB5's white labels readable on the pale
wallpaper without changing the image file. It preserves folder contents, category order, Store membership
and personal image overrides. The original theme has no Store icon, so that
column keeps its current artwork. Selection is saved as `themeId` in
`/user/data/XMB5/PS5XMB_settings.txt`.

Supply the theme assets separately at:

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

This preset does not import arbitrary P3T files in the console UI or run PS3
dynamic theme scenes. Submenu artwork, fonts and sounds retain their current
XMB5 behavior.
