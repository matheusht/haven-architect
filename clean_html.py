import os
import re

def clean_file(file_path):
    if not os.path.exists(file_path):
        return
    print(f"Cleaning {file_path}...")
    with open(file_path, 'rb') as f:
        content = f.read()
    
    # Remove null bytes and other common control characters
    # Keeping \n (0x0a), \r (0x0d), \t (0x09)
    clean_content = bytearray()
    for b in content:
        if b >= 32 or b in [9, 10, 13]:
            clean_content.append(b)
    
    with open(file_path, 'wb') as f:
        f.write(clean_content)

files_to_clean = [
    'index.html', 'blog.html', 'properties.html', 'contact.html', 
    'privacy-policy.html', 'terms-and-conditions.html', '404.html'
]

# Also check subdirectories
for root, dirs, files in os.walk('.'):
    for file in files:
        if file.endswith('.html'):
            clean_file(os.path.join(root, file))

print("Cleanup complete!")
