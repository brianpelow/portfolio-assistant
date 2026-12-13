# 0001. Model calls go through a proxy that holds the key

**Status:** Accepted

## Context

The page needs a language model, and it is served as static files from GitHub Pages. Anything in the page is public, so an API key placed there is a published key. Asking each visitor for their own key would put a credential in a stranger's browser and stop most people from trying the tool.

## Decision

Every model call goes to a Cloudflare Worker proxy. The Worker holds the OpenRouter key as a secret and forwards requests. The page contains the proxy's address and nothing else that grants access.

## Consequences

**Gained:** No credential exists in the repository or the browser, and visitors need no account.

**Accepted:** The proxy is shared, so its usage limits apply to every visitor, and an outage of the Worker or of OpenRouter takes the page's model features down with it.

**Guarded:** A test fails if the page calls anything other than the proxy, or if a credential-shaped string appears in it.
