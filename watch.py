"""alpTalks live alerts: checks news + UK trends every 5 min, pushes NEW big stories to your phone (ntfy app).
Run:  pythonw watch.py        (loops forever)      python watch.py --once   (one check)   --test (send test push)"""
import urllib.request, urllib.parse, json, time, datetime, re, html, sys, os
import xml.etree.ElementTree as ET
os.chdir(os.path.dirname(os.path.abspath(__file__)))
TOPIC = os.environ.get('NTFY_TOPIC') or open('ntfy_topic.txt').read().strip()
UA = {'User-Agent': 'Mozilla/5.0 (alptalks-watch)'}
SKIP = re.compile(r'\b(child|children|baby|abuse|rape|raped|sexual|murder|murdered|killed|dies|died|dead|death|terror|terrorist|behead|suicide|stabbed|paedophile|funeral|killing|threat|evacuation|shoots|shot|shooting|war|military|missile|bomb|syria|gaza|ukraine|russia|israel|trump|election|court|jailed|misconduct)\b', re.I)
LOCAL = re.compile(r'edgware|burnt oak|colindale|hendon|barnet|mill hill|stanmore|kingsbury|brent cross|northern line', re.I)
HOT = re.compile(r"\b(school|schools|teacher|exam|exams|gcse|a-level|a level|ofsted|uni|university|student|students|teen|teens|teenager|young people|gen z|under-16|under 16|16-year-old|youth|curfew|phone ban|smartphone|social media ban|snapchat|tiktok|instagram|whatsapp|free|deal|discount|cheaper|cheapest|price|prices|cost|costs|bills|energy bill|rent|renting|wage|minimum wage|pay rise|living wage|jobs|first job|part-time|apprentice|apprenticeship|savings|money|tax|council tax|fine|fines|new law|law change|rule|rules|banned|ban|record|first ever|world record|opens|opening|closes|closing|shut|shutting|mcdonald|greggs|kfc|nando|chicken shop|primark|jd sports|nike|trainers|aldi|lidl|tesco|sainsbury|costa|starbucks|vape|vaping|energy drink|sleep|mental health|gym|fitness|drake|central cee|dave|aj tracey|stormzy|skepta|little simz|rapper|nemzzz|love island|strictly|bake off|netflix|marvel|celebrity|influencer|ksi|sidemen|speed|ishowspeed|chicken shop date|viral|banksy|arsenal|chelsea|tottenham|spurs|man utd|man city|liverpool|premier league|world cup|tfl|tube|bus|buses|oyster|zip oyster|ulez|strike|strikes|train|trains|snow|weather|storm|heatwave|christmas|new year|winter wonderland|fireworks|hyde park|oxford street|ai|chatgpt|iphone|apple|scam|scams|fraud|hack|data)\b", re.I)
FEEDS = [('BBC', 'https://feeds.bbci.co.uk/news/rss.xml', 3), ('SKY', 'https://feeds.skynews.com/feeds/rss/home.xml', 3),
         ('NEWSBEAT', 'https://feeds.bbci.co.uk/news/newsbeat/rss.xml', 0), ('CELEB', 'https://feeds.bbci.co.uk/news/entertainment_and_arts/rss.xml', 3),
         ('SCHOOL', 'https://feeds.bbci.co.uk/news/education/rss.xml', 0),
         ('FUNNY', 'https://www.thepoke.com/feed/', 0), ('FUNNY', 'https://metro.co.uk/news/weird/feed/', 0), ('FUNNY', 'https://feeds.skynews.com/feeds/rss/strange.xml', 0),
         ('MONEY', 'https://feeds.bbci.co.uk/news/business/rss.xml', 0), ('HEALTH', 'https://feeds.bbci.co.uk/news/health/rss.xml', 0), ('SKY ENT', 'https://feeds.skynews.com/feeds/rss/entertainment.xml', 0), ('FOOTBALL', 'https://feeds.bbci.co.uk/sport/football/rss.xml', 2),
         ('LONDON', 'https://feeds.bbci.co.uk/news/england/london/rss.xml', 4), ('LOCAL', 'https://www.times-series.co.uk/news/rss/', 10)]
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=20).read()
def items(u, n):
    out = []
    for it in ET.fromstring(get(u)).iter('item'):
        out.append((re.sub(r'<[^>]+>', '', html.unescape(it.findtext('title') or '')).strip(), it.findtext('link') or ''))
        if len(out) >= n: break
    return out
