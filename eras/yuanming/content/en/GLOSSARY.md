# 英文版译名与体例（GLOSSARY）

元明卷照宋元卷的体例（下文第一至七节照抄宋元卷），本卷另有的写法见文末第八节。

中文是源文本，英文按同一套键写在本目录的 `*.json` 里（结构见 `src/i18n.py` 开头）。本文件记录译名体例，新增或修改英文时照此执行；同一个名称在全图各处必须写法一致（地图注记、悬停说明、索引、对照表、年表、节点说明）。

## 一、总原则

1. **说真话**：英文只翻译中文已有的内容，不增不减；中文本身有误时先改中文，再改英文（并运行 `python tools/i18n.py lock`）。
2. **通俗写法，全图统一**：采用英文读者最常见的写法（Genghis Khan、Kublai、Hulagu、Kyiv、Bukhara），不用学术转写（Činggis Qa'an、Qubilai）。
3. **地名用当时当地的名称**：中国及汉字文化圈的地名用汉语拼音转写中文古名；汉字圈以外的地名用当地当时名称的通行英文写法，而不是把中文译音再转回拼音（八剌沙衮 → Balasagun，不写 Balashagun；亦的勒河 → Itil）。
4. **今地/今名**用今天的通行英文名和行政区（Kaifeng, Henan；Şanlıurfa, Turkey）。行政区划变了中英文一起改（越南 2025 年 7 月并省：广南并入岘港、平定并入嘉莱、广平并入广治、永福并入富寿、宁顺并入庆和、南定并入宁平、富安并入多乐）。
5. **地图注记不加中文里没有的消歧义**：同音的不同地名（郁水、淯水都作 Yu River）照写，靠位置和悬停里的汉字区分；中文自带的区别字样照译（洛水（北）→ Northern Luo River）。“今地 / 今名”一栏是给英文读者定位用的，英文同名时可括注地区（Min River (Fujian)），英文读者更熟悉另一通行名时可括注（Nu River (Salween)）。
6. **政权全称可括注英文通行的别称**（Western Liao (Qara Khitai)、Gusiluo (Tsongkha)），地图短名不括注。
7. 英文界面里，地图注记只显示英文；悬停说明、索引、对照表、年表在英文名后附注汉字原名。
8. **按语末的“（今名）”**表示条目名称是今名、当时没有这个名称；英文一律放在按语最末，写作 “The name is modern.”，不夹在句中（夹在句中容易被读成前一个名词是今名）。

### 常用词

| 中文 | 英文 | 说明 |
|---|---|---|
| 岁贡 / 岁币 | annual tribute / annual payments | 1165 年隆兴和议把宋对金的“岁贡”改称“岁币”，两词不混用；海上之盟、赎燕的“岁币”也作 annual payments |
| 留守 | custodian (of X) | 东京留守 custodian of the Eastern Capital；不用 regent（摄政另有其义） |
| 节度使 | military governor | 宋太祖任归德军节度使 military governor of Guide Jun |
| 西域南道 / 北道 | Southern / Northern Route of the Western Regions | 全图统一，不写 southern Silk Road |
| 义父 | adoptive father | 不用 sworn father（那是安答、结义） |
| 中流 | midstream | 绍兴和议“以淮水中流为界” the midstream of the Huai |

## 二、拼音与通名

