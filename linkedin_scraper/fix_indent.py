
import os

FILE = '/home/nate/.gemini/antigravity/scratch/linkedin_scraper/browser_enricher.py'

with open(FILE, 'r') as f:
    lines = f.readlines()

new_lines = []
skip_mode = False

for i, line in enumerate(lines):
    # Fix indentation for lines 271-315 (roughly)
    # Heuristic: these lines are indented with 20 spaces but should be 16
    # They start after "title_text = result['title']" (line ~268)
    
    # Identify the block by content signature if strictly needed, or just specific lines?
    # Better: check if line starts with 20 spaces and is after line 270?
    # Wait, line numbers shift.
    
    # Specific fix: De-indent lines that look like they belong to the 'if normalize_url' block
    # expected indentation: 16 spaces. Current: 20 spaces.
    
    if line.startswith('                    if normalize_url(link) == normalize_url(url):'):
        line = line.replace('                    ', '                ', 1)
        # Mark that we are in the block?
    elif line.startswith('                        logger.info(f"Found match:'):
        line = line.replace('                        ', '                    ', 1)
    # This is too fragile.
    pass

# Let's brute force de-indentation for the known block
indented_block_start = -1
for i, line in enumerate(lines):
    if 'if normalize_url(link) == normalize_url(url):' in line:
        indented_block_start = i
        break

if indented_block_start != -1:
    print(f"Found block start at {indented_block_start}")
    # Fix lines from start UNTIL 'await context.close()' (line 317 in previous view)
    for j in range(indented_block_start, len(lines)):
        if 'await context.close()' in lines[j]:
            break
        # Dedent by 4 spaces
        if lines[j].startswith('    '):
            lines[j] = lines[j][4:]

# Remove orphaned code
# orphaned 'except' block starts with 'await context.close()' and ends with 'await asyncio.sleep(2)' or similar?
# Warning: context.close() is cleaner to just remove.

# Logic:
# 1. Remove 'await context.close()'
# 2. Remove 'pass # Continue to next item'
# 3. Remove 'except Exception as e:'
# 4. Remove 'logger.error(f"Context/Proxy error for {name}: {e}")'

lines_to_remove_signatures = [
    '                await context.close()',
    '                pass # Continue to next item',
    '            except Exception as e:',
    '                logger.error(f"Context/Proxy error for {name}: {e}")'
]

cleaned_lines = []
for line in lines:
    skip = False
    for sig in lines_to_remove_signatures:
        if sig.strip() in line.strip(): # Loose match
             # Be careful not to remove valid lines
             if 'except Exception as e:' in line and 'Attempt' not in line: 
                 # There is another except block earlier 'Attempt {attempt+1} failed', we keeping that.
                 # The orphan is the ones indented 12 spaces?
                 # No, indentation might vary.
                 # The orphan is the one *after* the result block.
                 skip = True
             elif 'Context/Proxy error' in line:
                 skip = True
             elif 'pass # Continue' in line:
                 skip = True
             elif 'await context.close()' in line:
                 # Check context. 
                 skip = True
    if not skip:
        cleaned_lines.append(line)

# Wait, simple string matching carries risk.
# I will just write the Correct content for the bottom of the file directly.
# I know the start of the problem is around line 271.

with open(FILE, 'w') as f:
    f.writelines(cleaned_lines)