def trends():
    ns = {'ht': 'https://trends.google.com/trending/rss'}
    out = []
    for it in ET.fromstring(get('https://trends.google.com/trending/rss?geo=GB')).iter('item'):
        t = int(re.sub(r'\D', '', it.findtext('ht:approx_traffic', '0', ns)) or 0)
        news = it.find('ht:news_item', ns)
        head = news.findtext('ht:news_item_title', '', ns) if news is not None else ''
        url = news.findtext('ht:news_item_url', '', ns) if news is not None else ''
        out.append((it.findtext('title'), t, html.unescape(head), url))
    return out
def candidates():
    c = []
    for name, u, top in FEEDS:
        try:
            for i, (t, l) in enumerate(items(u, 15)):
                local = bool(LOCAL.search(t)); hot = bool(HOT.search(t))
                if name == 'LOCAL' and not local: continue
                if local or (hot and i < 10) or (name == 'FUNNY' and i < 4):
                    if name == 'FOOTBALL' and i > 3: continue
                    c.append((t, l, name + (' LOCAL' if local else '')))
        except Exception as e: print('feed fail', name, e)
    try:
        for kw, traffic, head, url in trends():
            if traffic >= 2000 and HOT.search(kw + ' ' + head):
                c.append((f"{kw} — {head}" if head else kw, url, f'TRENDING UK {traffic:,}+ searches'))
    except Exception as e: print('trends fail', e)
    return [x for x in c if not SKIP.search(x[0])]
def push(title, body, url=''):
    h = {'Title': title.encode('ascii', 'ignore').decode()[:200] or 'New topic', 'Tags': 'rotating_light,movie_camera', 'Priority': '4'}
    if url: h['Click'] = url
    urllib.request.urlopen(urllib.request.Request('https://ntfy.sh/' + TOPIC, data=body.encode('utf8'), headers=h), timeout=20)
WHYS = [('free|deal|discount|cheaper|cheapest|price|prices|cost|costs|bills|rent|wage|pay rise|savings|money|tax|fine|fines|aldi|lidl|tesco', 'your money'),
 ('new law|law change|rule|rules|banned|ban', 'new rule that affects you'),
 ('scam|scams|fraud|hack|data', 'protect yourself (scams)'),
 ('snow|weather|storm|heatwave', 'weather this week'),
 ('christmas|new year|winter wonderland|fireworks|hyde park|oxford street', 'going out in London'),
 ('sleep|mental health|gym|fitness|vape|vaping|energy drink', 'health stuff people care about'),('school|schools|teacher|exam|gcse|a-level|a level|ofsted|uni|university|student', 'affects school / exams'),
 ('phone ban|smartphone|social media ban|snapchat|tiktok|instagram|youtube|under-16|under 16|meta', 'your phone & apps'),
 ('ksi|sidemen|speed|ishowspeed|kai cenat|mrbeast|influencer|chicken shop', 'creators everyone watches'),
 ('drake|central cee|dave|aj tracey|stormzy|skepta|drill|rapper|nemzzz|music', 'music'),
 ('arsenal|chelsea|tottenham|spurs|man utd|man city|liverpool|premier league|ronaldo|messi|world cup|newcastle', 'football'),
 ('minimum wage|first job|part-time|jobs|rent|prices|vape|primark|nike|jordan|trainers|mcdonald|greggs|kfc|nando', 'your money / stuff you buy'),
 ('tfl|tube|bus|strike|ulez|oyster|snow', 'getting around London'),
 ('netflix|marvel|love island|spider-man|stranger things|banksy|celebrity|avengers', 'what everyone is watching')]
def reason(t, src):
    if 'LOCAL' in src: return 'happening near you (NW London)'
    if src.startswith('FUNNY'): return 'funny / weird, people will share it 😂'
    if 'TRENDING' in src: return 'blowing up on Google UK right now ' + src.split('UK ')[-1]
    for k, w in WHYS:
        if re.search(r'\b(' + k + r')\b', t, re.I): return w
    return 'trending with young people'
