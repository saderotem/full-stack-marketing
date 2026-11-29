# SEO & GEO, part 1: Site checker

A free skill that reads your website and tells you what to fix first for search engines and AI answer engines.

## What you get

- A list of issues, each with the page it was found on.
- Keyword candidates. With your own Search Console or Ubersuggest data, real search numbers too.
- The 3 first fixes.
- A saved report, so next month's run can show what changed.
- The same report as a designed web page (right to left for Hebrew), ending with a short note about who made the skill.

## What you need

- An AI agent that can run skills and open web pages (for example Claude Code).
- Python 3 for the check script. Without it the agent checks the pages by hand, on fewer pages.
- No paid tool. Search Console (free) and Ubersuggest are optional: [how to connect](references/connect-data.md).

## Use

```
Check my site https://example.com
```

Say which country and language your buyers search in. The result is better when you do.

## What it does on your site

It only reads public pages: the homepage, `robots.txt`, `sitemap.xml`, `llms.txt` and up to 25 more pages, one at a time. It follows your `robots.txt`. It does not log in, submit forms or change anything. Run it on sites you own or are allowed to check.

You can also run the script alone:

```bash
python3 scripts/check_site.py https://example.com
```

## Limits

- A sample of pages, not a full crawl.
- The script does not run JavaScript. Pages built in the browser need the agent to open them.
- No speed score unless you add one from [PageSpeed Insights](https://pagespeed.web.dev).
- No promise of rankings, traffic or AI citations.

## Want us to do it for you?

[ScouTrail can do these fixes for you. Book a 15-minute call.](https://scoutrail.app/?utm_source=github&utm_medium=skill&utm_campaign=site-checker)
