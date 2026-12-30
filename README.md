# FRAME 影像雷达

[浏览网页](https://whitelong8939-blip.github.io/frame-radar/) · [每日更新记录](https://github.com/whitelong8939-blip/frame-radar/actions/workflows/daily.yml)

聚合公开的影像、广告、视效与短片信息。缩略图指向来源网站，点击作品可回到原始发布页。原作品及图片归各自权利人所有。标题及简短节选的中文翻译仅供浏览，作品名称和专业术语请以原文为准。

## 使用

- 点「收藏」后，可在「我的关注 → 我的收藏」查看原作，在「相似推荐」查看同类内容。「关注频道」单列关注的创作者和来源。
- 再次进入「精选」时，首页和轮播会参考收藏作品的风格、主题、YouTube 频道和作品发布时间。收藏同类作品越多，优先级越高，影响有上限。已收藏作品不会重复占用轮播位。取消收藏会撤销该作品的影响。「偏好」里的手动设置独立保留。浏览器在本地计算，收藏和偏好不会上传或跨设备同步。
- 选中一段外语文字按 Alt + T，或点击翻译。本机英译中需要支持 Translator API 的浏览器和语言包。使用外部翻译按钮才会把输入框内的文字发送给所选网站。
- 网站内聚合新作，不发送系统通知。未接入订阅的账号提供 YouTube 影片、频道、搜索或机构官网入口。部分影片可能被原作者下架或有地区限制，可用备用搜索查找同名作品。

点击首页「最近收录」可查看上次有新增作品的批次。点击收录时间可取得这一批的固定链接，后续自动更新也能打开。卡片上仍显示作品原始发布日期，同频道同日同名的视频按一条收录。

首页优先展示新收录的作品，在同一批内参考个人偏好。新增较少时，继续展示此前几批的作品。轮播优先选择不同来源，列表尽量错开同一来源。每次自动更新最多新增 1 条 Epic Spaceman，首页轮播与推荐列表合计最多展示 1 条。通过搜索、作品库或收藏仍可找到已有作品。

## [宏观影像与知识可视化](https://whitelong8939-blip.github.io/frame-radar/#macro)

选择「宏观影像与知识可视化」后，可以用地图动画、地貌演化、卫星影像、尺度变化、超级工程等标签筛选。点「查看同类频道」可关注具体作者。在「偏好」中点亮主题或风格，即可优先推荐。普通首页也会展示这类作品。

专题订阅 Atlas Pro、Epic Spaceman、NASA Goddard、melodysheep、The B1M 和 neo。新频道跳过标为 Shorts 的条目。neo 的视频还需在标题中匹配自然地理、城市基建或科学影像主题。频道配置与专题筛选在 macro.py。符合条件的旧作品也会出现在专题里。「星球研究所」仍为 YouTube 搜索入口。GeoDiode、AirPano、Mossy Earth 和 Practical Engineering 提供手动选片和频道入口。广告类另有 Ads of the World 手动选片。

订阅临时不可用时，6 个专题频道会尝试使用各自的公开作品列表。无准确日期的作品不显示日期，在未筛选的作品库中排在最后，订阅恢复后会补入可核实的发布日期。手动整理的部分作品使用创作者官网或同一作品的 Nebula 发布日期。专题按内容匹配、频道多样性和个人偏好排列。

## 轮播封面

首页从精选作品中选取最多 5 张原站封面。程序检查来源图片尺寸，尝试 YouTube 高清缩略图及 WordPress 原图。轮播仅选宽度至少 1200 像素、高度至少 600 像素的图片，遇到加载失败会尝试其他作品。作品列表保留原来的缩略图以节省流量。仅保存图片地址和尺寸。

## 筛选范围

优先收录创意广告、视效和动画、自然摄影、科普可视化及导演作品。根据来源、标题、简介和译文排除政治时事、纯口播、播客及无作品展示的资讯简报。筛选规则位于 selection.py，既应用于新增数据，也应用于存量作品。没有逐帧或音轨识别，标题与内容不符时可能误判。YouTube 搜索和外部频道页由平台控制，站内筛选仅覆盖已收录的内容。

## 更新与发布

每 4 小时更新一次。每天北京时间 00:00、04:00、08:00、12:00、16:00 和 20:00 由 GitHub Actions 排队运行，实际完成时间可能稍晚。每轮最多归档 50 条新链接，按 URL 去重，符合筛选条件的历史作品继续保存在「作品库」。首批包含人工整理的条目。来源为 Stash、Directors Notes、befores & afters、Short of the Week、Motionographer 和 fxguide。另尝试读取 BBC Earth、何同学、Kurzgesagt、Corridor Crew、Apple 和上述 6 个专题频道的 YouTube 公开订阅。源站和网络可用性会影响收录，单个来源失败会跳过，全部失败保留上一版。定时任务没有产生变更时，跳过重复发布。免费公开仓库长时间没有活动时 GitHub 可能暂停计划任务，必要时可在 Actions 中恢复并手动运行 Daily。

修改 template.html 后用 Python 3.12 运行 `python update.py build` 生成单文件网页。执行更新需先安装 curl 和 `pip install -r requirements.txt`，再运行 `python update.py`。将 index.html 提交到 main 分支即可触发 Publish。自行部署时请将 Pages 的发布方式设为 GitHub Actions。

## 翻译模型

日常英译中使用 [Argos Translate 提供的英中模型](https://github.com/argosopentech/argospm-index) 1.9，由 CTranslate2 在 CPU 上运行。没有 ChatGPT 或付费翻译服务调用。原始 OPUS-MT 模型采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 许可。Jörg Tiedemann and Santhosh Thottingal, “OPUS-MT — Building open translation services for the World”, EAMT 2020.
