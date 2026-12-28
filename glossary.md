# Glossary - Time Travelers

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.
Digits and Latin letters are half-width here and in the batches (the game stores them full-width).

## Rulings (options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (Hina-san, Chi-chan, Itoyama-sensei, Yurika-senpai). Name order: Western, given name
  first. 師匠 -> Master, 博士 -> Professor (see Characters), お父さん -> Dad, 父さん -> Dad.
- Romanisation source: no official English exists. Names follow the 2025 3DS fan patch (Fan Translators International)
  where it has one, else Hepburn without macrons, checked against the game's own ruby. Its script text is not used.
- Credits: English, names romanised, given name first.
- Register / flavour: natural spoken English, light Japanese flavour. Sound effects: *Slam!*
- Abbreviations: full names and terms everywhere; prefer engine changes over shortening.

## Style rules
- Punctuation: 「」 -> "...", 『』 -> '...' (titles too), …… -> ..., ！？ -> !?, ー/～ drawl -> stretched letters
  ("Whaaat"), dash --. A silent …… line is "...".
- 24-hour time as in the game: 14時 -> 14:00 in captions and thoughts, "two o'clock" in casual speech is fine.
- 3000万円 -> 30 million yen, 152円 -> 152 yen.
- No [ ] in English: the game reads square brackets with a slash as furigana.
- Voice notes per character: docs/style-reference.md.

Tables below are enforced by `tools/batches.py check`. Alternate forms are separated with `/`.

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 神谷 / 神谷壮馬 | Kamiya | | Soma Kamiya, m, 33, ESS detective | Kamitani |
| 壮馬 | Soma | | | Souma |
| 晴美 | Harumi | | Kamiya's wife | |
| 陽太 | Yota | | Kamiya's stepson, 10 | Youta |
| 光岡 | Mitsuoka | | Harumi's late first husband, Yota's father, police | |
| 沢木 | Sawaki | | Shin Sawaki, m, 43, ESS superintendent | |
| 野中 | Nonaka | | Joji Nonaka, m, 45, ESS senior detective | |
| 伏見 / 伏見雛 / 伏見明 | Fushimi | | Hina's family name; 伏見明 is Akira Fushimi, her late father | |
| 雛 | Hina | | Hina Fushimi, f, 24, TV Five announcer | |
| 蔵元 | Kuramoto | | Gen Kuramoto, m, 45, cameraman | |
| 百合華 | Yurika | | Yurika Hojo, f, 28, star announcer | |
| 高井戸 | Takaido | | Morito Takaido, m, 34, producer | |
| 只野 | Tadano | | Hideo Tadano, m, 30, runs Netleaks | |
| 有理 / 深瀬有理 | Yuri | | Yuri Fukase, MALE, student | |
| 深瀬 / 深瀬教授 | Fukase | | 深瀬教授: Professor Fukase (Yuri at 36) | |
| 新道 / 新道究悟 / 新道博士 | Shindo | | Kyugo Shindo, m, 38, "genius physicist" | Shindou, Shinmichi |
| 究悟 | Kyugo | | | Kyuugo |
| 修一郎 | Shuichiro | | Shuichiro Kogure, m, student council president | Shuuichirou |
| 雅人 | Masato | | Masato Nakayama, m, blond hacker, joker | |
| 糸山 | Itoyama | | Junko Itoyama, f, teacher; nickname 糸ちゃん: Ito-chan | |
| 篠原 | Shinohara | | Momoka Shinohara, f, 29, Shindo's assistant | |
| 円城 | Enjo | | Yoshiki Enjo, m, 58, head of Triple E | Enjou |
| 目崎 | Mezaki | | Kaname Mezaki, m, 45, Enjo's right hand | |
| ルサンチ☆マン | Ressenti☆Man | | Kakeru Inuyama's hero name: keep the star | |
| ルサンチ | Ressenti | | | |
| ルサンチ☆ガール | Ressenti☆Girl | | | |
| ルサンチレディー / ルサンチ☆レディー | Ressenti☆Lady | | Chiriko in costume | |
| 犬山 / 犬山かける | Inuyama | | Kakeru Inuyama, m, 30 | |
| 千里子 | Chiriko | | Chiriko Yamabuki, f, 30; ちーちゃん: Chi-chan | |
| 速水 | Hayami | | Mamoru Hayami, m, 25, hero Youth Mach | |
| 鯉村 | Koimura | | Suguru Koimura, m, 32, hero Magicom Plex | |
| ナパ | Napa | | Napa, f, 22, Muay Thai fighter, convenience store clerk | |
| 本間 | Honma | | Haruto Honma, m, Kakeru's childhood friend | |
| 本間君 | Honma-kun / Honma-stly | | the second in the TIP322 pun | |
| ビッグハンド | Big Hand | | terrorist officer; speaker label ビッグ: Big Hand | |
| リトルハンド | Little Hand | | | |
| セコンドハンド | Second Hand | | as on a clock | |
| 御手洗 | Mitarai | | job interviewer and shouting president | |
| 鈴川 | Suzukawa | | voice trainer, gigolo | |
| 甲斐駿介 | Kai | | Shunsuke Kai, m; 甲斐 alone as a name is Kai (甲斐あって is a common word: "thanks to") | |
| スケルトン | Skeleton | | the terrorist leader | |
| 緒方 | Ogata | | Prime Minister | |
| 御法川 | Minorikawa | | journalist from 428 | |
| 田中 | Tanaka | | Yoshio Tanaka, m, 82, homeless veteran | |
| ピート | Pete | | nickname of Arbiter Petronius | |
| アービター・ペトロニウス | Arbiter Petronius | | android; the cat Petronius the Arbiter in The Door into Summer | |
| 里見まこと | Makoto | | Makoto Satomi, the TT Phone girl's real name (late reveal); before that she is 伏見みこと, Mikoto Fushimi | |
| サトミ | Satomi | | a schoolfriend of the TT Phone girl (first name), with マユ Mayu | |
| マッハ / 青年マッハ | Mach | | 青年マッハ: Youth Mach | |
| マジコン / マジコンプレックス | Magicom | | マジコンプレックス: Magicom Plex | |
| あやりん | Ayarin | | idol | |
| 舞子タン | Maiko-tan | | dating-game girl | |
| 園田真智子 | Machiko Sonoda | | idol | |
| 樋口康子 | Yasuko Higuchi | | idol | |
| 保志乃なずな | Nazuna Hoshino | | idol | |
| マミ | Mami | | supermodel Mami Morisawa | |
| 白土 / 白土パティシエ | Shirato | | pastry chef; also a staff writer signing TIPS as 【白土】 | |
| イシイ | Ishii | | director Jiro Ishii, signs TIPS as 【イシイ】 | |
| ホイーラー | Wheeler | | | |
| ファインマン | Feynman | | | |
| アインシュタイン | Einstein | | | |
| エヴェレット | Everett / Many-Worlds Interpretation | | the second only as a TIPS title | |

