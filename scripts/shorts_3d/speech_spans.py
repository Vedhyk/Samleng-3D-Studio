def align_cards(cards,words):
    """Respect provider phrases such as '100 degrees' without losing display punctuation."""
    import re
    def norm(s):
        return re.sub(r'[^\w]','',s.casefold())
    spans=[]
    cursor=0
    for card in cards:
        tokens=card.split()
        units=[]
        i=0
        while i<len(tokens):
            if not words or cursor>=len(words):
                raise ValueError(f'No boundary for {card}')
            w=words[cursor]
            target=norm(w['text'])
            j=i+1
            while j<len(tokens) and len(norm(' '.join(tokens[i:j])))<len(target):
                j+=1
            text=' '.join(tokens[i:j])
            if not target or norm(text)!=target:
                raise ValueError(f"Cannot align {text} to {w['text']}")
            units.append(dict(w,text=text))
            cursor+=1
            i=j
        spans.append(units)
    if cursor!=len(words):
        raise ValueError('Unused speech boundaries')
    return spans


def match_frame(data,keyword,default=None,stage=None,occurrence=1):
    """Legacy lookup for exact tokens in a named stage. Preserve multiword boundaries."""
    import re
    lo,hi=data['beats'][stage] if stage else (1,data['total_frames'])
    found=[w['frame'] for w in data.get('wordOnsets',[]) if lo<=w['frame']<=hi
           and keyword.casefold() in re.findall(r'\w+',w['word'].casefold())]
    if 1<=occurrence<=len(found):
        return found[occurrence-1]
    if default is None:
        raise ValueError(f'{keyword!r} not found in {stage}')
    return default
