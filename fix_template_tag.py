
import re
import os

path = '/Users/thanandorn/Desktop/TESTMCOT/rentals/templates/rentals/public/package_detail.html'

with open(path, 'rb') as f:
    content_bytes = f.read()

# Pattern: {{ followed by newline and optional whitespace, then package.short_description
# 7b 7b 0a ...
pattern = re.compile(b'\{\{\s*\\n\s*package\.short_description', re.MULTILINE)

if pattern.search(content_bytes):
    print("Found split tag!")
    # Replace with single line
    new_content = pattern.sub(b'{{ package.short_description', content_bytes)
    
    with open(path, 'wb') as f:
        f.write(new_content)
    print("Fixed split tag.")
else:
    print("Pattern not found (maybe already fixed or different pattern).")
