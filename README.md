# Full stack marketing: free skills by ScouTrail

[עברית](README.he.md)

Free skills for AI agents that help you check how your website does in search engines and AI answers (SEO and GEO). Made by Rotem Sade at [ScouTrail](https://scoutrail.app).

| # | Skill | What you get | Status |
|---|---|---|---|
| 1 | [SEO & GEO, part 1: Site checker](skills/seo-geo-1-site-checker/) | Issues on your site, keyword candidates and the 3 first fixes | Draft |
| 2 | Presence check | Who shows up when buyers ask search and AI engines | Planned |
| 3 | Competitor research | What your competitors cover that you do not | Planned |
| 4 | Content drafts | Page drafts that you approve before anything is used | Planned |

Each skill does one job, and you can use any of them on its own.

## What you can ask

```
Check my site https://example.com. My buyers search in English, in the US.
```

```
What should I fix first on https://example.com?
```

```
Run the site check again and tell me what changed since last month.
```

## What a result looks like

A made-up example for an imaginary site, shortened:

> **Site check: example.com**
>
> **In short:** pages load and can be indexed. Biggest problem: the pricing page has no description and its main text appears only with JavaScript. Biggest opportunity: no page answers how the product compares.
>
> **3 first fixes**
> 1. Make the pricing text readable without JavaScript. *Found: 12 words in the raw HTML. Effort: medium.*
> 2. Write a title and description for the pricing page. *Found: no description. Effort: small.*
> 3. Add a comparison page. *Found: none in the sitemap. Effort: medium.*
>
> **Keywords:** each one marked with its source. Search numbers appear only if they come from your own data.
>
> **Since the last run:** first run, nothing to compare.

## How we treat your data

- The skills run inside your own AI agent, with your own accounts.
- They collect nothing for us. No sign-up, no email, no tracking in the code.
- They only read. They never change your site or your accounts.
- The link to ScouTrail at the end of a result carries a `utm_` tag, so we can see that a visit came from this repo.

Your AI provider processes what you give it under its own terms.

## Install

In Claude Code, run these one at a time:

```
/plugin marketplace add saderotem/full-stack-marketing
```

```
/plugin install full-stack-marketing@full-stack-marketing
```

Then ask your agent: `Check my site https://example.com`

**Other agents:** copy a skill folder from `skills/` into your agent's skills folder.

## Something did not work?

[Open an issue](https://github.com/saderotem/full-stack-marketing/issues) and say what you asked and what happened. Issues are public, so leave out private data.

## No promises

These checks help you find problems. They do not promise rankings, traffic or mentions in AI answers.

## Want us to do it for you?

[ScouTrail can do these fixes for you. Book a 15-minute call.](https://scoutrail.app/?utm_source=github&utm_medium=skill&utm_campaign=repo-readme)

## Licence

[MIT](LICENSE). The ScouTrail name and the Scout butterfly artwork are ScouTrail's brand and are not covered by this licence.
