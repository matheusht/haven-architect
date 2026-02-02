import os
import requests
import re
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import json

# Target pages identified from search index
pages = [
    {"url": "https://haven.framer.media/", "path": "index.html"},
    {"url": "https://haven.framer.media/blog", "path": "blog.html"},
    {"url": "https://haven.framer.media/properties", "path": "properties.html"},
    {"url": "https://haven.framer.media/contact", "path": "contact.html"},
    {"url": "https://haven.framer.media/privacy-policy", "path": "privacy-policy.html"},
    {"url": "https://haven.framer.media/terms-and-conditions", "path": "terms-and-conditions.html"},
    {"url": "https://haven.framer.media/404", "path": "404.html"},
    # Blog posts
    {"url": "https://haven.framer.media/blog/timeless-design-elements", "path": "blog/timeless-design-elements.html"},
    {"url": "https://haven.framer.media/blog/smart-technology-luxury", "path": "blog/smart-technology-luxury.html"},
    {"url": "https://haven.framer.media/blog/art-of-hosting-luxury", "path": "blog/art-of-hosting-luxury.html"},
    {"url": "https://haven.framer.media/blog/minimalism-luxury-design", "path": "blog/minimalism-luxury-design.html"},
    {"url": "https://haven.framer.media/blog/boutique-architecture", "path": "blog/boutique-architecture.html"},
    {"url": "https://haven.framer.media/blog/ai-automation-luxury-homes", "path": "blog/ai-automation-luxury-homes.html"},
    {"url": "https://haven.framer.media/blog/eco-luxury-materials", "path": "blog/eco-luxury-materials.html"},
    # Properties
    {"url": "https://haven.framer.media/properties/the-crestview", "path": "properties/the-crestview.html"},
    {"url": "https://haven.framer.media/properties/aurora-retreat", "path": "properties/aurora-retreat.html"},
    {"url": "https://haven.framer.media/properties/sunset-haven", "path": "properties/sunset-haven.html"},
    {"url": "https://haven.framer.media/properties/the-willowbrook", "path": "properties/the-willowbrook.html"},
]

output_dir = r"c:\Users\marci\Documents\trab\haven-architect"
public_dir = os.path.join(output_dir, "public")
assets_dir = os.path.join(public_dir, "assets")

os.makedirs(assets_dir, exist_ok=True)

session = requests.Session()
session.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"})

def download_asset(url):
    if not url or url.startswith('data:') or url.startswith('#') or url.startswith('javascript:'):
        return url
    
    # Handle protocol-relative URLs
    if url.startswith('//'):
        url = 'https:' + url
        
    parsed = urlparse(url)
    
    # Framer specific: some assets have long query strings or paths, let's keep it simple
    path_parts = parsed.path.strip('/').split('/')
    filename = path_parts[-1] if path_parts else 'asset'
    
    if not filename:
        return url
    
    # Ensure filename is unique by using a hash of the URL if needed, 
    # but for now let's just use the filename and hope for the best.
    # Actually, Framer assets often have unique IDs in filenames anyway.
    
    local_path = os.path.join(assets_dir, filename)
    
    if not os.path.exists(local_path):
        print(f"Downloading asset: {url}")
        try:
            r = session.get(url, timeout=10)
            r.raise_for_status()
            with open(local_path, 'wb') as f:
                f.write(r.content)
        except Exception as e:
            print(f"Failed to download asset {url}: {e}")
            return url
            
    return f"/assets/{filename}"