みこと (hiragana, not checked by the tool) is **Mikoto**: Mikoto Shindo. 美命 is also Mikoto (born 2031).
明 as a name is Akira. ビッグ alone as a name is Big Hand. ドクロ as a speaker or attacker is "Skull" / "a skull".

## Places and organisations
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| ロストホール | Lost Hole | | the hole in the sky, 28 April 2013 | |
| シリンダーラボ | Cylinder Lab | | | |
| テレビファイブ | TV Five | | | TV5 |
| ニュースターミナル | News Terminal | | news programme | |
| ネットリークス | Netleaks | | | NetLeaks |
| 緑ヶ丘高校 | Midorigaoka High | | | |
| 科学部 | Science Club | | | |
| 帝都大学 | Teito University | | | |
| 全日本電力 | All Japan Electric | | | |
| 高重力場研究所 | High Gravity Field Laboratory / High Gravity Field Lab | | short form only as a TIPS title | |
| 宇宙エレベーター | space elevator | | | |
| トリプルE | Triple E | | Enjo Emotion Entertainment | |
| ESS | ESS | | 捜査一課緊急出動班: Emergency Service Squad, First Investigation Division | |
| SIT | SIT | | | |
| SIF | SIF | | Special Intervention Force | |
| SP | SP | | security police, bodyguard | |
| 国家特殊事案対策本部 | National Special Incident Response Headquarters / Special Incident HQ | | the second only as a TIPS title | |
| ファイブレベルン | Five Leven | | convenience store pun on 7-Eleven | |
| 代々木ブロードウェイ | Yoyogi Broadway | | | |
| ムエタイ | Muay Thai | | | |
| おきゃん女学院 | O-Kyan Girls' Academy | | | |
| デジタル48 | Digital 48 | | idol group | |
| ラヴマックス | LoveMax | | dating game | |
| アマドン | Amadon | | online shop pun | |
| オタトーク | Otatalk | | TV show | |
| 渋谷 / 渋谷駅 | Shibuya | | | |

## Terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| タイムトラベル | time travel / time-travel / traveled through time / travel through time / traveling through time / time traveling / Time Travel | | | |
| タイムトラベラー | time traveler / Time Traveler / time-traveler | | | time traveller |
| タイムトラベラーズ | Time Travelers | | the game's title | |
| タイムトラベルチャート | Time Travel Chart | | menu | |
| タイムマシン | time machine / Time Machine | | | |
| タイムストップ | Time Stop | | | |
| タイムロック | Time Lock | | | |
| タイムライン | timeline / Timeline | | | |
| クォンタム・エネルギー | Quantum Energy | | | quantum energy |
| 対消滅エネルギー | annihilation energy / Annihilation Energy | | | |
| 対消滅 | annihilation / annihilate / Annihilation | | | |
| 先進波 | advanced wave / Advanced Wave | | | |
| 先進波観測 | advanced wave observation / Advanced Wave Observation | | | |
| 時空混濁 | spacetime turbidity / Spacetime Turbidity | | | |
| ERブリッジ | ER bridge / ER Bridge | | | |
| エルゴ領域 | ergosphere / Ergosphere | | | |
| 多世界解釈 | many-worlds interpretation / Many-Worlds Interpretation | | | |
| コペンハーゲン解釈 | Copenhagen interpretation / Copenhagen Interpretation | | | |
| 交流解釈 | transactional interpretation / Transactional Interpretation | | | |
| ジン | Jinn / jinn / pers*n | | closed-loop object; "pers*n" only in the garbled mail (別人 with its ruby) | |
| 東京消滅 | annihilation of Tokyo / destruction of Tokyo / Tokyo's destruction / erase Tokyo / destroy Tokyo / Tokyo's annihilation / Tokyo destroyed | | | |
| パワーローダー | Power Loader / power loader | | exoskeleton | |
| モデルロケット | model rocket / Model Rocket | | | |
| クローン携帯 | clone phone / Clone Phone / cloned phone | | | |
| リアルライフヒーロー | Real Life Hero / Real Life Heroes | | | |
| 女子アナ | announcer / Announcer | | woman TV announcer | |
| ニュースキャスター | newscaster / Newscaster / news anchor | | | |
| 新エネルギー国家管理法 | National New Energy Management Act | | | |
| 外人部隊 | Foreign Legion | | | |
| 刑事編 | Detective | | route name; "Detective route" in sentences | |
| キャスター編 | Newscaster | | route name | |
| 高校生編 | Student | | route name | |
| 詐欺師編 | Con Artist | | route name | |
| ルサンチ編 | Ressenti | | route name | |
| ルサンチ☆マン編 | Ressenti☆Man | | route name | |
| タイムトラベラー編 | Time Traveler | | route name | |
| TTフォン | TT Phone | | タイムトラベラーズフォン: Time Travelers Phone | |
| TIPS | TIPS | | the blue-word articles | |
| PCE | PCE | | Playing Cinema Event | |
| オートプレイ | Auto Play | | | |
| スキッププレイ | Skip Play | | | |
| オートセーブ | Auto Save | | | |
| テキストログ | Text Log | | | |
| あらすじ | Story So Far | | recap menu | |
| アバンタイトル | Avant-Title | | the 2013 prologue film | |
| メモリースティック | Memory Stick | | keep the TM sign out: ASCII only | |
| ドクロの怪人 | Phantom Skull / Phantom Skulls | | the masked figures in the news | |
| ドクロマスク | skull mask / Skull Mask / skull masks | | | |
| 悪の秘密結社 | evil secret society / Evil Secret Society | | Ressenti's delusion | |
| セール警報 | sale alert / Sale Alert | | pun on テロ警報, terror alert | |
| 学級委員 | class rep / Class Rep / class representative | | | |
| サーターアンタギー | sata andagi | | Okinawan doughnuts | |
| シフォンケーキ | chiffon cake / Chiffon Cake | | | |
| どら焼き | dorayaki | | | |
| 黒酢 | black vinegar / Black vinegar / Black Vinegar | | | |
| 緊急テロ警報 | Emergency Terror Alert | | テロ警報: terror alert | |
| 不死身 | immortal / Immortal | | 不死身の男: the immortal man | |
| ムクロ様 | Mukuro-sama / Mukuro | | | |
| 時間順序保護仮説 | chronology protection conjecture / Chronology Protection Conjecture | | | |
| 石棺 | sarcophagus / Sarcophagus | | the concrete shell around the Lost Hole | |
| 時空連続体 | spacetime continuum | | | |
| 特殊現象事案 | Special Phenomenon Case / special phenomenon case | | | |
| 閃光弾 | flashbang / Flashbang | | | |
| 迷惑防止条例 | public nuisance / Public Nuisance | | ordinance; stop title "Public Nuisance Violation" | |
| 等加速度直線運動 | uniformly accelerated motion / Uniform Acceleration | | short form only as a TIPS title | |

