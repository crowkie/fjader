"""The logo's colours as GTK colour names: mint and sky, on the dark blue of the feather."""

# text, page, bar, card, menu, line, faded, accent, on_accent, link
DARK = dict(text="#edf4ff", page="#0e1b37", field="#0a152c", bar="#0e1b37", card="#152649", menu="#1a2f59",
            line="#2f4d80", faded="#8294b5", accent="#7cf0d8", on_accent="#0f3177", link="#8fc6ff",
            select="#24508f", danger="#ffb3ad", warning="#ffd88a", success="#7cf0d8")
LIGHT = dict(text="#0f2350", page="#edf4ff", field="#ffffff", bar="#e2eefd", card="#ffffff", menu="#ffffff",
             line="#b4c9e8", faded="#64769a", accent="#1c56b8", on_accent="#ffffff", link="#1a4fae",
             select="#c3dcfb", danger="#b3261e", warning="#7a5200", success="#0b6a5a")

ADWAITA = {
    "text": "window_fg_color view_fg_color headerbar_fg_color card_fg_color dialog_fg_color popover_fg_color "
            "sidebar_fg_color secondary_sidebar_fg_color thumbnail_fg_color",
    "page": "window_bg_color dialog_bg_color",
    "field": "view_bg_color",
    "bar": "headerbar_bg_color headerbar_backdrop_color sidebar_bg_color sidebar_backdrop_color "
           "secondary_sidebar_bg_color secondary_sidebar_backdrop_color",
    "card": "card_bg_color thumbnail_bg_color",
    "menu": "popover_bg_color",
    "accent": "accent_bg_color",
    "on_accent": "accent_fg_color",
    "link": "accent_color",
}
# KDE's GTK themes, such as Breeze and Darkly, paint with names of their own.
KDE = {
    "text": "theme_fg_color theme_text_color theme_button_foreground_normal theme_button_foreground_active_backdrop "
            "theme_button_foreground_backdrop theme_header_foreground theme_header_foreground_backdrop "
            "theme_titlebar_foreground theme_titlebar_foreground_backdrop theme_unfocused_fg_color "
            "theme_unfocused_text_color theme_unfocused_selected_fg_color tooltip_text theme_selected_fg_color "
            "theme_button_foreground_active",
    "page": "theme_bg_color theme_unfocused_bg_color insensitive_bg_color insensitive_unfocused_bg_color",
    "field": "theme_base_color theme_unfocused_base_color theme_unfocused_view_bg_color content_view_bg "
             "insensitive_base_color",
    "bar": "theme_header_background theme_header_background_backdrop theme_header_background_light "
           "theme_titlebar_background theme_titlebar_background_backdrop theme_titlebar_background_light",
    "card": "theme_button_background_normal theme_button_background_backdrop theme_button_background_insensitive "
            "theme_button_background_backdrop_insensitive",
    "menu": "tooltip_background",
    "line": "borders unfocused_borders insensitive_borders unfocused_insensitive_borders tooltip_border",
    "faded": "insensitive_fg_color insensitive_unfocused_fg_color insensitive_base_fg_color "
             "theme_button_foreground_insensitive theme_button_foreground_backdrop_insensitive "
             "theme_unfocused_view_text_color",
    "accent": "theme_button_decoration_focus theme_button_decoration_focus_backdrop theme_button_decoration_hover "
              "theme_button_decoration_hover_backdrop",
    "select": "theme_selected_bg_color theme_hovering_selected_bg_color theme_unfocused_selected_bg_color "
              "theme_unfocused_selected_bg_color_alt theme_view_active_decoration_color "
              "theme_view_hover_decoration_color",
    "link": "link_color link_visited_color",
    "danger": "error_color error_color_backdrop",
    "warning": "warning_color warning_color_backdrop",
    "success": "success_color success_color_backdrop",
}


def css(dark):
    colours = DARK if dark else LIGHT
    names = [(name, role) for role, text in ADWAITA.items() for name in text.split()]
    names += [(name + "_breeze", role) for role, text in KDE.items() for name in text.split()]
    return "".join(f"@define-color {name} {colours[role]};\n" for name, role in names)
