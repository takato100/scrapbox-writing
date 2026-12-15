# split an article page into head / body / foot. body is what gets reformatted.
import re
FOOT = ('この旅の', '同じテーマの', '投稿順の')
def split(lines):
    i = 1
    while i < len(lines) and lines[i] != '': i += 1
    j = len(lines)
    while j > i and (lines[j-1].startswith(FOOT) or lines[j-1] == ''): j -= 1
    return lines[:i+1], lines[i+1:j], lines[j:]