def script(t, why):
    why = reason(t, why)
    if why.startswith('funny'):
        return (f"WHY: {why}\n\n🎬 FILM NOW (laughing is fine, keep it real)\n"
                f"1) Hook: \"Nah, this is the funniest thing I've seen all week 😭\"\n"
                f"2) Tell the story in your own words: {t.rstrip('.')}.\n"
                f"3) React: \"Imagine this happened in Edgware... man would be finished.\"\n"
                f"4) End: \"Tag someone who would do this 💀\"\n\n"
                f"#edgware #london #fyp #funny #uk")
    tag = re.sub(r'[^a-z0-9]', '', (re.findall(r"[A-Za-z0-9']+", t) or ['news'])[0].lower())
    return (f"WHY TEENS CARE: {why}\n\n🎬 FILM NOW (eye level, outside, good light)\n"
            f"1) Hook (first 2 sec): \"Nah, did you lot see this? {t.rstrip('.')}.\"\n"
            f"2) Say what it means for US (school / money / phones / going out).\n"
            f"3) Your take, pick a side: \"Honestly that's madness because...\"\n"
            f"4) End: \"London, is this fair or nah? Comments.\"\n\n"
            f"On-screen text: \"{t.lower()[:45]}... 💀\"\n#edgware #london #fyp #{tag} #genz")
def words(t): return set(w for w in re.findall(r"[a-z0-9]+", t.lower()) if len(w) > 3)
def similar(a, b):
    A, B = words(a), words(b)
    return bool(A and B) and (len(A & B) >= 3 or len(A & B) / min(len(A), len(B)) >= 0.5)
def score(t, why, n_sources):
    sc = n_sources * 3
    if 'LOCAL' in why: sc += 6
    if why.startswith('FUNNY'): sc += 4
    if 'TRENDING' in why: sc += 4 + int(re.sub(r'\D', '', why) or 0) // 20000
    if re.search(r'\b(school|gcse|exam|under-16|under 16|social media ban|phone ban|tiktok|snapchat|free|price|prices|rent|new law|ban|minimum wage|pay rise|scam|tfl|oyster|snow|christmas)\b', t, re.I): sc += 3
    if re.search(r'\b(gta|fortnite|roblox|minecraft|playstation|ps5|xbox|nintendo|gaming|game awards|esports|call of duty)\b', t, re.I): sc -= 99
    return sc
def check(state, alert=True):
    now = datetime.datetime.now()
    cands = candidates()
    # merge the same story from several outlets (more outlets = bigger story)
    groups = []
    for t, l, why in cands:
        for g in groups:
            if similar(t, g[0]): g[3] += 1; break
        else: groups.append([t, l, why, 1])
    new = []
    for t, l, why, n in groups:
        k = re.sub(r'\W', '', t.lower())[:80]
        if k in state['seen'] or any(similar(t, x) for x in state.get('recent', [])): continue
        new.append((score(t, why, n), t, l, why, k))
    new.sort(reverse=True)
    quiet = now.hour < 8
    if not alert:
        for _, t, l, why, k in new: state['seen'][k] = now.isoformat()
    elif not quiet:   # at night: don't mark anything seen, so the best stories still go out at 8am
        today = now.strftime('%Y-%m-%d'); state['sent'] = {d: n for d, n in state.get('sent', {}).items() if d == today}
        sent_now = 0
        for sc, t, l, why, k in new:
            state['seen'][k] = now.isoformat()
            if sc < 3 or sent_now >= 2 or state['sent'].get(today, 0) >= 12: continue
            if time.time() - state.get('last', 0) < 15 * 60 and sc < 9: continue
            push(t, script(t, why), l); state['last'] = time.time(); sent_now += 1
            state['sent'][today] = state['sent'].get(today, 0) + 1
            state['recent'] = (state.get('recent', []) + [t])[-60:]
            open('alerts.log', 'a', encoding='utf8').write(f"{now:%Y-%m-%d %H:%M} | score {sc} | {why} | {t}\n")
            print('PUSHED', sc, t)
    if len(state['seen']) > 3000: state['seen'] = dict(list(state['seen'].items())[-1500:])
    json.dump(state, open('state.json', 'w'))
if __name__ == '__main__':
    st = json.load(open('state.json')) if os.path.exists('state.json') else {'seen': {}}
    if '--test' in sys.argv:
        push('alpTalks alerts are ON', script('TEST: this is how your alerts will look', 'TEST ALERT')); print('test sent'); sys.exit()
    first = not st['seen']
    check(st, alert=not first)
    if first: print('seeded', len(st['seen']), 'stories (no alerts on first run)')
    while '--once' not in sys.argv:
        time.sleep(300)
        try: check(st)
        except Exception as e: print('err', e)
