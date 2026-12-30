"""Editorial rules applied both to incoming items and the published archive."""
import re
from urllib.parse import urlparse
import macro

POLITICS = re.compile(
    r"\b(?:geo[- ]?politic\w*|politic\w*|elections?|electoral|elected|voters?|referendums?|"
    r"presidential|president|prime minister|senators?|congress(?:ional)?|parliament\w*|"
    r"government|diploma(?:t\w*|cy)|sanctions?|tariffs?|republicans?|democrat(?:s|ic party)|"
    r"foreign policy|white house|united nations|NATO|international relations|legislation|"
    r"trump|biden|putin|zelensky\w*|xi jinping|gaza|kremlin|ukraine|taiwan strait|"
    r"military|invasion|ceasefire|civil unrest|trade war|civil war|war footage|war zones?|"
    r"ballot|coup d.etat|current affairs|breaking news|protests?|activism|"
    r"armed forces|armed conflict|conflicts?|warfare|cold war|world wars?|"
    r"missiles?|nuclear weapons?|airstrikes?|bombings?|terroris\w*|rebel forces|"
    r"counterterrorism|insurgency|blockade|annexation|regime change|armed revolution|"
    r"embass(?:y|ies)|dictators?|foreign affairs|diplomatic|border(?:s| disputes?)?|"
    r"territorial disputes?|state secrets?|espionage|legislators?|lawmakers?|"
    r"cabinet minister|chancellor|governors?|democracy|voting|partisan|"
    r"hamas|hezbollah|israel|palestin\w*|russia.s invasion|iranian regime|"
    r"south china sea|north korea|the pentagon|the cia|the kgb)\b|"
    r"(?<!star )(?<!star-)\bwars?\b|"
    r"政[治党局坛府策]|时政|时事|选举|大选|总统|总理|外交|议会|白宫|国会|投票选|关税|"
    r"国际关系|地缘冲突|军事|战地|战事|战争|冲突局势|制裁|抗议|特朗普|川普|拜登|普京|俄乌|巴以|台海|"
    r"政变|政权|内阁|执政|国家元首|领土|边界争端|领海争端|边境|军队|武装|军备|空袭|军演|"
    r"导弹|核武|战场(?!景)|入侵(?!者|物种)|停火|大使馆|情报局|间谍战|北约|乌克兰|加沙|以色列|巴勒斯坦|哈马斯|地缘博弈",
    re.I,
)
# Signals of audio-only releases, opinion pieces and press bulletins, even from VFX sites.
NON_VISUAL = re.compile(
    r"\b(?:podcasts?|fxpodcasts?|vfx\s?show|talking[- ]head[s]?|face[- ]to[- ]camera|"
    r"panel discussion|round[- ]?table|audio[- ]only|opinion piece|commentary only|"
    r"news roundup|weekly recap|press conference|press release|webinars?|"
    r"shortlists? announced|reaction to the .*shortlist|entries close|calls? for entries)\b|"
    r"播客|口播|纯音频|只聊|闲聊|对谈节目|新闻简报|新闻发布会|时事评论|热点解读|征集公告", re.I
)
TALK = re.compile(
    r"\b(?:interviews?|in conversation|speaks? (?:with|to)|talks? (?:with|about)|"
    r"chat with|explains?|discuss(?:es|ion)?|lectures?|monologues?|commentary|"
    r"live streams?|livestream|reaction|reacts?|tutorial|reviews?|recap|"
    r"advice|opinion|rant|news|announcements?|opinion|Q\s*(?:&|and)\s*A)\b|"
    r"访谈|专访|采访|问答|直播|漫谈|评测|讲座|观点|评论|解读|说说|聊聊|讲解|复盘|发布会", re.I
)
VISUAL = re.compile(
    r"\b(?:animat\w*|motion design|motion graphics|storyboards?|time[- ]?lapse|"
    r"behind the scenes|making of|shot breakdown|breakdown|showreels?|reels?|"
    r"compositing|cinematography|practical effects|short film|animated short|"
    r"stop[- ]motion|virtual production|before (?:and|&) after|visuali[sz]ation|"
    r"miniatures?|4K nature|wildlife footage|camera test|3D render\w*|experimental film)\b|"
    r"动画|摄影实拍|拍摄实测|镜头拆解|分镜|逐帧|对比演示|特效合成|幕后花絮|延时摄影|可视化|短片", re.I
)
BULLETIN = re.compile(
    r"\b(?:top ten feature films|shortlists?|short films battling for an academy award|"
    r"awards buzz|winners announced|congrats to|t-shirt|merchandise|trailer reaction)\b|"
    r"入围名单|初选名单|获奖名单|年度十佳长片|热搜速览", re.I
)


def keep(row):
    name, title, excerpt, url = row[:4]
    if name == "Vox":
        return False
    headline = title + (" " + row[6] if len(row) > 6 else "")
    body = headline + " " + excerpt + " " + " ".join(row[7:8])
    path = urlparse(url).path.lower()
    if "/fxpodcasts/" in path or "/thevfxshow/" in path:
        return False
    if POLITICS.search(body) or NON_VISUAL.search(body) or BULLETIN.search(headline):
        return False
    if name in macro.CHANNELS and not macro.suitable(name, headline, body):
        return False
    if re.search(r"\b(?:why .{1,40} prices? (?:are|is)|price analysis)\b|价格分析|行情解读", title, re.I):
        return False
    if name == "fxguide" and "/quicktakes/" in path and not VISUAL.search(body):
        return False
    if name == "Corridor Crew" and not (
        VISUAL.search(title) or re.search(
            r"\b(we (made|built|recreated|filmed)|simulation|what happens to|recreat\w*|"
            r"breakdown|before and after|making of|stunt sequence|visual effects test)\b", title, re.I
        )
    ):
        return False
    if re.search(r"\b(has no shame|controversy|AI slop|hot take|channel update|listen to .{1,48}advice)\b|锐评|吐槽|热点快评",body,re.I):
        return False
    if TALK.search(headline) and not VISUAL.search(body):
        return False
    if re.search(r"\b(?:interview|conversation|discussion|we chat|we speak)\b", excerpt, re.I):
        if not VISUAL.search(body) and not re.search(r"\b(?:film|short|series|documentary)\b", title, re.I):
            return False
    return True
