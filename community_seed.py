"""公開料理社群經驗摘要（Seasoned Advice）。

自行以繁體中文整理公開討論的料理技巧，非逐字翻譯、實測或成功率調查。
來源為可追溯的討論連結，未匯入外部投票、個資或虛構時間。
欄位：相關料理、問題、可能原因、建議、食材／技術標籤、來源路徑、原討論主題。
相關料理是本系統的索引分類，不表示原討論使用本系統的食譜。
"""
BASE_URL = "https://cooking.stackexchange.com/questions/"
PUBLIC_SOURCE = "公開社群整理"
PUBLIC_CASES = [
    ("蛋炒飯","炒飯濕黏、米粒結團","米種及熟飯表面水分會影響米粒分離程度。","選擇較適合粒粒分明口感的米，使用妥善保存的熟飯，散開飯粒再炒。","白飯,雞蛋,炒飯,結團","18202/what-kind-of-rice-should-i-use-for-frying/18203","What kind of rice should I use for frying?"),
    ("蛋炒飯","炒飯配料與米飯黏成一團","飯與其他配料水分、加入時機不同。","先將熟飯鬆開，視情況分開處理配料，再合炒；不要一次塞滿鍋。","白飯,雞蛋,洋蔥,炒飯","47610/how-can-i-improve-my-fried-rice/48873","How can I improve my fried rice?"),
    ("蛋炒飯","炒飯加完醬料後變得濕軟","一次加入較多液體調味，米飯吸水。","液體醬料少量分次加入，先觀察米飯狀態再補調味。","白飯,醬油,炒飯,濕黏","6010/how-can-i-make-chinese-fried-rice-like-they-do-on-the-east-coast/55673","How can I make Chinese fried rice like they do on the east coast?"),
    ("白飯","米飯煮得過軟或糊爛","不同米種吸水量不同，用水過多也會造成口感過軟。","依米種、鍋具與包裝建議量米和水，記錄下次需要調整的比例。","白米,白飯,水,煮飯,比例","44030/why-is-cooking-rice-so-complicated","Why is cooking rice so complicated?"),
    ("番茄蔬菜義大利麵","番茄醬汁太水，無法附著在麵上","番茄釋出水分，醬汁濃縮程度不足。","先讓醬汁適度收汁，攪拌避免黏鍋，再與麵混合。注意收汁後鹹度可能升高。","番茄,義大利麵,醬汁,收汁","14821/my-tomato-sauce-is-very-watery","My tomato sauce is very watery"),
    ("泰式咖哩","椰奶咖哩太稀","醬汁水分比例高；連同肉菜久煮可能影響口感。","可先單獨調整椰奶醬汁的濃度，再加入其他配料，避免為了收汁而過度煮配料。","椰奶,咖哩粉,咖哩,醬汁,收汁","7330/how-to-thicken-thai-curry","How to thicken Thai curry?"),
    ("泰式咖哩","缺少椰奶，想找替代食材","椰奶同時提供脂肪、液體與椰香，沒有完全等效的替代品。","部分咖哩醬汁可考慮鮮奶油等乳製品並調整濃度，但風味不同；需確認乳類過敏與飲食限制。","椰奶,鮮奶油,咖哩,食材替代","24578/what-would-be-a-good-substitute-for-coconut-milk-in-curry-sauces","What would be a good substitute for coconut milk in curry sauces?"),
    ("椰奶醬汁","椰子風味不明顯","椰奶、濃椰漿及甜味椰子製品的濃度與成分不同。","檢查包裝成分及配方用途，若需加強椰香可考慮無糖濃椰漿，並重調液體比例。","椰奶,椰漿,醬汁,風味","44391/why-does-my-coconut-sauce-lack-a-strong-coconut-taste/125220","Why does my coconut sauce lack a strong coconut taste?"),
    ("炒蛋","炒蛋口感偏硬不蓬鬆","加熱過強會較快使蛋凝固而縮緊。","用較溫和的火力，留意凝固速度並適時翻拌，避免在鍋內繼續過度加熱；仍須充分煮熟。","雞蛋,炒蛋,火候,口感","14678/what-can-i-do-to-make-beaten-egg-puffier-and-fluffier/14682","What can I do to make beaten egg puffier and fluffier?"),
    ("蔥花煎蛋","煎蛋黏鍋，翻面時破掉","鍋面油脂分布不均或鍋具狀態會影響脫離。","使用適合煎蛋的鍋具，將油均勻分布於接觸面，再觀察蛋的凝固狀態翻面。","雞蛋,油,煎蛋,黏鍋","74242/cant-make-an-omelette-in-my-all-clad-pan-because-of-sticking/74258","Can't make an omelette in my All-Clad pan because of sticking"),
    ("海綿蛋糕","蛋糕中央塌陷","液體與乾料比例失衡，或蛋糕中心尚未形成穩定結構。","依配方秤量材料，檢查中心是否完全烤熟及定型，記錄烤箱條件與配方。","雞蛋,麵粉,糖,蛋糕,塌陷,烘焙","41406/what-causes-a-cake-to-sink-in-the-center/41574","What causes a cake to sink in the center?"),
    ("海綿蛋糕","蛋糕外層很快變硬但中間塌陷","烤箱實際溫度可能偏高，造成外部與中心受熱不同步。","先核對配方設定，以烤箱溫度計確認實際溫度；避免只因外表上色就判定完成。","雞蛋,麵粉,蛋糕,烤箱,塌陷","60136/my-cakes-all-sink-in-the-center","My cakes all sink in the center"),
    ("海綿蛋糕","蛋白霜打不挺","油脂或蛋黃殘留可能妨礙蛋白形成穩定泡沫。","分離蛋白時避免混入蛋黃，使用乾淨無油的玻璃或金屬容器與打蛋工具。","雞蛋,蛋白,打發,蛋糕","66572/egg-whites-wont-stiffen/66575","Egg whites won't stiffen"),
    ("奶油餅乾","奶油餅乾進烤箱後過度攤開","麵糰中的油脂在結構定型前迅速融化。","依配方控制奶油與麵糰溫度，必要時先冷藏麵糰並預熱烤箱。","奶油,麵粉,糖,餅乾,攤開","880/what-determines-the-shape-holding-ability-of-cookies?noredirect=1","What determines the shape holding ability of cookies?"),
    ("奶油餅乾","餅乾出油且形狀扁平","奶油狀態與配方要求不一致，可能改變攪拌及烘烤時的結構。","核對奶油是需要軟化、冷藏或融化，並依配方控制比例，不隨意替換。","奶油,麵粉,餅乾,出油","122112/what-went-wrong-with-my-choco-chip-cookies/122115","What went wrong with my choco chip cookies?"),
    ("原味鬆餅","鬆餅或麵糊成品偏韌","麵粉與液體混合後過度攪拌，可能使麵筋發展較多。","以配方要求的攪拌程度為準，乾濕材料剛混合時就觀察，不必刻意攪到完全無小顆粒。","麵粉,牛奶,雞蛋,麵糊,攪拌","115722/making-how-much-batter-will-result-in-over-mixing","Making how much batter will result in over mixing?"),
    ("原味鬆餅","鬆餅麵糊出現奶油小塊","融化奶油遇到冷液體可能重新凝固。","依配方調整材料的混合順序及溫度；含化學膨鬆劑的麵糊不應任意延長靜置。","奶油,牛奶,麵粉,泡打粉,鬆餅","89972/melted-butter-or-not-for-pancake-batter","Melted butter or not for pancake batter?"),
    ("原味鬆餅","每片鬆餅厚薄、大小不一致","每次倒入的麵糊量及分布不一致。","以固定容量的勺子分配麵糊，注意流動性和鍋面分布，逐片調整。","麵粉,牛奶,雞蛋,麵糊,鬆餅","125495/spreading-out-super-thin-pan-cake-batter","Spreading out super thin pancake batter"),
    ("發酵麵包","麵糰沒有明顯膨脹","酵母活性或酵母種類可能與配方要求不符。","下次確認酵母期限、種類與配方；對尚在適當處理階段的麵糰，可依配方判斷是否重做或重新混入有效酵母。","高筋麵粉,酵母,麵包,發酵","123007/can-i-add-new-yeast-to-a-dough-i-made-with-dead-yeast","Can I add new yeast to a dough I made with dead yeast?"),
    ("發酵麵包","麵包第二次發酵不起來","第一次發酵過久或發酵條件不適合，麵糰結構可能受影響。","記錄麵糰溫度與體積變化，依麵糰狀態判斷發酵進度，而非完全依固定時間。","高筋麵粉,酵母,麵包,發酵","52042/my-french-bread-dough-did-not-rise-on-the-second-rise-after-forming-the-loaves","My French bread dough did not rise on the second rise after forming the loaves"),
    ("蒜香義大利麵","蒜末炒焦、醬汁有苦味","蒜末體積小，在高溫下容易迅速過度上色。","調低火力、縮短蒜末單獨加熱的時間，依食譜安排加入時機。","蒜頭,義大利麵,炒菜,焦苦","38230/confused-about-the-addition-of-garlic/38231","Confused about the addition of garlic"),
    ("蔬菜湯","湯底蒜味焦苦，蔬菜熟度不均","洋蔥、紅蘿蔔與蒜頭的加熱時間需求不同。","先處理需要較長加熱的蔬菜，蒜頭接近加入湯液前再炒香。","洋蔥,紅蘿蔔,蒜頭,高湯,蔬菜湯","49241/what-order-should-i-add-ingredients-when-making-soup/49267","What order should I add ingredients when making soup?"),
    ("蔬菜湯","燉煮後湯太鹹","水分蒸發會使原本加入的鹽分更加集中。","先保守調味，待湯汁接近完成再試味並逐量調整。","高湯,鹽,蔬菜湯,過鹹,收汁","51709/is-there-a-reason-to-not-add-salt-when-making-a-soup","Is there a reason to not add salt when making a soup?"),
    ("奶油炒菇","炒菇出水多，表面沒有上色","鍋內食材太密集，水分較難快速蒸發。","視鍋具大小分批炒菇，讓菇類有空間與鍋面接觸，再依需求調味。","菇類,奶油,炒菇,出水,上色","1365/crispy-stir-fried-mushrooms/1372","Crispy stir-fried mushrooms"),
    ("奶油炒菇","菇類一炒就出水，口感不佳","菇類本身含水；出水不一定代表料理失敗。","可以先讓水分釋出並蒸發，待鍋面水分減少後再觀察上色程度。","菇類,炒菇,水分,口感","27713/how-to-properly-saut%C3%A9-mushrooms-so-that-they-dont-release-water/27715","How to properly sauté mushrooms so that they don't release water?"),
    ("蔥燒豆腐","豆腐味道只停留在表面","豆腐種類、含水量與醬汁接觸方式會影響風味。","若使用板豆腐等適合的種類，可先適度壓出水分，切成合適大小再以醬汁調味。","豆腐,醬油,醃製,入味","125326/how-to-get-tofu-to-absorb-flavour/125332","How to get tofu to absorb flavour?"),
    ("青椒炒牛肉","炒牛肉口感韌、難咬斷","肉的纖維切向與片狀厚度會影響口感。","觀察肌肉纖維方向，逆紋切成適合炒菜的薄片，依厚度調整加熱。","牛肉,青椒,逆紋切,口感","45603/cooking-beef-for-pepper-steak/45606","Cooking beef for pepper steak"),
    ("咖哩豬絞肉義大利麵","絞肉炒成大塊，不易與醬汁混合","絞肉加熱時蛋白質凝固，較晚才弄散會更難處理。","入鍋後趁絞肉尚未形成大團時用鍋鏟分散，接著充分煮熟。原討論為禽類絞肉，技巧僅供轉用。","豬絞肉,牛絞肉,雞肉,絞肉,義大利麵","43573/how-do-i-keep-ground-turkey-or-chicken-from-clumping-when-i-cook-it","How do I keep ground turkey or chicken from clumping when I cook it?"),
    ("勾芡醬汁","加入澱粉勾芡後濃度不如預期","醬汁成分、溫度及長時間加熱可能影響澱粉的增稠效果。","依醬汁用途選擇勾芡或收汁；確認使用澱粉與配方一致，勿假設任何醬汁都適用同一比例。","玉米粉,水,醬汁,勾芡","44435/when-should-i-not-use-a-cornstarch-slurry","When should I not use a cornstarch slurry?"),
    ("豆豉炒蔬菜","豆豉醬炒菜太鹹","發酵豆豉與現成調味醬可能已含大量鹽分。","減少高鹽調味醬用量，避免再大量加醬油，完成前逐量調整風味。","豆豉,醬油,蔬菜,過鹹","77871/how-to-make-less-salty-fermented-black-bean-stir-fry/77899","How to make less salty fermented black bean stir fry?"),
    ("蔬菜炒麵","麵條結團、蔬菜混合不均","麵條相互黏附，或一次混入太多配料。","先依麵條種類適當鬆散麵條，分批混合配料並翻拌。不同麵類的處理方式不完全相同。","麵條,洋蔥,高麗菜,炒麵,結團","128097/how-to-evenly-mix-stir-fried-vegetables-with-noodles/128099","How to evenly mix stir-fried vegetables with noodles?"),
    ("炒蔬菜","蔬菜有些焦掉、有些還沒熟","食材切塊尺寸、鍋面熱度及接觸時間不平均。","切成相近且符合蔬菜特性的大小，烹煮時適度翻動，依耐熱程度安排下鍋順序。","洋蔥,紅蘿蔔,高麗菜,炒菜,熟度","65659/what-is-the-reason-my-veggies-cook-unevenly/65660","What is the reason my veggies cook unevenly?"),
    ("煎雞胸肉","雞肉厚薄不均，熟度不一致","不同片的厚度會造成中心與外部加熱速度不一致。","依料理需求將雞肉整理為較均勻的厚度，分別確認充分煮熟。不能只看外觀判斷安全。","雞胸肉,雞肉,切片,火候","77753/how-does-the-way-chicken-is-cut-affect-the-taste-if-at-all","How does the way chicken is cut affect the taste, if at all?"),
    ("巧克力醬","融化巧克力突然變成顆粒狀","少量水分混入熔融巧克力可能造成結塊。","避免蒸氣及水滴進入容器；若改做醬汁，可依配方補適量液體調整，但不能直接視為原本適用的巧克力外殼。","巧克力,水,烘焙,結塊","1854/what-to-do-with-seized-split-chocolate/116747","What to do with seized/split chocolate?"),
    ("馬鈴薯泥","馬鈴薯泥不夠細滑","未均勻壓碎的薯塊和處理方式會影響質地。","在馬鈴薯仍溫熱時使用合適壓泥器或過篩，再依配方混合其他材料。","馬鈴薯,奶油,牛奶,壓泥,口感","4495/how-can-i-make-a-silky-smooth-rich-mash/4522","How can I make a silky smooth rich mash?"),
    ("炒蔬菜","冷凍蔬菜下鍋後大量出水","冷凍食材使鍋溫下降，釋出水分後不易快速蒸發。","使用合適鍋具並減少每批下鍋量，觀察水分與火力，避免過度擁擠。","冷凍蔬菜,蔬菜,炒菜,出水","80988/how-to-stir-fry-frozen-veggies","How to stir fry frozen veggies?"),
]