| 类别 | 写法 | 例 |
|---|---|---|
| 拼音 | 不标声调；音节界限有歧义时加撇号；ü 保留 | Xi'an、Lin'an、Yelü、Lüliang |
| 州（单音节专名） | 连写 | 汴州 Bianzhou、灵州 Lingzhou |
| 州（多音节专名） | 分写 Zhou | 东胜州 Dongsheng Zhou |
| 府 / 军 / 监 | 分写，不意译；作路名的一部分时同样分写 | 开封府 Kaifeng Fu、镇戎军 Zhenrong Jun、仙井监 Xianjing Jian、永兴军路 Yongxing Jun Circuit |
| 城（城名的一部分） | City；英文已有定名的从定名 | 青唐城 Qingtang City、可敦城 Kedun City、钓鱼城 Diaoyu Fortress |
| 京（陪都） | 府名在前，京名意译加括注 | 临潢府（上京）Linhuang Fu (Supreme Capital)；Daxing Fu (Zhongdu) |
| 关 / 口 / 岭（关隘类） | Pass；已成专名者照拼 | 潼关 Tong Pass、大庾岭 Dayu Pass、古北口 Gubeikou、野狐岭 Yehuling |
| 水 / 河 / 江（单音节专名） | X River；与他河撞名或英文惯用 -shui 的连写 | 汾水 Fen River、淮水 Huai River；湟水 Huangshui、弱水 Ruoshui、黑水 Heishui（与今黑河 Hei River 区别） |
| 海名 / 湖名 | Lake X 或 X Lake，从英文习惯 | 太湖 Lake Tai、洞庭湖 Dongting Lake |
| 山 | 山脉 X Mountains；单峰 Mount X；英文惯称照用 | 太行山 Taihang Mountains、泰山 Mount Tai、横山 Hengshan Range（与恒山 Heng Mountains 区别） |
| 羁縻 | loose-rein | 羁縻州 loose-rein prefectures |
| 蛮 / 蛮地 | tribes / tribal land（不用 barbarian） | 两林蛮 Lianglin tribes |
| 行在 / 行朝 | temporary capital / court in flight | 临安府（行在）Lin'an Fu (temporary capital) |

## 三、政区层级

| 中文 | 英文 | 说明 |
|---|---|---|
| 宋 路 | Circuit，路名拼音、方位意译 | 京东东路 Jingdong East Circuit |
| 辽 道 | Circuit，京名意译 | 上京道 Supreme Capital Circuit |
| 金 路 | Circuit，路名拼音 | 上京路 Shangjing Circuit、北京路 Beijing Circuit |
| 蒙古 兀鲁思 | Ulus of X | 术赤兀鲁思 Ulus of Jochi |
| 元 行省 | X Province | 岭北 Lingbei Province |
| 府界 | Capital District | 开封府界 Kaifeng Capital District |
| 节度使的军号（定难军、归义军） | X Jun，分写不意译 | 定难军 Dingnan Jun、归义军 Guiyi Jun（与《唐宋之际形势图》一致；circuit 只用于“路”“道”） |
| 伪齐 | Qi (Jin client state) | 地图短名 Qi |

## 四、人名、政权、王朝

- 汉人名：姓在前、拼音（Yue Fei、Han Shizhong）；帝王用“Emperor + 庙号 + of + 朝”（Emperor Taizong of Song）或通行称呼（Emperor Tianzuo）。
- 契丹、女真、党项人名按汉文史籍拼音（Yelü Dashi、Wanyan Aguda、Li Yuanhao）；兀术写作 Wuzhu（Wanyan Zongbi）。
- 蒙古人名用通行英文写法：Genghis Khan、Temüjin、Kublai、Hulagu、Möngke、Ögedei、Batu、Subutai、Jebe、Tolui、Ariq Böke、Kaidu。
- 突厥、回鹘、黠戛斯的可汗作 qaghan，汗国作 Qaghanate，牙帐作 royal camp（甘州回鹘 the Ganzhou qaghan；2026-11-27 起全图统一，同两晋、隋唐、唐宋卷）；蒙古的汗、大汗照上一条作 Khan。
- 朝鲜用新罗马字（Goryeo、Gaegyeong、Gang Gam-chan）；日本用平文式（Heian-kyō、Minamoto no Yoshitsune）；越南保留声调符号（Đại Việt、Lý Thường Kiệt、Thăng Long）。
- 罗斯与乌克兰地名用今乌克兰拼法（Kyiv、Chernihiv、Halych、Volodymyr），国家称 Kievan Rus'。罗斯人名用英文通行写法并全图统一：Volodymyr the Great、Yaroslav the Wise、Mstislav（父名 Mstislavich）、Yuri；“大公”译 Grand Prince。
- 伊斯兰世界人名去掉长音符号的通行写法（Alp Arslan、Jalal al-Din、Nur ad-Din、Saladin、Baybars）；喀喇汗统一作 Kara-Khanid(s)。
- 种姓读 Chóng（种师道 Chong Shidao）；女真复姓按拼音连写（独吉思忠 Duji Sizhong）；完颜陈和尚的“陈和尚”是名，连写 Wanyan Chenheshang。
- 生于高丽或朝鲜半岛出身的元将用新罗马字（洪茶丘 Hong Da-gu）。
- 和议、盟约一律作 Treaty of X（Treaty of Chanyuan、Treaty of Qingli、Treaty of Shaoxing、Treaty of Longxing）。
- 政权名见 `units.json`：地图上用短名（s），说明里用全称（n）。

