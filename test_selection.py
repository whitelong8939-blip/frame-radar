import unittest
from selection import keep


class Selection(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