def process_html(html, base_url):
    # Strip comments
    html = re.sub(r'<!--.*?-->', '', html, flags=re.DOTALL)

    # 1. Inline Stylesheets and process their URLs
    def replace_stylesheet(match):
        groups = match.groups()
        href = next((g for g in groups if g), None)
        if not href: return match.group(0)
        abs_href = urljoin(base_url, href)
        print(f"Processing stylesheet: {abs_href}")
        try:
            r = session.get(abs_href, timeout=10)
            if r.status_code == 200:
                css_content = r.text
                def rel_to_abs_css(m):
                    u = m.group(1).strip("'\"")
                    if u.startswith('data:') or u.startswith('#'): return m.group(0)
                    abs_u = urljoin(abs_href, u)
                    local_u = download_asset(abs_u)
                    return f"url('{local_u}')"
                
                new_css = re.sub(r'url\((.+?)\)', rel_to_abs_css, css_content)
                return f"<style data-source=\"{abs_href}\">{new_css}</style>"
        except Exception as e:
            print(f"Failed to fetch {abs_href}: {e}")
        return match.group(0)

    stylesheet_pattern = re.compile(r'<link[^>]+?rel=[\'\"]stylesheet[\'\"][^>]+?href=[\'\"](.+?)[\'\"][^>]*?>|<link[^>]+?href=[\'\"](.+?)[\'\"][^>]+?rel=[\'\"]stylesheet[\'\"][^>]*?>')
    html = stylesheet_pattern.sub(replace_stylesheet, html)

    # 2. Handle images, scripts, etc.
    def replace_src(match):
        tag_start = match.group(1)
        attr = match.group(2)
        url = match.group(3)
        tag_end = match.group(4)
        
        if url.startswith('data:') or url.startswith('#') or url.startswith('javascript:'):
            return match.group(0)
            
        abs_url = urljoin(base_url, url)
        
        # If it's an internal page link, we'll handle it later
        if any(p['url'] == abs_url or p['url'] + '/' == abs_url for p in pages):
            return match.group(0)

        local_url = download_asset(abs_url)
        return f"{tag_start}{attr}=\"{local_url}\"{tag_end}"

    src_pattern = re.compile(r'(<[a-z0-9]+[^>]+?)(src|href|data-src|poster)=[\'\"](.+?)[\'\"]([^>]*?>)', re.IGNORECASE)
    html = src_pattern.sub(replace_src, html)

    # 3. Handle srcset
    def replace_srcset(match):
        tag_start = match.group(1)
        attr_name = match.group(2)
        srcset = match.group(3)
        tag_end = match.group(4)
        
        items = srcset.split(',')
        new_items = []
        for item in items:
            parts = item.strip().split()
            if parts:
                abs_u = urljoin(base_url, parts[0])
                local_u = download_asset(abs_u)
                parts[0] = local_u
                new_items.append(" ".join(parts))
        return f"{tag_start}{attr_name}=\"{', '.join(new_items)}\"{tag_end}"

    srcset_pattern = re.compile(r'(<[a-z0-9]+[^>]+?)(srcset|data-srcset)=[\'\"](.+?)[\'\"]([^>]*?>)', re.IGNORECASE)
    html = srcset_pattern.sub(replace_srcset, html)

    # 4. Handle internal links
    def replace_links(match):
        tag_start = match.group(1)
        attr = match.group(2)
        url = match.group(3)
        tag_end = match.group(4)
        
        if url.startswith('#') or url.startswith('javascript:') or url.startswith('mailto:') or url.startswith('tel:'):
            return match.group(0)
            
        abs_url = urljoin(base_url, url).rstrip('/')
        
        for p in pages:
            if p['url'].rstrip('/') == abs_url:
                # Map to local .html file
                new_url = "/" + p['path']
                if new_url == "/index.html": new_url = "/"
                return f"{tag_start}{attr}=\"{new_url}\"{tag_end}"
        
        return match.group(0)

    link_pattern = re.compile(r'(<a[^>]+?)(href)=[\'\"](.+?)[\'\"]([^>]*?>)', re.IGNORECASE)
    html = link_pattern.sub(replace_links, html)

    # 5. Handle CSS url() in style tags
    def replace_style_urls(match):
        style_start = match.group(1)
        style_content = match.group(2)
        def rel_to_abs_inline(m):
            u = m.group(1).strip("'\"")
            if u.startswith('data:') or u.startswith('#'): return m.group(0)
            abs_u = urljoin(base_url, u)
            local_u = download_asset(abs_u)
            return f"url('{local_u}')"
        new_content = re.sub(r'url\((.+?)\)', rel_to_abs_inline, style_content)
        return f"{style_start}>{new_content}</style>"

    style_tag_pattern = re.compile(r'(<style[^>]*?)(?:>)(.*?)(?:</style>)', re.DOTALL | re.IGNORECASE)
    html = style_tag_pattern.sub(replace_style_urls, html)

    return html

for page in pages:
    print(f"Scraping {page['url']}...")
    try:
        r = session.get(page['url'], timeout=15)
        r.raise_for_status()
        html = r.text
        
        processed_html = process_html(html, page['url'])
        
        full_output_path = os.path.join(output_dir, page['path'])
        os.makedirs(os.path.dirname(full_output_path), exist_ok=True)
        
        with open(full_output_path, 'w', encoding='utf-8') as f:
            f.write(processed_html)
            
    except Exception as e:
        print(f"Failed to scrape {page['url']}: {e}")

print("Done!")