## 五、年代

- **东亚（宋、辽、夏、金、元、高丽、日本、越南）**：中文写农历月份，英文照写农历月序，不换算公历：
  - 979 年五月 → 5th month, 979；闰九月 → intercalary 9th month；正月 → 1st month
  - 春、夏、秋、冬 → spring / summer / autumn / winter 981
  - 年份是该农历年大部分所在的公历年，所以十二月可能已在次年 1 月；必要时括注公历（12th month, 1141 (January 1142)）。
- **其他地区**：中文写的月份即儒略历月份，英文用月名：August 1071、9 April 1241。
- 年号：Taiping Xingguo 4（年号拼音 + 序数，不写 “4th year of”）。
- 约 → c.；年份区间用 en dash：1069–1085。

## 六、战役

- 名称：Battle of X / Siege of X / Fall of X / Sack of X，英文已有通行名称的用通行名称（Battle of Manzikert、Battle on the Ice、Battle of Yamen）。
- 同地多次战役，中文以年号、别名或年份区别的（灵州之战、元丰灵州之战、灵州之战（黄河九渡）），英文统一以年份括注区别：Battle of Lingzhou (1002) / (1081) / (1226)。这是第一节第 5 条的唯一例外。
- 交战结果：“A defeated B”，城破加注 “(city fell)”，关寨、小城分别作 “(fort fell)”、“(town fell)”；中文另有说明时照译括注（Jin withdrew north after a negotiated settlement）。
- 主将：“A and B vs. C”。

## 七、维护

- `python tools/i18n.py status`：缺译、过期、未登记指纹的条数。
- `python tools/i18n.py todo [文件]`：逐条列出缺译与过期的中文。
- 改完英文：`python tools/i18n.py lock` 记下中文指纹；以后中文一改，对应英文就会报“过期”。
- `python run.py --html` 默认严格：有缺译或过期就停下；`--draft` 允许先出草稿（缺译处显示中文）。
- `python tools/i18n.py table` 导出中英对照表 `build/i18n-review.tsv` 供审校。

## 八、元明卷补充（第 8 步第 1 批起）

