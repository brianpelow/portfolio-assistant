# Security

This is a static page on GitHub Pages. It has no server of its own and stores nothing: no cookies, no local storage, no accounts.

Questions typed into the page are sent to a Cloudflare Worker proxy, which forwards them to a model on OpenRouter. The OpenRouter key lives only in the Worker; it is never in this repository or in the browser. Do not type anything you would not post publicly. The page also loads fonts from Google Fonts.

To report a security issue, use GitHub's private vulnerability reporting on this repository, or open an issue without exploit details and ask for a private channel.
