#!/usr/bin/env python3
"""
Zelda Guide Scraper
Extracts all chapter links from main walkthrough page and scrapes each chapter into a single markdown file
"""

import requests
from bs4 import BeautifulSoup
import json
import re
from pathlib import Path
from urllib.parse import urljoin

class ZeldaScraper:
    def __init__(self, output_dir="scraped_guides"):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
    
    def extract_chapter_links(self, main_url):
        """Extract all chapter links from the main walkthrough page"""
        print(f"Extracting chapter links from: {main_url}")
        
        try:
            response = self.session.get(main_url)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Find the game title
            title_elem = soup.find('h1', class_='page-title')
            game_title = title_elem.text.strip() if title_elem else "Unknown Game"
            print(f"Game title: {game_title}")
            
            # Find the content div
            content_div = soup.find('div', class_='content page-content')
            if not content_div:
                print("Could not find content div")
                return None, []
            
            chapter_links = []
            
            # First try to find Primary Walkthrough section (for other games)
            primary_walkthrough = None
            for h2 in content_div.find_all('h2'):
                if 'Primary Walkthrough' in h2.text:
                    primary_walkthrough = h2
                    break
            
            if primary_walkthrough:
                # Handle games with Primary Walkthrough section
                print("Found Primary Walkthrough section")
                current_element = primary_walkthrough.find_next_sibling()
                
                while current_element:
                    if hasattr(current_element, 'name') and current_element.name == 'ul':
                        # Found the ul, extract all links
                        links = current_element.find_all('a')
                        for link in links:
                            href = link.get('href')
                            if href:
                                full_url = urljoin(main_url, href)
                                chapter_title = link.get_text(strip=True)
                                chapter_links.append({
                                    'url': full_url,
                                    'title': chapter_title
                                })
                        break
                    elif hasattr(current_element, 'name') and current_element.name in ['h2', 'h3']:
                        # Hit another section, stop looking
                        break
                    
                    current_element = current_element.find_next_sibling()
            
            else:
                # Handle games with direct chapter headings (like Adventure of Link)
                print("Looking for direct chapter headings")
                h2_elements = content_div.find_all('h2')
                
                for h2 in h2_elements:
                    # Check if this h2 contains a link
                    link = h2.find('a')
                    if link:
                        href = link.get('href')
                        if href:
                            full_url = urljoin(main_url, href)
                            chapter_title = link.get_text(strip=True)
                            chapter_links.append({
                                'url': full_url,
                                'title': chapter_title
                            })
                    
                    # Also check for links immediately following this h2
                    current_element = h2.find_next_sibling()
                    while current_element:
                        if hasattr(current_element, 'name') and current_element.name == 'a':
                            href = current_element.get('href')
                            if href:
                                full_url = urljoin(main_url, href)
                                chapter_title = current_element.get_text(strip=True)
                                chapter_links.append({
                                    'url': full_url,
                                    'title': chapter_title
                                })
                        elif hasattr(current_element, 'name') and current_element.name in ['h2', 'h3']:
                            # Hit another heading, stop looking
                            break
                        
                        current_element = current_element.find_next_sibling()
            
            # Third strategy: Look for ul lists within walkthrough content (for Wind Waker)
            if len(chapter_links) < 3:  # If we found fewer than 3 chapters, try the third strategy
                print("Looking for chapter links in walkthrough content")
                
                # Find all ul elements in the content
                ul_elements = content_div.find_all('ul')
                
                for ul in ul_elements:
                    # Check if this ul contains chapter links
                    links = ul.find_all('a')
                    chapter_links_found = []
                    
                    for link in links:
                        href = link.get('href')
                        if href and ('walkthrough' in href or href.startswith('/')):
                            # This looks like a chapter link
                            full_url = urljoin(main_url, href)
                            chapter_title = link.get_text(strip=True)
                            chapter_links_found.append({
                                'url': full_url,
                                'title': chapter_title
                            })
                    
                    # If we found chapter links in this ul, use them
                    if len(chapter_links_found) >= 3:  # At least 3 chapters to be sure
                        chapter_links.extend(chapter_links_found)
                        print(f"Found {len(chapter_links_found)} chapter links in walkthrough content")
                        break
            
            print(f"Found {len(chapter_links)} chapter links")
            for i, link in enumerate(chapter_links):
                print(f"  {i+1}. {link['title']} -> {link['url']}")
            
            return game_title, chapter_links
            
        except Exception as e:
            print(f"Error extracting chapter links: {e}")
            return None, []
    
    def scrape_chapter(self, url, chapter_title):
        """Scrape a single chapter"""
        print(f"Scraping chapter: {chapter_title}")
        
        try:
            response = self.session.get(url)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            chapter_data = {
                'url': url,
                'title': chapter_title,
                'sections': []
            }
            
            # Find all sections with 'c' pattern IDs
            sections = soup.find_all('section', id=lambda x: x and x.startswith('c'))
            print(f"  Found {len(sections)} sections")
            
            # Extract content for each section
            for i, section in enumerate(sections):
                section_data = self.extract_section_content(section, sections[i+1] if i+1 < len(sections) else None, soup)
                if section_data:
                    chapter_data['sections'].append(section_data)
            
            return chapter_data
            
        except Exception as e:
            print(f"Error scraping chapter {chapter_title}: {e}")
            return None
    
    def extract_section_content(self, section, next_section, soup):
        """Extract section and its content using multiple strategies"""
        section_data = {
            'id': section.get('id', ''),
            'title': '',
            'content': ''
        }
        
        # Extract title from h2 in summary div
        summary_div = section.find('div', class_='summary wt-row card')
        if summary_div:
            title_elem = summary_div.find('h2')
            if title_elem:
                section_data['title'] = title_elem.get_text(strip=True)
        
        # Try multiple extraction strategies
        content = self.extract_content_comprehensive(section, next_section, soup)
        section_data['content'] = content
        return section_data
    
    def extract_content_comprehensive(self, section, next_section, soup):
        """Try multiple extraction strategies in order of preference"""
        strategies = [
            self.extract_from_paragraphs_in_section,
            self.extract_from_cards,
            self.extract_from_paragraphs_between_sections,
            self.extract_from_section_direct,
            self.extract_from_any_text
        ]
        
        for strategy in strategies:
            try:
                content = strategy(section, next_section, soup)
                if content and len(content.strip()) > 50:  # Substantial content found
                    return content
            except Exception as e:
                continue
        
        return ""
    
    def extract_from_paragraphs_in_section(self, section, next_section, soup):
        """Extract walkthrough text from p tags within the section"""
        content_parts = []
        
        # Find all p tags in the section
        paragraphs = section.find_all('p')
        
        for p in paragraphs:
            # Skip empty paragraphs
            text = p.get_text(strip=True)
            if not text:
                continue
            
            # Skip paragraphs that are just image captions or navigation
            if any(keyword in text.lower() for keyword in ['click image', 'view full-sized', 'back to top']):
                continue
            
            # Extract text with preserved links
            extracted_text = self.extract_text_with_links(p)
            if extracted_text and len(extracted_text.strip()) > 20:  # Only substantial content
                content_parts.append(extracted_text)
        
        # If no content found in section, look for content outside the section
        if not content_parts:
            content_parts = self.extract_content_outside_section(section, next_section, soup)
        
        return '\n\n'.join(content_parts)
    
    def extract_content_outside_section(self, section, next_section, soup):
        """Extract content that's outside the section (between sections)"""
        content_parts = []
        
        # Find the content div
        content_div = soup.find('div', class_='content page-content')
        if not content_div:
            return content_parts
        
        # Find the p tag that contains the current section
        section_parent_p = section.find_parent('p')
        if not section_parent_p:
            return content_parts
        
        # Find the p tag that contains the next section
        next_section_parent_p = None
        if next_section:
            next_section_parent_p = next_section.find_parent('p')
        
        # Get all elements between the p tags
        current_element = section_parent_p
        
        while current_element:
            # Move to next sibling
            current_element = current_element.find_next_sibling()
            
            # Stop if we hit the next section's p tag or end of document
            if current_element is None:
                break
            if next_section_parent_p and current_element == next_section_parent_p:
                break
            
            # Check if this is a paragraph with walkthrough content
            if hasattr(current_element, 'name') and current_element.name == 'p':
                text = current_element.get_text(strip=True)
                if text and len(text) > 20:  # Only substantial content
                    # Skip paragraphs that are just image captions or navigation
                    if not any(keyword in text.lower() for keyword in ['click image', 'view full-sized', 'back to top']):
                        extracted_text = self.extract_text_with_links(current_element)
                        if extracted_text:
                            content_parts.append(extracted_text)
            
            # Also check for div elements that might contain walkthrough content
            elif hasattr(current_element, 'name') and current_element.name == 'div':
                # Skip summary cards and other non-content divs
                classes = current_element.get('class', [])
                if 'summary' not in classes and 'wt-row card' not in classes:
                    div_text = current_element.get_text(strip=True)
                    if div_text and len(div_text) > 50:
                        extracted_text = self.extract_text_with_links(current_element)
                        if extracted_text:
                            content_parts.append(extracted_text)
        
        return content_parts
    
    def extract_from_cards(self, section, next_section, soup):
        """Extract content from card-based structure at document level"""
        content_parts = []
        
        # Find all cards at the document level
        all_cards = soup.find_all('div', class_='wt-row card')
        
        # Find the p tag that contains the current section
        section_parent_p = section.find_parent('p')
        if not section_parent_p:
            return ""
        
        # Find the p tag that contains the next section
        next_section_parent_p = None
        if next_section:
            next_section_parent_p = next_section.find_parent('p')
        
        # Get all cards between the p tags at document level
        current_element = section_parent_p
        cards_found = 0
        
        while current_element:
            # Move to next sibling
            current_element = current_element.find_next_sibling()
            
            # Stop if we hit the next section's p tag or end of document
            if current_element is None:
                break
            if next_section_parent_p and current_element == next_section_parent_p:
                break
            
            # Check if this is a card
            if hasattr(current_element, 'name') and current_element.name == 'div':
                if 'wt-row card' in current_element.get('class', []):
                    # Skip summary cards (they have 'summary' class)
                    if 'summary' not in current_element.get('class', []):
                        cards_found += 1
                        card_text = self.extract_text_from_card(current_element)
                        if card_text:
                            content_parts.append(card_text)
        
        return '\n\n'.join(content_parts)
    
    def extract_text_from_card(self, card):
        """Extract text content from a card element"""
        text_parts = []
        
        # Look for paragraphs in the card
        paragraphs = card.find_all('p')
        for p in paragraphs:
            text = self.extract_text_with_links(p)
            if text and len(text.strip()) > 10:  # Only substantial text
                text_parts.append(text)
        
        # Also look for any other text content in the card
        card_text = card.get_text(strip=True)
        if card_text and len(card_text) > 50:
            # Clean up the text (remove excessive whitespace, etc.)
            cleaned_text = self.clean_text(card_text)
            if cleaned_text and cleaned_text not in text_parts:
                text_parts.append(cleaned_text)
        
        return '\n'.join(text_parts)
    
    def extract_from_paragraphs_between_sections(self, section, next_section, soup):
        """Extract paragraphs between sections (original method)"""
        content_div = soup.find('div', class_='content page-content')
        if not content_div:
            return ""
        
        # Find all paragraphs in the content div
        all_paragraphs = content_div.find_all('p')
        
        # Find the index of the current section
        current_section_index = -1
        for i, element in enumerate(content_div.children):
            if hasattr(element, 'name') and element.name == 'section' and element == section:
                current_section_index = i
                break
        
        if current_section_index == -1:
            return ""
        
        # Find the index of the next section
        next_section_index = -1
        if next_section:
            for i, element in enumerate(content_div.children):
                if hasattr(element, 'name') and element.name == 'section' and element == next_section:
                    next_section_index = i
                    break
        
        # Get paragraphs between current section and next section
        content_paragraphs = []
        for i, element in enumerate(content_div.children):
            if hasattr(element, 'name') and element.name == 'p':
                # Check if this paragraph is between the sections
                if current_section_index < i and (next_section_index == -1 or i < next_section_index):
                    text = element.get_text(strip=True)
                    if text and len(text) > 20:  # Only substantial content
                        extracted_text = self.extract_text_with_links(element)
                        if extracted_text:
                            content_paragraphs.append(extracted_text)
        
        return '\n\n'.join(content_paragraphs)
    
    def extract_from_section_direct(self, section, next_section, soup):
        """Extract content directly from the section"""
        content_parts = []
        
        # Find all paragraphs in the section
        paragraphs = section.find_all('p')
        for p in paragraphs:
            text = self.extract_text_with_links(p)
            if text and len(text.strip()) > 10:
                content_parts.append(text)
        
        return '\n\n'.join(content_parts)
    
    def extract_from_any_text(self, section, next_section, soup):
        """Fallback: extract any substantial text from the section"""
        all_text = section.get_text(strip=True)
        if all_text and len(all_text) > 100:
            return self.clean_text(all_text)
        return ""
    
    def extract_text_with_links(self, element):
        """Extract text content while preserving link text"""
        text_parts = []
        
        for content in element.contents:
            if hasattr(content, 'name'):
                if content.name == 'a':
                    # For links, get the text content
                    link_text = content.get_text(strip=True)
                    if link_text:
                        text_parts.append(link_text)
                elif content.name in ['img', 'div']:
                    # Skip images and divs
                    continue
                else:
                    # For other elements, get their text
                    text = content.get_text(strip=True)
                    if text:
                        text_parts.append(text)
            else:
                # For text nodes
                text = str(content).strip()
                if text:
                    text_parts.append(text)
        
        return ' '.join(text_parts)
    
    def clean_text(self, text):
        """Clean and format text"""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove HTML entities
        text = re.sub(r'&[a-zA-Z]+;', '', text)
        # Clean up special characters
        text = text.replace('&#8217;', "'")
        text = text.replace('&#8216;', "'")
        text = text.replace('&#8211;', "–")
        text = text.replace('&#8212;', "—")
        
        return text.strip()
    
    def convert_to_markdown(self, game_title, chapters_data):
        """Convert all chapters data to a single markdown file"""
        markdown_content = []
        
        # Add title
        markdown_content.append(f"# {game_title} - Complete Walkthrough\n")
        markdown_content.append("---\n\n")
        
        # Add table of contents
        markdown_content.append("## Table of Contents\n\n")
        for i, chapter in enumerate(chapters_data, 1):
            if chapter and chapter['sections']:
                markdown_content.append(f"{i}. [{chapter['title']}](#{chapter['title'].lower().replace(' ', '-')})\n")
        markdown_content.append("\n---\n\n")
        
        # Add each chapter
        for chapter in chapters_data:
            if chapter and chapter['sections']:
                # Add chapter title
                markdown_content.append(f"## {chapter['title']}\n")
                markdown_content.append(f"**Source:** {chapter['url']}\n\n")
                
                # Add sections
                for section in chapter['sections']:
                    if section['title']:
                        markdown_content.append(f"### {section['title']}\n")
                    
                    if section['content']:
                        # Clean up the content
                        content = self.clean_content(section['content'])
                        markdown_content.append(content + "\n\n")
        
        return ''.join(markdown_content)
    
    def clean_content(self, content):
        """Clean and format content for markdown"""
        # Remove excessive whitespace
        content = re.sub(r'\n\s*\n\s*\n', '\n\n', content)
        content = re.sub(r' +', ' ', content)
        
        # Clean up special characters
        content = content.replace('&#8217;', "'")
        content = content.replace('&#8216;', "'")
        content = content.replace('&#8211;', "–")
        content = content.replace('&#8212;', "—")
        
        # Remove HTML entities
        content = re.sub(r'&[a-zA-Z]+;', '', content)
        
        # Clean up multiple spaces and newlines
        content = re.sub(r'\s+', ' ', content)
        content = re.sub(r'\n\s*\n', '\n\n', content)
        
        return content.strip()
    
    def save_markdown(self, markdown_content, filename):
        """Save markdown content to file"""
        filepath = self.output_dir / filename
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(markdown_content)
        print(f"Saved: {filepath}")
    
    def scrape_complete_guide(self, main_url):
        """Scrape the complete guide from the main walkthrough page"""
        print(f"Starting comprehensive scrape of: {main_url}")
        
        # Extract chapter links
        game_title, chapter_links = self.extract_chapter_links(main_url)
        if not game_title or not chapter_links:
            print("Failed to extract chapter links")
            return False
        
        # Scrape each chapter
        chapters_data = []
        for i, link in enumerate(chapter_links, 1):
            print(f"\nScraping chapter {i}/{len(chapter_links)}: {link['title']}")
            chapter_data = self.scrape_chapter(link['url'], link['title'])
            if chapter_data:
                chapters_data.append(chapter_data)
                print(f"  Successfully scraped {len(chapter_data['sections'])} sections")
            else:
                print(f"  Failed to scrape chapter")
        
        if chapters_data:
            # Convert to markdown
            markdown_content = self.convert_to_markdown(game_title, chapters_data)
            
            # Create filename
            safe_title = re.sub(r'[^\w\s-]', '', game_title)
            safe_title = re.sub(r'[-\s]+', '-', safe_title)
            filename = f"{safe_title.lower()}-complete-walkthrough.md"
            
            # Save markdown
            self.save_markdown(markdown_content, filename)
            
            print(f"\nSuccessfully scraped complete guide!")
            print(f"Total chapters: {len(chapters_data)}")
            print(f"Total sections: {sum(len(chapter['sections']) for chapter in chapters_data)}")
            print(f"Check the scraped_guides/ directory for the generated file.")
            
            return True
        else:
            print("No chapters were successfully scraped")
            return False

