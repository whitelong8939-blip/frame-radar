import json
import subprocess
import unittest
from unittest.mock import patch
import macro
import update
from selection import keep


class Selection(unittest.TestCase):
    def test_epic_limit_applies_to_new_titles_only(self):
        def item(source, key):
            return [source, "A journey through space " + key, "", "https://example.org/" + key,
                    "2026-11-01", "https://example.org/cover.jpg"]

        old = item("Epic Spaceman", "first") + ["太空之旅", ""]
        feeds = {"Epic Spaceman": [old[:6], item("Epic Spaceman", "second"),
                                  item("Epic Spaceman", "third")],
                 "Stash": [item("Stash", "fourth"), item("Stash", "fifth")]}
        with patch("update.SOURCES", feeds), \
             patch("update.source", side_effect=lambda name, known: (feeds[name], "")), \
             patch("update.translate", side_effect=lambda rows: [r.extend(r[1:3]) for r in rows]), \
             patch("update.measure", side_effect=lambda row: row):
            rows = update.update([old])
        self.assertEqual({r[3].split("/")[-1] for r in rows}, {"first", "second", "fourth", "fifth"})
        self.assertIn(old, rows)

    def test_cover_recheck_keeps_batch_order(self):
        row = ["AirPano", "Mountain", "", "", "2026-11-01",
               "https://i.ytimg.com/vi/Aa1234567_Z/hqdefault.jpg", "山脉", "",
               {"added": "2026-12-30T15:53:55+08:00", "slot": 7, "check": True}]
        with patch("covers.dimensions", return_value=(0, 0)):
            update.measure(row)
        self.assertTrue(row[8]["check"])
        with patch("covers.dimensions", return_value=(1280, 720)):
            update.measure(row)
        self.assertEqual(len(row), 9)
        self.assertEqual(row[8], {"added": "2026-12-30T15:53:55+08:00", "slot": 7,
                                 "w": 1280, "h": 720,
                                 "src": "https://i.ytimg.com/vi/Aa1234567_Z/maxresdefault.jpg"})

    def test_excludes_commentary_and_politics_in_any_format(self):
        for title, desc in [
            ("VFX Podcast", "behind the scenes"),
            ("A journey", "A documentary on a presidential election"),
            ("Talking head: art history", "latest news"),
            ("动画特效", "本期关注地缘政治"),
            ("短片", "时政热点"),
            ("导演专访", "对谈"),
            ("Industry update", "Audio-only podcast on CG"),
            ("A new movie", "Q&A with a political leader")
        ]:
            with self.subTest(title=title):
                self.assertFalse(keep(["Director",title,desc,"https://example.org/"]))

    def test_preserves_visual_work(self):
        for title in ["Wildlife in 4K", "Apple commercial", "Star Wars VFX breakdown",
                      "电影特效分镜", "实拍长镜头拆解", "地球脉动：水下摄影", "广告片幕后花絮", "星球研究所 地理动画"]:
            self.assertTrue(keep(["Stash", title, "", "https://example.org/"]))

    def test_archive(self):
        self.assertFalse(keep(["Vox", "x", "x", "https://example.org/"]))
        self.assertFalse(keep(["fxguide", "x", "x", "https://example.org/fxpodcasts/1"]))
        self.assertFalse(keep(["test", "x", "", "https://example.org/", "", "", "大选", ""]))

    def test_macro_subjects(self):
        for channel, title in [
            ("neo", "How a city builds a subway tunnel"),
            ("neo", "How One NASA Image Tells Dozens of Stories"),
            ("Atlas Pro", "The Geography of the Sahara"),
            ("NASA Goddard", "Measuring ocean currents from space"),
            ("The B1M", "Inside the world's deepest subsea tunnel"),
            ("Epic Spaceman", "I shrink 10x every 21s until I'm an atom"),
            ("melodysheep", "TIMELAPSE OF THE UNIVERSE"),
            ("BBC Earth", "狐獴如何辨认入侵者"),
            ("befores & afters", "绿巨人对战场景制作节选")
        ]:
            with self.subTest(channel=channel, title=title):
                self.assertTrue(keep([channel, title, "", "https://example.org/"]))

    def test_political_or_unrelated_topics_do_not_get_a_visual_override(self):
        for name, title, description in [
            ("neo", "A border dispute, mapped", "Glacier time-lapse"),
            ("neo", "Satellite imagery of a military base", ""),
            ("neo", "Why China Has Ships in the Desert", ""),
            ("neo", "This Japanese Island Hides a Secret", ""),
            ("neo", "How a bridge was made", "A ship used in an armed conflict"),
            ("neo", "A portrait in 3D", "Meet the team"),
            ("The B1M", "This new embassy construction", ""),
            ("The B1M", "Podcast: Skyscrapers", "3D reconstruction"),
            ("Atlas Pro", "Mountain map animation", "The political crisis at the border"),
            ("NASA Goddard", "Live: Earth Science Briefing", "Satellite imagery"),
            ("NASA Goddard", "Behind the scenes of our live event", ""),
            ("Epic Spaceman", "我的创作过程", "用动画做纯口播"),
            ("melodysheep", "A journey through space", "政治主题纪录片"),
            ("BBC Earth", "4K documentary", "地缘冲突与边境问题"),
        ]:
            with self.subTest(name=name, title=title):
                self.assertFalse(keep([name, title, description, "https://example.org/"]))
        self.assertFalse(keep(["neo", "A new bridge", "", "https://example.org/",
                               "", "", "桥梁建设", "关于领土争端的动画"]))

    def test_macro_feeds(self):
        ids = set()
        for name, (channel, _, _) in macro.CHANNELS.items():
            self.assertRegex(channel, r"^UC[\w-]{22}$")
            self.assertNotIn(channel, ids)
            ids.add(channel)
            xml = f"""<feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="urn:yt">
                <yt:channelId>{channel}</yt:channelId>
                <entry><yt:videoId>Aa1234567_Z</yt:videoId>
                <title>The Earth's rivers</title>
                <published>2026-04-15T22:00:00Z</published>
                <description>Join me on Patreon https://example.org
                An aerial journey along the world's rivers.</description></entry>
                <entry><yt:videoId>Aa1234567_X</yt:videoId>
                <link href="https://www.youtube.com/shorts/Aa1234567_X"/></entry>
                </feed>"""
            with self.subTest(name=name), patch("update.fetch", return_value=xml) as fetch:
                rows = list(update.items(name))
                fetch.assert_called_once_with("https://www.youtube.com/feeds/videos.xml?channel_id=" + channel)
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0][2:5], ["An aerial journey along the world's rivers.",
                    "https://www.youtube.com/watch?v=Aa1234567_Z", "2026-04-16"])
            with patch("update.fetch", return_value=xml.replace(channel, "wrong")):
                with self.assertRaises(ValueError):
                    list(update.items(name))

    def test_public_metadata_when_atom_is_unavailable(self):
        name = "Atlas Pro"
        vid = "Ac_d1234567"
        grid = {"contents": [{"richItemRenderer": {"content": {"videoRenderer": {"videoId": vid}}}}]}
        tabs = [{"tabRenderer": {"content": {"richGridRenderer": grid}}}]
        page = {"contents": {"twoColumnBrowseResultsRenderer": {"tabs": tabs}}}
        metadata = {"videoDetails": {"videoId": vid, "title": "Rivers",
                                     "channelId": update.CHANNELS[name]},
                    "microformat": {"playerMicroformatRenderer": {"publishDate": "2026-12-12"}}}
        unavailable = subprocess.CalledProcessError(22, "curl", stderr=b"returned error: 503")
        listing = b"var ytInitialData = " + json.dumps(page).encode() + b";"
        doc = b"var ytInitialPlayerResponse = " + json.dumps(metadata).encode() + b";"
        with patch("update.fetch", side_effect=[unavailable, listing, doc]):
            row, = update.items(name)
            self.assertEqual(row[3:5], ["https://www.youtube.com/watch?v=" + vid, "2026-12-12"])
        with patch("update.fetch", side_effect=[unavailable, listing]):
            self.assertEqual(list(update.items(name, {row[3]})), [])
        page["metadata"] = {"channelMetadataRenderer": {"externalId": update.CHANNELS[name]}}
        grid["contents"][0]["richItemRenderer"]["content"]["videoRenderer"]["title"] = {
            "runs": [{"text": "How rivers shape the land"}]}
        titled = b"var ytInitialData = " + json.dumps(page).encode() + b";"
        with patch("update.fetch", side_effect=[unavailable, titled, b"<html></html>"]):
            preview, = update.items(name)
            self.assertEqual(preview[1], "How rivers shape the land")
            self.assertEqual(preview[4], "")
        denied = subprocess.CalledProcessError(22, "curl", stderr=b"returned error: 403")
        with patch("update.fetch", side_effect=[denied]):
            self.assertRaises(subprocess.CalledProcessError, list, update.items(name))


if __name__ == "__main__":
    unittest.main()
