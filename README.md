# AI in the Wild

**AI that shipped. Not AI that got announced.**

Every Monday I take apart one AI system a real team put into production - what they built, and the
revenue, cost or hours it actually moved. No tool of the week, no panic-learning, no "you are already
behind". Patterns you can run in your own org.

**The wall:** https://phoebefu6.github.io/ai-in-the-wild-with-phoebe/
**The series:** [LinkedIn](https://www.linkedin.com/in/phoebe-fu-50168895/) - new card every Monday.

---

## What earns a card

A deployment in production with a number attached - revenue, cost, hours, error rate - and a source
I can point you at:

1. the company's own announcement, engineering blog or filing
2. the cloud/platform vendor's customer story (AWS, Databricks, Snowflake, Google Cloud)
3. a paper, where the claim is a research result
4. tier-1 press with a named reporter

Never an aggregator, a listicle or someone's repost. If a number cannot be traced, it does not go on
the card. If no public metric exists at all, the card says that out loud instead of inventing one.

## What is in here

| Path | What it holds |
|---|---|
| `index.html` | The wall - every card, searchable, filterable by industry |
| `assets/cards/` | Master system cards, 2912x2160 PNG (what gets uploaded to LinkedIn) |
| `assets/views/`, `assets/thumbs/` | Web-sized derivatives the site actually loads |
| `assets/posts.json` | The archive as data - caption, first comment, metric, industry, source |
| `scripts/build_data.py` | The one reader: parses the series markdown into `posts.json` |
| `scripts/optimize_images.py` | Regenerates the web-sized card derivatives |
| `_design/` | The five design directions this site was chosen from |

## Rebuilding after a new post

The site has no separate copy of the content. It is generated from the markdown the posts ship from:

```bash
python3 scripts/build_data.py       # markdown -> assets/posts.json + posts-data.js
python3 scripts/optimize_images.py  # new card PNG -> thumb + view
```

Then commit. GitHub Pages serves the repo root; there is no build step and no dependencies beyond
Pillow for the image pass.

Drafts for a future Monday stay off the site automatically - `build_data.py` only publishes entries
whose date has arrived.

## Using the cards

The cards are mine, published so you can read them, share them and argue with them. Screenshot them
into a deck if they help you make a case internally - a credit and a link back is all I ask.

---

Built by [Phoebe Fu](https://www.linkedin.com/in/phoebe-fu-50168895/) - data and AI leadership.
