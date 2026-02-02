
path = '/Users/thanandorn/Desktop/TESTMCOT/rentals/templates/rentals/public/packages.html'

with open(path, 'r') as f:
    content = f.read()

# The specific broken string
broken = '฿{{ package.price|floatformat:0|intcomma\n                                    }}'
fixed = '฿{{ package.price|floatformat:0|intcomma }}'

if broken in content:
    new_content = content.replace(broken, fixed)
    with open(path, 'w') as f:
        f.write(new_content)
    print("Fixed!")
else:
    print("Could not find the broken string.")
    # Debug: print around the area
    start_marker = 'ราคาเหมาต่อวัน'
    idx = content.find(start_marker)
    if idx != -1:
        print("Context around 'ราคาเหมาต่อวัน':")
        print(repr(content[idx:idx+300]))
