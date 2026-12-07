# Frame artwork import

Open `https://frame-art.__HOMELAB_SITE_TAILNET_DOMAIN_2__` on a tailnet device and drag JPEG or PNG files into the page. Folders can be uploaded too. The upload volume holds the original files; the Frame art sync CronJob checks it every 15 minutes and uploads new or changed images through the Docent service.

Browse and manage the Frame gallery at `https://docent.__HOMELAB_SITE_TAILNET_DOMAIN_2__`. Both sites are published only through Tailscale; LAN and Funnel routes are disabled.

Sync is additive. Removing a file from the import page does not remove its uploaded copy from the Frame. If a file changes, the new version is uploaded as another Frame item. The CronJob skips unchanged files and will retry after the Frame has authorized Docent's remote connection.

The 44 curated artworks from the local wallpapers repository have been added to Docent's Frame artwork inventory. The source files remain in `frame-art-curated/` in the local wallpapers repository and are not copied into this Git repository. Drop additional JPEG or PNG files into the import page to add them to the gallery.
