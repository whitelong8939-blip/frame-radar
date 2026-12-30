"""Editorial metadata for the geography and science video collection."""
import re

# The build uses the same IDs for the RSS subscriptions and the channel links.
CHANNELS = {
    "Atlas Pro": ("UCz1oFxMrgrQ82-276UCOU9w", "从大陆轮廓、气候带和物种分布图，追溯地貌与生态的演变。", ["地图动画", "地貌演化", "自然地理"]),
    "Epic Spaceman": ("UClYDoTmBdnafBCHhnUCqvtw", "把人放进银河系或缩小到原子尺度，用三维场景直观比较大小。", ["尺度变化", "宇宙探索", "微观世界"]),
    "NASA Goddard": ("UCAY-SMFNfynqz1bdoaV8BeQ", "用卫星观测和科学模拟，看洋流、云系与太阳活动如何随时间变化。", ["卫星影像", "地球视角", "科学可视化"]),
    "melodysheep": ("UCR9sFzaG9Ia_kXJhfxtFMBA", "用电影化的三维动画，把宇宙演化与生命史压缩进一部短片。", ["时间跨度", "宇宙探索", "宏大叙事"]),
    "The B1M": ("UC6n8I1UDTKP1IWjQMg6_TwA", "从航拍全景切到结构剖面，拆解桥梁、隧道和超高层建筑。", ["超级工程", "三维重建", "工业美学"]),
    "neo": ("UCtYKe7-XbaDjpUwcU5x0bLg", "站内只选自然地理、城市与工程题材，关注地图转场和三维空间复原。", ["地图动画", "三维重建", "超级工程"]),
}

# Mixed-topic channels need concrete evidence of a suitable subject in the title.
# A map or the word "explained" alone doesn't qualify a geopolitical story.
LAND = re.compile(
    r"\b(?:geolog\w*|landscapes?|rivers?|lakes?|mountains?|valleys?|volcano\w*|"
    r"glaciers?|waterfalls?|canyons?|tectonics?|continents?|ocean\w*|deserts?|"
    r"islands?|ice sheets?|coastlines?|reefs?|forests?|biomes?|rainforests?|"
    r"earthquakes?|erosion|topograph\w*|terrain|bathymetry|earth.s surface)\b|"
    r"地形|地貌|地质|山脉|海岸线|洋流|火山|河流|冰川|峡谷|雨林|沙漠|板块", re.I)
BUILD = re.compile(
    r"\b(?:infrastructure|megaprojects?|buildings?|construction|architect\w*|"
    r"bridges?|tunnels?|skyscrapers?|metros?|rail\w*|subways?|airports?|"
    r"roadways?|highways?|trains?|canals?|dams?|aqueducts?|runways?|"
    r"stadiums?|towers?|city planning|urban (?:design|planning)|engineering|"
    r"power plants?|elevators?|factories|factory|sewers?|ports?|land reclamation|"
    r"high[- ]rise|supertalls?|megabuilds?|colliders?)\b|"
    r"基础设施|工程|高铁|地铁|铁路|桥梁|隧道|机场|大坝|运河|摩天楼|摩天大楼|城市规划|建筑", re.I)
SCIENCE = re.compile(
    r"\b(?:cosmi\w*|cosmos|astronom\w*|universe|galax\w*|stars?|black holes?|"
    r"nebula\w*|planets?|space\w*|nasa.s \w+ telescope|webb|hubble|telescopes?|"
    r"supernova\w*|pulsars?|dark matter|orbits?|solar|sun|lunar|moon|earth|"
    r"mars|saturn|jupiter|neptune|mercury|venus|uranus|eclipse\w*|asteroids?|"
    r"comets?|satellites?|aurora\w*|climate|clouds?|winds?|storms?|rainfall|"
    r"currents?|hurricanes?|atmospher\w*|arctic|antarctic\w*|sea ice|"
    r"simulation\w*|time[- ]?lapse|visuali[sz]ation\w*|microscop\w*|atoms?|"
    r"molecules?|bacteria|microbes?|evolution|dinosaurs?|life beyond|alien\w*)\b|"
    r"星系|宇宙|行星|地球|星球|天文|太阳|月球|卫星|黑洞|星云|星空|大气|极光|气候|微观|原子|演化", re.I)
OFF_TOPIC = re.compile(
    r"\b(?:Q&A|interviews?|talks?|conversations?|news|weekly|recap|panel|"
    r"briefing|press event|press kit|podcasts?|live(?:stream)?|webcast|"
    r"announcement|trailer|teaser|vlog|opinions?|debate|reaction|reviews?|"
    r"behind the scenes|meet the team|careers?|meet (?:a|the|our)|shorts|"
    r"who is epic spaceman|channel intro|messed up|blame\w*|scandals?|"
    r"crim(?:e|inal)s?|theft|robber\w*|heist|murders?|prisons?|smuggl\w*|"
    r"border\w*|territor\w*|disputes?|regime\w*|embass\w*|riots?|army|"
    r"crisis|power struggle|diplomac\w*|economy|economics?|housing prices?)\b|"
    r"口播|对谈|访谈|吹风会|答疑|前瞻|预告片|直播|简报|新闻|幕后访谈|时评|争端|领土|边境|使馆|通胀", re.I)


def suitable(name, title, body):
    if OFF_TOPIC.search(title):
        return False
    if name == "neo":
        ambiguous = re.search(r"\b(?:secrets?|mystery|ships?|bases?|bunkers?|escape|"
                              r"hidden|hides?|why .+ has|targets?|weapons?|spy|defen[cs]e)\b|"
                              r"秘密|机密|基地|船只|隐藏|武器|国防", body, re.I)
        mapping = re.search(r"\b(?:NASA image\w*|satellite imagery|topographic maps?|"
                            r"pit stop|road networks?|metropolitan rail)\b|卫星影像|地形图", title, re.I)
        return bool((LAND.search(title) or BUILD.search(title) or mapping) and not
                    (OFF_TOPIC.search(body) or ambiguous))
    if name == "The B1M":
        return bool(BUILD.search(body) or LAND.search(body))
    if name == "NASA Goddard":
        return bool(SCIENCE.search(body) or LAND.search(body))
    if name == "Atlas Pro":
        return bool(LAND.search(body) or SCIENCE.search(body) or re.search(
            r"\b(?:\w*geograph\w*|flora|fauna|ecolog\w*|species|animals?|birds?|trees?|"
            r"plants?|extinct\w*|maps?|biodiversity|ecosystems?|wildlife|redwoods?|"
            r"bogs?|wetlands?|sahara|atlas of)\b", body, re.I))
    if name == "melodysheep":
        return bool(SCIENCE.search(body) or LAND.search(body))
    return name == "Epic Spaceman"
