# Olds College brand assets used by OCED

Source: www.oldscollege.ca (public site header/footer images and stylesheet, 2026-10-26). Replace with the official
brand files from Olds College Marketing when available (vector logo, brand guide).

Logos
- oc_logo_horizontal.png           500 x 125, RGB, white background   -> light sidebar / header
- oc_logo_horizontal_reversed.png  1967 x 495, RGBA, white wordmark   -> dark backgrounds
- oc_logo_shield.png               320 x 244, RGBA, shield + wordmark  -> collapsed sidebar; the tab icon when the globe is missing

Palette (dominant colours of the logo, confirmed in the site stylesheet)
- Navy blue    #00358E  primary (wordmark)         -> primaryColor, headings, primary buttons
- Light blue   #009CDE  (shield)                   -> links, accents, selected states, kept readings on the maps
- Navy blue    #00358E                             -> also success (the theme's greenColor)
- The shield's greens (#00B373, #006747) are not used: the Olds College blues only, never green
  (the one exception is in OCED's own logo, below)
- Orange       #F5A623  (hexagon, approximate)     -> warnings / removed-point highlight
- Site greys   #2F292B text, #F8F5F5 background, #DFD4D5 borders

OCED's own logo (0.4.10): a small farm planet turning slowly, made by app/logo/make_logo.py from synthetic maps
- app/logo/icon/oced_32.png               the browser tab's icon (favicon); app/oced.ico the desktop icon
- app/static/globe_turn.webp, globe_spin.webp  the splash and the starting page; the waiting icons
- app/static/globe_still.svg              the still pose, for reduced motion
- Colours: the Olds College blues (#00358E, #009CDE) for the background, the glow and the trial plots, warm neutrals
  for the land. The yield map the combine leaves is red to green (#D7301F to #1A9850), as yield maps are drawn: the
  only green, and only inside the globe

Typography on the site: Open Sans (body), Julius Sans One (display). The app uses the system sans-serif (theme
font = "sans-serif": no external font or CDN, so it runs offline on a field laptop).

Where the palette lives in the code: app/brand.py (NAME, VERSION, the hex constants, the logo paths, page_icon(),
inject() with the page's small CSS, map_colors for pydeck), .streamlit/config.toml (the Streamlit theme),
engine/clean/yield_clean.py (figure colours of the engine: navy lines, kept readings still in the shield's green there,
orange removed, light-blue field outline, RdYlGn yield ramp) and engine/report/clean_report.py (navy headings and
table headers, #EEF4FB zebra rows, #C9D8EC rules, the horizontal logo in the masthead, the brand in the footer).
Text in light blue or orange on white fails WCAG AA (3.1:1, 2.0:1): use the *_TEXT shades of app/brand.py (#0077B6,
#9A5B00) when a word must carry the colour.
