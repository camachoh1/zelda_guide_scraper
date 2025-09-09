# Zelda Guide Scraper

A web scraper that extracts walkthrough guides from [zeldadungeon.net](https://www.zeldadungeon.net) and transforms them into markdown format for use with the ZeldaBot application.

## Overview

This scraper extracts complete walkthrough guides from zeldadungeon.net and converts them into structured markdown files. These markdown files are designed to power the ZeldaBot application.

## Technologies Used

- **Python 3.6+**
- **Requests**
- **BeautifulSoup4**

## Features

- **Batch Processing** - Can scrape multiple walkthroughs at once
- **Complete Guide Extraction** - Scrapes all chapters from walkthrough pages
- **Markdown Conversion** - Transforms HTML content into clean markdown

## Installation

1. **Clone or download this project**

```
  git clone <this repo>
```

2. **Create and activate a virtual environment:**

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
# venv\Scripts\activate
```

3. **Install dependencies:**

```bash
  pip install -r requirements.txt
```

## Quick Start

Simply run the scraper script:

```bash
python zelda_scraper.py
```

The script will automatically:

- Create a `scraped_guides/` directory
- Scrape all available Zelda walkthrough guides
- Generate complete markdown files for each game

## Output

The scraper generates markdown files in the `scraped_guides/` directory with:

- **Game title** and metadata
- **Table of contents** with chapter links
- **Complete walkthrough content** in markdown format
- **Preserved hyperlinks** and formatting
- **Source URLs** for reference

### Example Output Structure:

```
scraped_guides/
├── the-legend-of-zelda-walkthrough-complete-walkthrough.md
├── a-link-to-the-past-walkthrough-complete-walkthrough.md
├── ocarina-of-time-walkthrough-complete-walkthrough.md
└── [other-games]-walkthrough-complete-walkthrough.md
```

## Integration with ZeldaBot

The generated markdown files are designed to power the **ZeldaBot** a RAG system that transforms static walkthrough guides into interactive experiences.

## ⚠️ Educational Purpose Only

**This project was created for educational purposes only.** It demonstrates web scraping techniques, data processing, and integration with AI applications. Please respect the website's terms of service and robots.txt when using this tool.