def main():
    """Test the scraper with multiple walkthrough URLs"""
    scraper = ZeldaScraper()
    
    # List of walkthrough URLs to scrape
    # Add more walkthrough URLs here as needed
    walkthrough_urls = [
        "https://www.zeldadungeon.net/the-adventure-of-link-walkthrough/",
        "https://www.zeldadungeon.net/a-link-to-the-past-walkthrough/",
        "https://www.zeldadungeon.net/majoras-mask-walkthrough/",
        "https://www.zeldadungeon.net/oracle-of-seasons-walkthrough/",
        "https://www.zeldadungeon.net/oracle-of-ages-walkthrough/",
        "https://www.zeldadungeon.net/the-wind-waker-walkthrough/",
        "https://www.zeldadungeon.net/the-minish-cap-walkthrough/",
        "https://www.zeldadungeon.net/twilight-princess-walkthrough/",
        "https://www.zeldadungeon.net/phantom-hourglass-walkthrough/",
        "https://www.zeldadungeon.net/spirit-tracks-walkthrough/",
        "https://www.zeldadungeon.net/skyward-sword-walkthrough/",
        "https://www.zeldadungeon.net/a-link-between-worlds-walkthrough/",
        "https://www.zeldadungeon.net/tri-force-heroes-walkthrough/",
        "https://www.zeldadungeon.net/ocarina-of-time-walkthrough/",
        "https://www.zeldadungeon.net/links-awakening-walkthrough/",
        "https://www.zeldadungeon.net/the-legend-of-zelda-walkthrough/"
    ]
    
    print("=== Zelda Walkthrough Scraper ===\n")
    
    successful_scrapes = 0
    total_scrapes = len(walkthrough_urls)
    
    for i, url in enumerate(walkthrough_urls, 1):
        print(f"Scraping walkthrough {i}/{total_scrapes}: {url}")
        print("=" * 60)
        
        success = scraper.scrape_complete_guide(url)
        
        if success:
            successful_scrapes += 1
            print(f"✓ Successfully scraped walkthrough {i}")
        else:
            print(f"✗ Failed to scrape walkthrough {i}")
        
        print("\n")
    
    print(f"=== Scraping Complete ===")
    print(f"Successfully scraped: {successful_scrapes}/{total_scrapes} walkthroughs")
    print(f"Check the scraped_guides/ directory for generated files.")

def scrape_multiple_walkthroughs(urls):
    """Scrape multiple walkthrough URLs"""
    scraper = ZeldaScraper()
    
    print("=== Zelda Walkthrough Scraper ===\n")
    
    successful_scrapes = 0
    total_scrapes = len(urls)
    
    for i, url in enumerate(urls, 1):
        print(f"Scraping walkthrough {i}/{total_scrapes}: {url}")
        print("=" * 60)
        
        success = scraper.scrape_complete_guide(url)
        
        if success:
            successful_scrapes += 1
            print(f"✓ Successfully scraped walkthrough {i}")
        else:
            print(f"✗ Failed to scrape walkthrough {i}")
        
        print("\n")
    
    print(f"=== Scraping Complete ===")
    print(f"Successfully scraped: {successful_scrapes}/{total_scrapes} walkthroughs")
    print(f"Check the scraped_guides/ directory for generated files.")
    
    return successful_scrapes, total_scrapes

if __name__ == "__main__":
    main() 