- **日期**：本卷东亚以外的事件也写农历月份（中文“1281 年九月”，英文 9th month, 1281），不写儒略历月名（方案文档第十节；宋元卷第五节的“其他地区”一条本卷不用）。
- **元代路名**：中文照宋元卷不带“路”字（杭州路写杭州），英文同样只拼专名（龙兴 Longxing、天临 Tianlin、集庆 Jiqing），府照写 Fu（应天府 Yingtian Fu）。
- **元的行省**：Province（陕西 Shaanxi Province、甘肃 Gansu Province）；当年别名照译（甘州行省 Ganzhou Province、和林行省 Karakorum Province、高丽（征东行省） Goryeo (Zhengdong Province)）；宣政院辖地 Tibet (Xuanzheng Yuan)；按语里宣政院首见写 the Xuanzheng Yuan (Bureau of Buddhist and Tibetan Affairs)，同宋元卷按语。
- **元末群雄**：国号加括注人名，同中文（宋（韩林儿） Song (Han Lin'er)、吴（张士诚） Wu (Zhang Shicheng)、夏（明玉珍） Xia (Ming Yuzhen)、汉（陈理） Han (Chen Li)、大周（张士诚） Great Zhou (Zhang Shicheng)）；吴国公 Duke of Wu，吴王 King of Wu；红巾 Red Turbans。
- **蒙古、元朝人名**：照第四节用通行英文写法（Kaidu、Duwa、Chapar、Khaishan、Melik Temür、El Temür、Toqto'a、Chaghan Temür、Köke Temür）；汉文史籍里的蒙古、色目人名英文通行写法不定的，按拼音（王禅 Wangchan）。
- **南亚、东南亚**：用当地名称的通行英文写法（Majapahit、Singhasari、Samudera Pasai、Tambralinga、Kollam、Vijayanagara、Bahmani）。括注若只是同一当地名称的另一汉译，英文不重复（苏门答剌（须文答剌） Samudera Pasai）；括注是另一名称的，汉文旧名照拼音（素可泰（暹） Sukhothai (Xian)），当地名称用当地写法（俱蓝（威纳德） Kollam (Venad)、勃固（汉达瓦底） Hanthawaddy (Pegu)；英文按通行写法可调换主次）。锡兰山作 Ceylon，不用今名 Sri Lanka（今地一栏仍写 Sri Lanka）。
- **伊儿汗国以后的伊朗**：王朝作复数（Jalayirids、Chobanids、Injuids、Muzaffarids、Kartids），萨尔巴达尔 Sarbadars。
- **安纳托利亚的贝伊国**：Beylik of X（Beylik of Karaman），地图短名只写专名（Karaman）；奥斯曼 Ottomans。
- **与他卷共用的山川**：英文用全局统一后的写法（`global/corrections.md` 宋元卷「山川」各行，如 Ob River、Ravi River、Yarlung Zangbo River、Mapam Yumco、Lake Alakol），与宋元卷源文件里的写法不同；宋元卷页面已经按统一后的写法显示。本卷若照宋元卷源文件写，全局多数票会翻过来，民国卷等卷的页面跟着变。同名湖泊、沙地同理（鄱阳湖 Poyang Lake、毛乌素沙地 Mu Us Sandy Land）。全局只统一古名一栏（old），今名一栏各卷自定，本卷取与古名一致。
- **人名、地名同宋元卷**：忻都 Hindu（蒙古将领，不作 Xindu）；西京（平壤，1290 年还高丽后） Seogyeong；加利奇作为政权写 Galicia（同 Galicia–Volhynia），城名写 Halych。

## 九、明代（第 8 步第 2 批起）

- **两京十三布政司**：布政司作 Province（山东 Shandong Province、湖广 Huguang Province、交趾 Jiaozhi Province），地图短名只写专名；北直隶 Northern Zhili、南直隶 Southern Zhili，直隶 Zhili，直隶（京师） Zhili (capital region)。
- **都司、卫所**（照 Hucker 的译法）：都指挥使司 Regional Military Commission（万全都司 Wanquan Regional Military Commission），行都司 Branch Regional Military Commission（陕西行都司 Shaanxi Branch Regional Military Commission，地图短名 Shaanxi Branch Commission），明初的都卫自拟作 Regional Command（定辽都卫 Dingliao Regional Command）；卫 Guard（宁夏卫 Ningxia Guard、哈密卫 Hami Guard、平海卫 Pinghai Guard），关西七卫 Seven Guards West of the Pass，兀良哈三卫 Three Uriankhai Guards；宣慰司 Pacification Commission（旧港宣慰司 Palembang Pacification Commission）。辽东都司中文只写「辽东」，英文同样只写 Liaodong。交趾布政司照汉文拼作 Jiaozhi Province，境内城名照越南语写（东关 Đông Quan、东京 Đông Kinh）。
- **土司与卫所的正式名称**（元明卷名称审查，2026-12）：土司从高到低作宣慰司 Pacification Commission、宣抚司 Pacification Superintendency、安抚司 Pacification Office、长官司 Chieftaincy（蛮夷长官司 Tribal Chieftaincy）；军民府 X Military and Civil Fu（乌蒙军民府 Wumeng Military and Civil Fu），军民指挥使司 X Military and Civil Command（同金齿）；千户所 X Battalion，守御千户所 X Independent Battalion（Hucker：不隶卫、直属都司的千户所）；卫所的方位左 Left、中 Middle（不用 Center，避开英美拼写）、前 Front、后 Rear（广宁中后所 Guangning Middle-Rear Battalion），屯卫自拟作 Farming Guard（广宁前屯卫 Guangning Front Farming Guard）；点名不写「等处」（松潘安抚司 Songpan Pacification Office），按语里的「X等处」作 for X and Other Places；名称里含元代「路」字的作 Route（广南西路宣抚司 Guangnan West Route Pacification Superintendency），元代路名单用仍只拼专名；点名写出「X路」以与后来的府分开的作 X Circuit（马湖路 Mahu Circuit、思明路 Siming Circuit，2026-12 归属与点位修正），Route 只用于土司全称里的路；两地合称用 en dash（南平綦江长官司 Nanping–Qijiang Chieftaincy）；营 -ying（定边营 Dingbianying）；非军镇的「镇」 Town（迁民镇 Qianmin Town）。故城 Old city of X（州、府名照写：Old city of Longqing Zhou）；旧城（失去都城、治所地位而仍有人住）Old X（新柯沙里旧城 Old Singhasari）；（废） X (abandoned)；X州地、X卫地 part of X。越南胡朝的「镇」（trấn）照府、州之例放在专名后作 Trấn（天关镇 Thiên Quan Trấn）；朝鲜的万户 Myriarchy（秃鲁江万户 Dongnogang Myriarchy），府 -bu，州连写 -ju（北青州 Bukcheongju）。突厥人取城以后用土耳其名（伊兹尼克 İznik、伊兹密尔 İzmir、盖利博卢 Gelibolu、特拉布宗 Trabzon），与中文同时换名；越南三带州、三带府作 Tam Đới Châu、Tam Đới Phủ，克里米亚的克尔克耶尔作 Kyrk-Yer（同 Bakhchysarai 一路）。
- **县**作 County，单音节专名也分写（虹县 Hong County、成县 Cheng County），同宋元卷源文件。
- **关隘**：关 Pass（山海关 Shanhai Pass、居庸关 Juyong Pass），口为关隘的也作 Pass（喜峰口 Xifeng Pass、独石口 Dushi Pass、杀虎口 Shahu Pass、冷口 Leng Pass）；已成城名或专名的照拼 -kou（张家口 Zhangjiakou；宋元卷起的古北口 Gubeikou）。今地一栏：今天是行政区、乡镇名的连写（Shanhaiguan, Qinhuangdao, Hebei；Daomaguan, Tang County, Hebei；Dushikou, Chicheng, Hebei），只是关址的仍写 X Pass（Juyong Pass, Yanqing, Beijing）。
- **九边与长城**：九边作 Nine Border Garrisons（视野名、按语同）；长城条目带镇名作 Great Wall of X Garrison（蓟镇长城 Great Wall of Ji Garrison）；边墙条目不译「镇」，作 X Frontier Wall（辽东镇边墙 Liaodong Frontier Wall、延绥镇边墙 Yansui Frontier Wall）；内长城 Inner Great Wall。
- **皇帝称呼**：用年号称皇帝作 the X Emperor（the Yongle Emperor、the Zhengde Emperor；句首、标题首字母大写 The），不单用年号当人名（不写 Yongle's、Death of Yongle）；中文用庙号的照译 Emperor X（英宗 Emperor Yingzong）。北征 northern expedition。称王 becomes King of X（同元代条目「称吴王」）。
- **年号**：Hongwu 5；同时并行的几个年号写在一对括号里，以分号隔开（Chongzhen 17 (Qing Shunzhi 1; Great Shun Yongchang 1)）；按月的节点在年号后加月序（Chongzhen 17, 3rd month）。
- **战役称谓**：之役作 campaign（宁夏之役 Ningxia campaign、麓川之役 Luchuan campaigns），之变作 Incident，英文已有通行名称或按性质另译的照用（土木之变 Tumu Crisis、夺门之变 Duomen Coup、壬寅宫变 Renyin Palace Plot、双屿港之役 Raid on Shuangyu；庚戌之变 Gengxu Incident、己巳之变 Jisi Incident）；战役条目照战役写（土木堡之战 Battle of Tumu Fortress）；缩称加连字符的照通行写法（沈辽之战 Battle of Shen-Liao、宁锦之战 Battle of Ning-Jin、松锦之战 Battle of Song-Jin）；英文通行名称是 Fall / Capture / Siege 的照用（君士坦丁堡之战 Fall of Constantinople、满剌加之战 Capture of Malacca、开封之战 Siege of Kaifeng）；第一次、第二次帕尼帕特之战作 First / Second Battle of Panipat。拼写照宋元卷用美式（Defense of Beijing）。
- **明末诸政权**：后金 Later Jin，清 Qing，大顺 Great Shun，大西 Great Xi，南明 Southern Ming；鞑靼（明人对东部蒙古的称呼） Tatars，瓦剌、卫拉特 Oirats；倭寇 wokou（行文小写，注记 Wokou）；建州女真 Jianzhou Jurchens、海西女真 Haixi Jurchens、野人女真 Wild Jurchens。
- **人名**：满洲人名用通行英文写法（Nurhaci、Hong Taiji、Daišan、Dorgon）；日本人名用平文式、姓在前（Konishi Yukinaga、Tokugawa Ieyasu）；朝鲜人名用新罗马字，李、朴等姓氏照惯用写法（Yi Sun-sin，不作 I Sun-sin），国王作 King Injo；越南人名保留声调符号（Lê Lợi、Mạc Đăng Dung）；缅甸、泰国君主用通行英文写法（Bayinnaung、Naresuan）。
- **东南亚、南亚**：阮主 Nguyễn lords，广南（阮主） Nguyễn lords (Quảng Nam)；莫朝 Mạc dynasty；诸苏丹国作 X Sultanate（Bijapur Sultanate、Malacca Sultanate），地图短名只写专名；麓川作为政权（单位名、交战结果）作 Möng Mao (Luchuan)、短名 Möng Mao，作为城名作 Luchuan，战役名照中文作 Luchuan campaigns；掸邦诸土司用掸语通行名（木邦 Hsenwi、孟养 Mong Yang、孟密 Mong Mit、孟艮 Kengtung）。
- **琉球三山**：山南 Nanzan、山北 Hokuzan、中山 Chūzan（日文通行写法）。
- **当时通行的他语名**：中文没有而英文添加的别名一般不加（波若尼 Bratislava (Pozsony)，不写 Pressburg）；盛京照当时的满语名与英文通行写法作 Mukden (Shengjing)，路线点也作 Mukden。奢安中文只有两姓，英文作 She–An rebels，按语说明。
- **括注公历**：农历十二月落在次年一月、英文又通称次年的（伊凡四世加冕、塔利科塔之战、诺沙莱之战、华县大地震、马六甲之围），时间一栏括注公历月份：12th month, 1564 (January 1565)。
- **全卷统一的写法（第 2 批英文核查定）**：留都 auxiliary capital；泰定帝 the Taiding Emperor（年号称帝，同明代 the X Emperor）；安南都统使司 Annam Military Commission；红夷大炮 hongyi cannon；副总兵 vice regional commander；都指挥同知 vice regional military commissioner；兴献王 Prince Xian of Xing；阿拉丁·卡尔吉 Ala al-Din Khalji；和世㻋 Kusala；索南嘉措 Sonam Gyatso；五世达赖 the Fifth Dalai Lama；漕粮 tax grain；之变作 Incident（天历之变 Tianli Incident）；泰人诸国（兰纳、澜沧）作 Tai，不作 Thai；“节点”在英文里作 snapshot。
- **虚岁**：英文照中文写虚岁（the six-year-old Fulin），不换算周岁。
- **卡提阿瓦与卡奇**（西印度校正）：卡奇 Cutch（同民国卷「西印度诸土邦（巴罗达、卡提阿瓦、卡奇）」的写法；今地一栏作 Kutch），卡提阿瓦诸邦 Kathiawar states（「诸邦」小写，同 Rajput states；地图短名 Kathiawar），卡提阿瓦半岛 Kathiawar Peninsula，索拉特 Sorath，朱纳格特 Junagadh，布杰 Bhuj，纳瓦讷格尔 Nawanagar，包纳加尔 Bhavnagar，博尔本德尔 Porbandar；戈里、贾德贾、戈希尔、杰特瓦家族 the Ghori family、the Jadejas、the Gohils、the Jethwas；拉奥 Rao（拉奥巴尔马尔一世 Rao Bharmal I），穆扎法尔三世 Muzaffar III；布查尔莫里之战 Battle of Bhuchar Mori（行文 at Bhuchar Mori）；莫卧儿省下的区 sarkar（索拉特区 the Sorath sarkar）。