チカヅイタラコロス -> COME CLOSE AND YOU DIE; チカヅクナ -> STAY AWAY; オマエハ何ヲ失ッタ？ -> WHAT DID YOU LOSE?
TIME LOCK, TIME STOP, CONTINUE, ENDLESS, HAPPY ENDLESS stay as they are. 自動分岐 -> Auto Branch.

## Decisions from earlier batches
Not enforced by the tool (inflected or context-bound), but binding:
- 捜査一課 / 一課 First Division; 警部補 assistant inspector; 捜査班長 squad leader; 専任管理官 superintendent.
- ロクロの怪人 Phantom of the Potter's Wheel (Hina mishears ドクロ as ロクロ). やらせ staged (TV footage).
- 渋谷の交差点 the Shibuya crossing; 1番系統 Route 1; セントラルビル Central Building.
- 大事なもの "something precious" (kidnapper's mail and its choices). 理性という名の『たが』 "the restraints called reason".
- 痴漢 pervert. オオカミ (Sawaki's police gag) big bad wolf. 通り魔 random attack(s). マル暴 Organized Crime.
- 女子アナ☆ボンバイエ Announcer☆Bomaye; 視聴率の神の子 Son of the Ratings God; 大食い歌合戦 Big Eaters' Song Battle;
  デビルイヤー Devil Ear; メインキャスター lead anchor; ストック映像 stock footage; アングラサイト underground site.
- バーカバーカ "Stuuupid, stuuupid" (TIP015 jokes about it). 聞いてないよ～ "I never heard about thiiis!" (TIP010 quotes it).
- Mezaki calls Enjo Boss (社長). Shindo's やれやれ: "Dear, dear". 桃香 Momoka. 明菜 Akina. マレット Mallett.
- セクシービーム Sexy Beam; キング・オブ・ダメ男 King of Deadbeats; 低温レーザー cryogenic laser; バンチ bunch.
- なんの問題もないんだってばさ (Shindo) is an anime catchphrase joke: "believe it".
- TIPS: 株式会社レベルシックス Level-6 Inc.; イシイゴロウ Goro Ishii; 京本舞子 Maiko Kyomoto; 経済通産省 Ministry of Economy, Trade and
  Industry; 雷門大学 Kaminarimon University; キレた狼 the Mad Wolf; 白土精二 Seiji Shirato; 浜村都知事 Governor Hamamura; ヘブン出版 Heaven
  Publishing; 噂のオンナ 'Women of Rumor'; 頭山 Toyama (reading open); 太陽にほえろ！ 'Howl at the Sun!'; 御法川実 Minoru Minorikawa;
  本間ファーム Honma Farm; 飛行石 Levitation Stone; 遅延波 retarded wave; 量子交流 quantum transaction; ホイーラーファインマンゲージ
  Wheeler-Feynman gauge; 北島 Kitajima (signs TIPS); N周目 Nth loop; 428～封鎖された渋谷で～ '428: Shibuya Scramble'; タマ Tama (cat
  costume); 尾島 Ojima; 安藤真裕 Masahiro Ando; 活劇座 Katsugekiza; ドラちゃん 'Dora-chan'; 軌道エレベーター orbital elevator; ホラー研
  Horror Club; 講堂 auditorium; 黒球 black sphere.
- Final chapter: 保管器 storage chamber (保管施設 storage facility); 磁場カプセル magnetic field capsule; 重力崩壊 gravitational collapse;
  反粒子 antiparticle; 暴走 run wild; あるべき姿 the way it should be; 正しい世界 the right world; 時間という鳥篭 birds in a cage called time;
  磁力線 magnetic field lines; レーザーリング・タイムマシン laser ring time machine; 黒い光 Black Light.
- Calls (2): 七十二候 72 micro-seasons; ゆとり教育 'relaxed education'; インターハイ予選 Inter-High qualifiers; 成人式 Coming of Age ceremony;
  文化祭 culture festival, 後夜祭 closing party; 龍勢祭り Ryusei Festival; 神集島 Kashiwajima; リュウグウノツカイ oarfish.
- Card game: 親 dealer, 子 player; coin: 表 heads, 裏 tails. The four idioms: "Gifted, graceful, gorgeous, guileless."
- 粋なジョーク "classy joke" (running gag, TIP048); ウィットとユーモアに富んだ "brimming with wit and humor".
  ジョークは最高のツールだ… "A joke is the ultimate tool. It has the power to turn any situation around."
- 鉄仮面 stone face; ムッツリ closet perv; 部長様 (Masato to Mikoto) Madam President; 微笑みの貴公子 Prince of Smiles;
  生徒会長 student council president; 立派な人間 worthy person; 大切なもの "WHAT MATTERS" in the skull's riddle.
- 運動会 field day / 体育祭 sports festival; 平行世界 parallel world; 時間跳躍 time leap; 陰謀説 conspiracy theory.
- Hacking: ゾンビマシン zombie machine, 非検出型トレーサー stealth tracer, クローズド・ボード closed board.
- Cakes: Signature Chewy Chiffon Cake; Shortcake, Supervised by Pastry Chef Shirato; Bitter Grown-Up Chocolat Cake.
- TT Phone: 時間間通信 cross-time communication; ロックーン rockoon; 自称未来人 self-proclaimed man from the future;
  上村貴彰 Takaaki Kamimura; タキオン tachyon; バタフライ効果 butterfly effect; 駄菓子屋 old candy store;
  宇宙技術関連NPO space technology nonprofit; バリバリ君セレブ 'Crunchy-kun Celeb'; 真珠夫人 'Madame Pearl';
  恒星学園 Kosei Academy (恒星 = star); 特進科 advanced course, 普通科 general course; 弓道部 archery club.
- Ressenti's creed: 流した涙はマスクで隠し、己の正義を貫き通す "My mask hides the tears I've shed as I see my own justice
  through"; バカで阿呆と笑われようと、悪に向かうは電車道 "Laugh and call me a fool and a clown, but when I charge at evil,
  I'm a runaway train!" (cut off: "Laugh and call me a fool..."). 悪の秘密組織 evil secret organization.
- ホンマに本間君なの？ "Is it Honma-stly you?" (TIP322 title). 一瞬の光陰、軽んずべからず "a moment in time saves nine"
  (misquote; TIP132 corrects it: "a stitch in time saves nine"). 下には下がいる "There is always someone lower".
- 紙、最強！ "Paper reigns supreme!"; 現実(リアル) the Real / 非現実(アンリアル) the Unreal; 仕送り allowance; サラ金 payday
  loan; 肉まん pork bun; ヒモ kept man; 戦隊もの sentai show; 噴水広場 fountain plaza; 握手会 handshake event.
- 浜見警視総監 Police Chief Hamami; 夜の帝王 King of the Night; ビギニング・オブ・ジ・エンド Beginning of the End;
  瑠璃色の宇宙 Lapis Blue Cosmos; 虹色シャワー Rainbow Shower; 綾小路りんね Rinne Ayanokoji; 桜組/桃組/梅組 Cherry/Peach/
  Plum Class; その、街 'That, Town'; 元気RING RING Genki RING RING; おきゃん女学院・学院紹介 Meet O-Kyan Girls' Academy;
  あやりんのお悩み解SHOW！ Ayarin SHOWs Them the Door!; デジタル握手会 digital handshakes.
- 迷わず行けよ。行けばわかるさ "Go, and do not waver. Go, and you will see." 出る前に負けること考える馬鹿いるかよ "What kinda
  moron thinks about losing before he's even in the ring!?" (Antonio Inoki quotes).
- メール: "email" in the story, its TIPS and outlines; "mail" in TT Phone (the function's name).
- Kidnapper's emails in ＜＞ are written in straight quotes (the game reads < > as a code).
- Detective: ぎゃふん uncle ("say uncle!" gag, TIP137); イタズラ心 mischievous impulse; お台場16号埋立地 Odaiba Landfill No. 16;
  衆院予算委員会 Lower House Budget Committee; 高山予算委員長 Committee Chairman Takayama; カードキー key card; 文集 class
  anthology; 着ぐるみ mascot costume (cat costume for Hina); 妙な連中 weirdos; そういう関係 that kind of relationship; 事前に撮って
  おいた recorded in advance; 塩酸 hydrochloric acid; 本庁第一機動隊 HQ's First Riot Unit; 全日本電力ビル All Japan Electric
  Building; 配電設備 power distribution unit; 別人 someone else; タイムトラベラーの力 a time traveler's power; 刑事さん (Yuri)
  Detective; 弟や母さんを守れるような強い男 "a strong man, one who can protect my brother and Mom"; 強く生きてくれ "Be Strong
  and Live" (ending title); 正義を貫き通す (Sawaki to Kamiya) see your own justice through to the end.
- Newscaster: 真実と自分の命なら、真実の方が重い "Between the truth and your own life, the truth weighs more"; 前向き
  forward-looking (pun with "My profile's my bad side"); オワコン dead content (short for "finished content"); うめえ棒 Umee-bo;
  迷探偵・雛 Hina, Defective Detective; 望むところです "Bring it on!"; 内通者 mole; 取材車 news van; 資料室 archive room; 元研究員・
  Aさん A-san; 『ロストホールの真実』 'The Truth About the Lost Hole'; 緊急節電要請 emergency power-saving request; 電力統制
  プログラム power control program; 日本経済連盟 Japan Economic Federation; 経済産業政策局 Industrial Policy Bureau; 鴨志田晴久
  Haruhisa Kamoshida, 富塚清重 Kiyoshige Tomizuka, 北原徳一 Tokuichi Kitahara, 吉川健次郎 Kenjiro Yoshikawa, 緒方重時 Shigetoki Ogata.
- Student: ぬいぐるみ stuffed toy; 最深部 deepest level; 地下研究室 underground lab; 赤いビデオ red videotape; 部員の問題は科学部全体の問題
  "One member's problem is the whole Science Club's problem"; 厚焼き玉子 rolled omelet; 量子的結合 quantum coupling; 因果律 causality,
  因果律の破れ violation of causality; 墓穴を掘る digging my own grave; 笑いのセンスがない no sense of humor; 眼鏡の上からマスク mask over
  glasses; 緊急事態発生マニュアル Emergency Response Manual; 電波統制 radio wave controls, 通信阻害電波 / ジャミング電波 jamming signal;
  クリアランス・レベル3 Clearance Level 3; 諦めるの？ Are you giving up?; もう聞いているよ I've already heard it; 幹部 officer, 幹部候補
  officer candidate; 偽りの世界 false world; 新しい時間 a new time; 囮 decoy; 対外諜報機関 foreign intelligence.
- Con artist: 静脈認証 vein authentication; 籠の中の鳥 birds in a cage; 干渉電波(ノイズ)除去プログラム noise removal program; パイ中間子
  pi meson; 時空歪曲 spacetime distortion; 神の見えざる手 the invisible hand of God; あみだくじ ladder lottery; ダミー dummy;
  救命胴衣 life preserver (Back to the Future quote); 24倍 24 times; カタギの男 honest, upright man; 俺のケーキ my cake; キャ Eek;
  僕がやってみる I'll give it a try; アンカー機能 anchor function; 射撃自由地域 free-fire zone; 執行行動基準 rules of engagement;
  ドクター (Shinohara) the Doctor, ドク Doc; 晒す lay oneself bare; 人形 puppet.
- Ressenti: 大山/太山/天山/犬山 Oyama / Futoyama / Tenzan / Inuyama; がける/かけゐ/かげる/かける Gakeru / Kakewi / Kageru / Kakeru;
  リアルライスヒーロー/リアルワイフヒーロー/リア充ライフヒーロー Real Rice Hero / Real Wife Hero / Real High Life Hero; 自警囚/自爆団/自誉団/
  自警団 (quiz) self-sentenced squad / self-destruct squad / self-adoration squad / self-defense squad (elsewhere 自警団 neighborhood
  watch); 紅白 the Kohaku; おばさん auntie; ルサンチエルボー Ressenti Elbow; 額に肉 'meat' on his forehead; ヤマさん Yama-san; 新たな力 my
  new power; 熱い気持ち burning heart; 自主性を重んじるヒーロー hero who respects people's autonomy; ちょっとしたイタズラ a harmless little
  prank; ドクロの一味 one of the skulls; 違うんだ "N-No, it's not like that" (TIP328 puns on Schumann); その手 "You'd have me dirty
  those hands?" (TIP225 jokes about it); エトランゼ Etrangere; フランスの外人部隊 French Foreign Legion; 戦闘工兵 combat engineer; ヒーロー君
  Hero-kun, ヒーローさん Hero-san, ルサンチさん Ressenti-san; 正義が俺を呼んでるぜ！ "Justice is calling my name!"; 会えない時間が愛育てる "The
  time apart is what makes love grow"; カモーーンッ！！ "COME OOON!!"; そのもしや exactly what you're thinking; 待っていたぞ I was waiting;
  名前に☆ ☆ in my name; 生け贄ヒーロー Sacrificial Hero; 世紀の対決 Duel of the Century; なれたかな……星に…… "Did I become... a star...?"
- Hayami slips into Kansai dialect: folksy "ain't / y'all / ya" for those lines only.
- Calls: 物質と情報の時間跳躍に関する考察 'A Study on the Time Leap of Matter and Information'; 量子コンピュータ quantum computer; キューブ
  サット CubeSat; 高校生科学コンクール high school science contest, 最優秀賞 grand prize; 甲斐美命 Mikoto Kai; 『タイムスケープ』 'Timescape' (Gregory
  Benford); 七夕祭り Tanabata Festival, 短冊 wish strip, 笹 bamboo, 浴衣 yukata; 天の川 Milky Way; 河川敷 riverbank; 携帯端末 handset;
  彦星 / 織姫 Hikoboshi / Orihime; 振袖 furisode; 初日の出 first sunrise; 年越しそば New Year's Eve soba; ツィオルコフスキー Tsiolkovsky,
  『地球は人類の揺りかごだ』 'Earth is the cradle of humanity'; 静止軌道 geostationary orbit; ムカデ砲 multi-charge gun; ローンチ・リング
  Launch Ring; スリンガトロン Slingatron; ソーラーセイル solar sail; バサード・ラムジェット Bussard ramjet; ソユーズ Soyuz; セミョールカ
  Semyorka; ジョン・タイター John Titor; リング特異点 ring singularity; カー＝ニューマン・ブラックホール Kerr-Newman black hole (joke
  ツタンカーメンホール "Tutankhamun hole"); フラックス・キャパシター flux capacitor; ウラシマ効果 Urashima effect, 竜宮城 Dragon Palace;
  柴野拓美 Takumi Shibano; キップ・ソーン Kip Thorne; エキゾチック物質 exotic matter; どこでもドア Anywhere Door, 通りぬけフープ Pass Loop;
  宇宙ひも cosmic string; 親殺しのパラドックス grandfather paradox; マイケル・クライトン『タイムライン』 Michael Crichton, 'Timeline'.
- Menus: 裏話TIPS Secrets TIPS (the category name must fit 65 px); 初心者ガイド Beginner's Guide; キャプチャーモード Capture Mode;
  記録メディア storage media; クリアデータ clear data; 方向キー D-Pad; アナログパッド analog stick; 主人公 main character; 着せ替え機能 Dress Up
  feature; ヒストリーモード History Mode; タイムスキップ Time Skip; ～の場合 The Case of ...; 操作説明 Controls; 再読 Reread, 再読ポイント reread
  point; 解除 lifted; 番号順 By Number; 五十音順 By Name; 既読のみ Read Only; データインストール Data Install; 第N話予告 Episode N Preview.
- Captions: 笑い待ち Waiting for laughs; 警視庁 Tokyo Police; 派遣OL Temp Office Worker; 恋愛ゲームマニア Dating Game Fanatic; アイドル愛好家
  Idol Enthusiast; 興行会社トリプルE代表 Head of Triple E Promotions; 専務 Managing Director; ネットリークス代表 Netleaks Representative;
  稼働試験中 TEST RUN IN PROGRESS; 緊急退避通告 EVACUATION NOTICE.
- Phone: 発信中 Dialing, 着信中 Incoming; 時間間通信プロトコル cross-time communication protocol; ボイス文字変換 Voice-to-Text; させかえる Dress
  Up; 返信完了 Reply Sent; ローレンツ方程式 Lorenz equations, ローレンツ・アトラクタ Lorenz attractor; 決定論的非周期な流れ Deterministic
  Nonperiodic Flow; 航空宇宙工学科 Department of Aerospace Engineering; 時差調整機能 Time Gap Adjustment; 時間スキップ機能 Time Skip function;
  ウェイト機能 Wait function; 通信先状態表示機能 Contact Status Display.
- Places and people on the phone: 三鷲市 Miwashi City; 三鷲恒星学園高校 Miwashi Kosei Academy High School (高等学校 in the article: Miwashi Kosei
  Academy High); 牛礼2丁目 Gyure 2-chome; 古都大学 Koto University; カフェ・トゥール・ビヨン Cafe Tourbillon; パフェ2002 Parfait 2002; 弓道場 archery
  hall; 雑貨屋さん gift shop; 梶野先生 Kajino-sensei, 斉藤先生 Saito-sensei; クミ / ナオ / ミク / 中尾君 / スティーブ Kumi / Nao / Miku /
  Nakao-kun / Steve; 副担任 assistant homeroom teacher; 宇宙の日 Space Day; 毛利さん Mohri-san; ペットボトルロケット bottle rocket; マルキュー
  Shibuya 109; “ミライノウタニノセ” "Riding on a Song of the Future"; タラフク! Tarafuku!; パッパクッド Pappacood; 平成、珍豪傑百選 100 Oddball
  Heroes of Heisei; 既視感 deja vu; 時間連続帯 time continuum. The diary never gives the caller's sex: アイツ "my caller / they".
- TIPS (3): 監視ルーム surveillance room; 報道のファイブ 'Five for News'; ファイブまつり2031 'Five Festival 2031'; 朝からすまんかった 'Sorry It's So
  Early'; いただき！ 隣の晩ご飯 'Dig In! The Neighbors' Dinner'; 百合華様語録 'The Sayings of Yurika-sama'; 粋なジョーク集 'The Classy Joke
  Collection'; 金満戦隊セレブンジャー 'Moneybags Sentai Celebranger'; 少年ハイジャンプ 'Shonen High Jump'; ヒーロー×ヒーロー 'Hero x Hero';
  ルサンチモービル 'Ressentimobile'; 犬山史郎 Shiro Inuyama, 犬山病院 Inuyama Hospital; 葉月みどり Midori Hazuki; 重力波研究室 Gravitational Wave
  Laboratory; ムエタイトーキョー 'Muay Thai Tokyo'; ボイスBLO 'Voice BLO'; 俺たちの妹 Our Little Sister; 真智姐 Big Sis Machi; 奇蹟の春 'Miracle
  Spring'; 清楚、可憐、時々おきゃん 'Pure, Pretty, and at Times a Tomboy'.
- Credits: 白土晴一 Seiichi Shirato (the game's ruby reads しらと); 倉狩健一 Kenichi Kurakari (the opening movie prints it); （50音順） (In Japanese
  alphabetical order).
- Words drawn into pictures only: うどんはおかず Udon Is a Side Dish; しゅんすけ Shunsuke; K村君 K-mura; セール警報 Sale Alert; 緑ヶ丘高校A Midorigaoka High A;
  欧州原子核研究機構 CERN; 永田町 Nagatacho; 特命相 Minister; 前川敦美 Atsumi Maekawa; 鈴宮ハルク Hulk Suzumiya; グラップラー河合 Grappler Kawai;
  即身仏ダイエット Living-Mummy Diet; 桃尻体操 Peach-Butt Workout; 事象の地平線 Event Horizon; 光円錐 Light Cone; 時間的領域 Timelike Region;
  空間的領域 Spacelike Region; 加速空洞 Accelerating Cavity; 陽電子源 Positron Source.
- TT Phone: twin calls differ on purpose: まこと in the Japanese stays Makoto, みこと stays Mikoto, also in the player's choices.
