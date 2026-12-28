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
| ビッグハンド | Big Hand | | terrorist officer; speaker label ビッグ: Big Hand | |
| リトルハンド | Little Hand | | | |
| セコンドハンド | Second Hand | | as on a clock | |
| 御手洗 | Mitarai | | job interviewer and shouting president | |
| 鈴川 | Suzukawa | | voice trainer, gigolo | |
| 甲斐 / 甲斐駿介 | Kai | | Shunsuke Kai, m | |
| スケルトン | Skeleton | | the terrorist leader | |
| 緒方 | Ogata | | Prime Minister | |
| 御法川 | Minorikawa | | journalist from 428 | |
| 田中 | Tanaka | | Yoshio Tanaka, m, 82, homeless veteran | |
| ピート | Pete | | nickname of Arbiter Petronius | |
| アービター・ペトロニウス | Arbiter Petronius | | android; the cat Petronius the Arbiter in The Door into Summer | |
| マコト / 里見まこと | Makoto | | TT Phone girl, Makoto Satomi, 2002 | |
| サトミ | Satomi | | | |
| マッハ / 青年マッハ | Mach | | 青年マッハ: Youth Mach | |
| マジコン / マジコンプレックス | Magicom | | マジコンプレックス: Magicom Plex | |
| あやりん | Ayarin | | idol | |
| 舞子タン | Maiko-tan | | dating-game girl | |
| 園田真智子 | Machiko Sonoda | | idol | |
| 樋口康子 | Yasuko Higuchi | | idol | |
| 保志乃なずな | Nazuna Hoshino | | idol | |
| マミ | Mami | | supermodel Mami Morisawa | |
| 白土 / 白土パティシエ | Shirado | | pastry chef; also a staff writer signing TIPS as 【白土】 | |
| イシイ | Ishii | | director Jiro Ishii, signs TIPS as 【イシイ】 | |
| ホイーラー | Wheeler | | | |
| ファインマン | Feynman | | | |
| アインシュタイン | Einstein | | | |
| エヴェレット | Everett | | | |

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
| 高重力場研究所 | High Gravity Field Laboratory | | | |
| 宇宙エレベーター | space elevator | | | |
| トリプルE | Triple E | | Enjo Emotion Entertainment | |
| ESS | ESS | | 捜査一課緊急出動班: Emergency Service Squad, First Investigation Division | |
| SIT | SIT | | | |
| SIF | SIF | | Special Intervention Force | |
| SP | SP | | security police, bodyguard | |
| 国家特殊事案対策本部 | National Special Incident Response Headquarters | | | |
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
| ジン | Jinn / jinn | | closed-loop object | |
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

チカヅイタラコロス -> COME CLOSE AND YOU DIE; チカヅクナ -> STAY AWAY; オマエハ何ヲ失ッタ？ -> WHAT DID YOU LOSE?
TIME LOCK, TIME STOP, CONTINUE, ENDLESS, HAPPY ENDLESS stay as they are. 自動分岐 -> Auto Branch.

## Decisions from earlier batches
