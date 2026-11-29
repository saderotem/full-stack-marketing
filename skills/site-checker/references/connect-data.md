# Connect your own search data (optional)

The site checker works without this. Connecting data adds real search numbers. Use your own accounts only, and never paste passwords or API keys into the chat.

## Google Search Console (free)

Shows the searches your site already appears for.

**If you do not have it yet**

1. Go to https://search.google.com/search-console and sign in.
2. Add your site as a property and verify that you own it.
3. Data starts building up from there. A new property may show little for a while.

**Give the data to the agent: export a file (simplest)**

1. Open your property, then **Performance** → **Search results**.
2. Choose the last 3 months. Turn on Clicks, Impressions, CTR and Position.
3. Click **Export** and choose CSV. You get a zip with the queries, pages and more.
4. Unzip it and tell the agent where the folder is.

The export is limited to 1,000 rows per table, which is enough for this check.

**Live connection (advanced)**

There are community connectors (MCP servers) for Search Console. We have not found one published by Google, and we do not recommend a specific one. If you use one, check who publishes it and give it read-only access.

## Ubersuggest (optional, your own account)

Adds search volume, keyword ideas and competitor pages. Your plan's limits apply.

1. In Claude, open **Settings** → **Connectors** and search for **Ubersuggest**, or add a custom connector with the address `https://ubersuggest-mcp.neilpatelapi.com/mcp`.
2. Sign in with your own Ubersuggest account.
3. In Claude Code, the same server can be added with:

```bash
claude mcp add --transport http ubersuggest https://ubersuggest-mcp.neilpatelapi.com/mcp
```

Current setup instructions from the vendor: https://app.neilpatel.com/en/mcp

You can also export a report from Ubersuggest as a file and give that to the agent.

ScouTrail is not connected to Google or to Ubersuggest.
