"""SmartCook AI：資料庫、推薦、檢索與回饋。"""
import math
import os
import re
import sqlite3
import unicodedata
from collections import defaultdict
from contextlib import contextmanager
from datetime import date
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from data_seed import RECIPES, CASES
from community_seed import BASE_URL, PUBLIC_CASES, PUBLIC_SOURCE

DB = Path(os.environ.get("SMARTCOOK_DB", Path(__file__).with_name("cooking.db")))
GROUPS = {
    "蛋奶": "雞蛋,牛奶,鮮奶油,奶油,起司,無糖豆漿",
    "肉類與海鮮": "雞肉,雞胸肉,雞腿肉,豬肉,豬絞肉,牛肉,牛絞肉,魚肉,蝦仁",
    "蔬菜與菇類": "洋蔥,高麗菜,紅蘿蔔,馬鈴薯,番茄,蔥,蒜頭,青椒,菇類,地瓜,青江菜,菠菜",
    "主食與麵粉": "白飯,白米,義大利麵,麵條,吐司,燕麥,麵粉,低筋麵粉,高筋麵粉",
    "水果與豆製品": "香蕉,蘋果,檸檬,豆腐,豆乾",
    "調味與其他": "油,水,糖,鹽,醬油,味噌,咖哩塊,豆瓣醬,番茄醬,泡打粉,味醂,高湯,蜂蜜",
}
ALIASES = {
    "雞蛋": ("蛋","雞蛋","雞卵"),
    "白飯": ("白飯","熟飯","米飯","隔夜飯"),
    "白米": ("白米","生米","米"),
    "豬絞肉": ("豬絞肉","豬肉末","豬肉碎","豬肉絞肉","豬肉沫"),
    "牛絞肉": ("牛絞肉","牛肉末"),
    "義大利麵": ("義大利麵","意大利麵","義大利面","意大利面","義粉","spaghetti","pasta"),
    "番茄": ("番茄","蕃茄","西紅柿"),
    "紅蘿蔔": ("紅蘿蔔","胡蘿蔔","紅蘿卜"),
    "馬鈴薯": ("馬鈴薯","土豆"),
    "玉米粉": ("玉米粉","玉米澱粉"),
    "奶油": ("奶油","黃油","butter"),
    "牛奶": ("牛奶","鮮奶"),
    "蔥": ("蔥","青蔥","蔥花","香蔥"),
    "蒜頭": ("蒜頭","大蒜","蒜"),
    "油": ("油","食用油","植物油"),
    "高麗菜": ("高麗菜","包心菜","捲心菜"),
    "咖哩塊": ("咖哩塊","咖喱塊"),
    "菇類": ("菇類","蘑菇","香菇","鴻喜菇"),
    "椰奶": ("椰奶","椰子奶","coconut milk"),
    "咖哩粉": ("咖哩粉","咖喱粉"),
    "麵粉": ("麵粉","面粉"),
}
ALIAS_MAP = {alias.casefold(): name for name, aliases in ALIASES.items() for alias in aliases}
SUBSTITUTES = {
    "奶油":"一般煎炒可考慮植物油，烘焙需要依用途調整，不能假設完全等量。",
    "牛奶":"部分料理可使用無糖豆漿，但須考慮風味、蛋白質與過敏原。",
    "鮮奶油":"依用途區分。醬汁可考慮其他乳製品；打發鮮奶油不可直接等量替換。",
    "雞蛋":"依黏合、乳化或打發用途選擇替代方式，不能以單一材料通用替代。",
    "味醂":"可依用途少量加入糖、水調整甜味，風味不完全相同。",
    "洋蔥":"部分炒菜可改用蔥白，風味與甜度會不同。",
    "白飯":"可考慮其他已煮熟且妥善保存的穀類，口感不同。",
    "番茄":"醬汁可依配方採用無額外調味的番茄罐頭。",
    "麵粉":"需依食譜用途選擇筋度，不建議一律等量替代。",
    "咖哩塊":"咖哩粉、油脂、增稠材料與水可以另調醬汁，但比例需依配方。",
    "糖":"依料理用途逐量調整，烘焙的結構可能會改變。",
    "高湯":"可用水並重新調味，風味可能較淡。",
}
FORMULAS = {
    "原味鬆餅":{"麵粉":(100,"g"),"雞蛋":(1,"顆"),"牛奶":(120,"ml"),"泡打粉":(4,"g"),"糖":(15,"g")},
    "海綿蛋糕":{"麵粉":(90,"g"),"雞蛋":(3,"顆"),"糖":(75,"g")},
    "奶油餅乾":{"麵粉":(150,"g"),"奶油":(100,"g"),"糖":(50,"g"),"雞蛋":(.5,"顆")},
    "蒸蛋":{"雞蛋":(2,"顆"),"水":(150,"ml")},
    "法式吐司":{"吐司":(2,"片"),"雞蛋":(1,"顆"),"牛奶":(50,"ml"),"奶油":(10,"g")},
}
TABLES = {"recipes","cases","meta","custom_ingredients","pantry","journal","favorites","api_usage","case_votes"}
SOURCES = {"使用者回報","示範資料","測試資料"}
RETRIEVAL_SOURCES = {"示範資料", "使用者回報", PUBLIC_SOURCE}
CASE_WEIGHT = .8
RECIPE_WEIGHTS = (.6,.2,.2)

def normalize(value):
    value = unicodedata.normalize("NFKC", str(value)).strip()
    value = re.sub(r"\s+", " ", value)
    return ALIAS_MAP.get(value.casefold(), value)

def ingredients(value):
    if isinstance(value, str):
        value = re.split(r"[,，、;；\n]+", value)
    return list(dict.fromkeys(normalize(x) for x in value if str(x).strip()))

def dish_key(value):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(value))).casefold()

@contextmanager
def connect():
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB, timeout=15)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    try:
        with c:
            yield c
    finally:
        c.close()

def _column(c, table, name, definition):
    if name not in {row["name"] for row in c.execute(f"PRAGMA table_info({table})")}:
        c.execute(f"ALTER TABLE {table} ADD COLUMN {name} {definition}")

def init():
    """只追加表、欄位與示範資料；保留原資料，不覆寫原有食譜。"""
    with connect() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS recipes(id INTEGER PRIMARY KEY,name TEXT UNIQUE,ingredients TEXT,minutes INTEGER,level TEXT,steps TEXT,quantities TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS cases(id INTEGER PRIMARY KEY,recipe TEXT,outcome TEXT,problem TEXT,cause TEXT,advice TEXT,minutes INTEGER,likes INTEGER DEFAULT 0,dislikes INTEGER DEFAULT 0,source TEXT DEFAULT '使用者回報',tags TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS custom_ingredients(name TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS pantry(id INTEGER PRIMARY KEY,name TEXT,quantity REAL,unit TEXT,purchased TEXT,expiry TEXT);
        CREATE TABLE IF NOT EXISTS journal(id INTEGER PRIMARY KEY,recipe TEXT,outcome TEXT,notes TEXT,analysis TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS favorites(recipe TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS case_votes(case_id INTEGER,session_id TEXT,positive INTEGER,PRIMARY KEY(case_id,session_id));
        CREATE TABLE IF NOT EXISTS api_usage(id INTEGER PRIMARY KEY,request_id TEXT UNIQUE,feature TEXT,model TEXT,prompt_tokens INTEGER,completion_tokens INTEGER,total_tokens INTEGER,seconds REAL,case_count INTEGER,created TEXT DEFAULT CURRENT_TIMESTAMP);
        """)
        _column(c, "recipes", "quantities", "TEXT DEFAULT ''")
        _column(c, "cases", "tags", "TEXT DEFAULT ''")
        _column(c, "cases", "source", "TEXT DEFAULT '來源未確認'")
        _column(c, "cases", "likes", "INTEGER DEFAULT 0")
        _column(c, "cases", "dislikes", "INTEGER DEFAULT 0")
        _column(c, "cases", "source_url", "TEXT DEFAULT ''")
        _column(c, "cases", "source_title", "TEXT DEFAULT ''")
        if not c.execute("SELECT 1 FROM meta WHERE key='smartcook_complete_v2'").fetchone():
            for name, ing, minutes, level, steps, qty in RECIPES:
                if not c.execute("SELECT 1 FROM recipes WHERE name=?", (name,)).fetchone():
                    c.execute("INSERT INTO recipes(name,ingredients,minutes,level,steps,quantities) VALUES(?,?,?,?,?,?)", (name,ing,minutes,level,steps,qty))
            for name,outcome,problem,cause,advice,minutes,tags in CASES:
                # 避免較早版本的示範資料重複匯入。
                old = c.execute("SELECT id FROM cases WHERE recipe=? AND problem=? AND source='示範資料'", (name,problem)).fetchone()
                if old:
                    c.execute("UPDATE cases SET tags=? WHERE id=? AND COALESCE(tags,'')=''", (tags,old["id"]))
                else:
                    c.execute("INSERT INTO cases(recipe,outcome,problem,cause,advice,minutes,source,tags) VALUES(?,?,?,?,?,?,'示範資料',?)", (name,outcome,problem,cause,advice,minutes,tags))
            c.execute("INSERT INTO meta(key) VALUES('smartcook_complete_v2')")
        # 公開社群案例獨立匯入，不受舊版示範資料 seed 旗標影響。
        # 唯一討論連結作為識別；不覆蓋案例、本機投票或舊資料。
        for name, problem, cause, advice, tags, path, title in PUBLIC_CASES:
            url = BASE_URL + path
            if not c.execute("SELECT 1 FROM cases WHERE source=? AND source_url=?", (PUBLIC_SOURCE,url)).fetchone():
                c.execute("""INSERT INTO cases
                    (recipe,outcome,problem,cause,advice,minutes,source,tags,source_url,source_title)
                    VALUES (?,'經驗參考',?,?,?,NULL,?,?,?,?)""",
                    (name,problem,cause,advice,PUBLIC_SOURCE,tags,url,title))


def rows(table):
    if table not in TABLES:
        raise ValueError("不允許的資料表")
    with connect() as c:
        return [dict(r) for r in c.execute(f"SELECT * FROM {table}")]

def add_case(values, tags="", source="使用者回報"):
    name,outcome,problem,cause,advice,minutes = values
    if not all(str(x).strip() for x in (name,problem,cause,advice)) or outcome not in ("成功","失敗") or source not in SOURCES or not 1 <= int(minutes) <= 600:
        raise ValueError("請確認料理名稱、描述、結果及時間")
    with connect() as c:
        cursor = c.execute("INSERT INTO cases(recipe,outcome,problem,cause,advice,minutes,source,tags) VALUES(?,?,?,?,?,?,?,?)",
                           (str(name).strip(),outcome,str(problem).strip(),str(cause).strip(),str(advice).strip(),int(minutes),source,",".join(ingredients(tags))))
        return cursor.lastrowid

def delete_test_case(cid):
    with connect() as c:
        found = c.execute("SELECT 1 FROM cases WHERE id=? AND source='測試資料'", (cid,)).fetchone()
        if found:
            c.execute("DELETE FROM case_votes WHERE case_id=?", (cid,))
            c.execute("DELETE FROM cases WHERE id=?", (cid,))
        return bool(found)

def vote(cid, positive, session_id=None):
    col = "likes" if positive else "dislikes"
    with connect() as c:
        if not c.execute("SELECT 1 FROM cases WHERE id=?", (cid,)).fetchone():
            return False
        if session_id is not None:
            cursor = c.execute("INSERT OR IGNORE INTO case_votes VALUES(?,?,?)", (cid,session_id,int(positive)))
            if cursor.rowcount == 0:
                return False
        c.execute(f"UPDATE cases SET {col}=COALESCE({col},0)+1 WHERE id=?", (cid,))
        return True

def _texts(cases):
    return [" ".join(str(c.get(x) or "") for x in ("recipe","tags","problem","cause","advice")) for c in cases]

def _similarities(query, docs):
    if not docs or not query.strip():
        return [0.0]*len(docs)
    try:
        v = TfidfVectorizer(analyzer="char", ngram_range=(2,3), sublinear_tf=True)
        matrix = v.fit_transform(docs)
        q = v.transform([query])
        return cosine_similarity(q,matrix).ravel().tolist()
    except ValueError:  # 空字彙
        return [0.0]*len(docs)

def helpfulness(c):
    l,d = max(0,int(c.get("likes") or 0)),max(0,int(c.get("dislikes") or 0))
    return (l+1)/(l+d+2)

def _rank(c, similarity, reason, weighted=True):
    s = float(max(0,min(1,similarity)))
    h = helpfulness(c)
    return dict(c, similarity=s, helpfulness=h,
                score=CASE_WEIGHT*s+(1-CASE_WEIGHT)*h if weighted else s,
                match_reason=reason)

def retrieve(query, k=3, weighted=True, recipe=None, include_test=False, include_demo=True):
    """問題診斷：優先同名相關案例，不足 k 筆時以相關跨料理技巧補充。"""
    if not str(query).strip() or k <= 0:
        return []
    allowed = RETRIEVAL_SOURCES | ({"測試資料"} if include_test else set())
    if not include_demo: allowed.discard("示範資料")
    cases = [c for c in rows("cases") if c.get("source") in allowed]
    sims = _similarities(str(query), _texts(cases))
    ranked = []
    for c,s in zip(cases,sims):
        if s < .08: continue
        same = bool(recipe and dish_key(c["recipe"]) == dish_key(recipe))
        reason = "相同料理分類＋文字特徵" if same else "文字特徵相關（可能不同料理）"
        ranked.append(dict(_rank(c,s,reason,weighted),same_recipe=same))
    return sorted(ranked,key=lambda c:(c["same_recipe"],c["score"],c["similarity"],c["id"]),reverse=True)[:k]

def _matches(have, need):
    # 雞胸肉、雞腿肉等可符合泛稱雞肉，反向不可假設；麵粉同理。
    parents={"雞胸肉":"雞肉","雞腿肉":"雞肉","豬絞肉":"豬肉","牛絞肉":"牛肉","低筋麵粉":"麵粉","高筋麵粉":"麵粉"}
    return {n for n in need if n in have or any(parents.get(h)==n for h in have)}

def retrieve_for_recommendation(have, recommended=None, k=5, include_test=False, include_demo=True):
    """食譜推薦專用：候選料理名稱與食材交集作為關聯門檻。
    相關度 = 0.5*TF-IDF + 0.5*食材覆蓋率；同名候選料理設 0.5 下限。
    最後沿用 80% 關聯度 + 20% 群眾有用性，最多 k 筆。
    """
    have = set(ingredients(have))
    if not have or k <= 0:
        return []
    recommended = recommended or []
    names = {dish_key(r["name"] if isinstance(r,dict) else r) for r in recommended}
    all_recipes = {dish_key(r["name"]): r for r in rows("recipes")}
    allowed=RETRIEVAL_SOURCES | ({"測試資料"} if include_test else set())
    if not include_demo: allowed.discard("示範資料")
    cases=[c for c in rows("cases") if c.get("source") in allowed]
    docs=_texts(cases)
    public_food_tags = {x for value in GROUPS.values() for x in ingredients(value)}
    public_food_tags.update(x for r in all_recipes.values() for x in ingredients(r["ingredients"]))
    public_food_tags.update({"椰奶","椰漿","咖哩粉","酵母","玉米粉","豆豉","巧克力","冷凍蔬菜","蔬菜","蛋白"})
    query=" ".join(sorted(have))+" "+" ".join(r["name"] if isinstance(r,dict) else r for r in recommended)
    sims=_similarities(query,docs)
    ranked=[]
    # 短而通用的食材不單獨構成跨料理相關證據。
    generic={"水","油","鹽","糖","蔥","蒜頭","醬油"}
    for c,s in zip(cases,sims):
        name=dish_key(c["recipe"])
        tags=set(ingredients(c.get("tags") or ""))
        if c.get("source")==PUBLIC_SOURCE:
            tags.intersection_update(public_food_tags)
        if name in all_recipes and c.get("source")!=PUBLIC_SOURCE:
            tags.update(ingredients(all_recipes[name]["ingredients"]))
        # 舊版/新回報若未填標籤，從案例文字找現有食材及其別名。
        hay=" ".join(str(c.get(x) or "") for x in ("recipe","problem","cause","advice"))
        for h in have-generic:
            if len(h)>=2 and any(alias in hay for alias in ALIASES.get(h,(h,)) if len(alias)>=2):
                tags.add(h)
        matched=_matches(have,tags)
        same = name in names
        if not same and not (matched-generic):
            continue
        overlap=len(matched)/len(tags) if tags else 0
        relevance=.5*float(s)+.5*overlap
        if same: relevance=max(.5,relevance)
        if relevance < .08: continue
        reason=("候選料理分類同名" if same else "食材相關（不同料理時僅作技巧參考）")
        if matched: reason+="｜"+"、".join(sorted(matched))
        ranked.append(dict(_rank(c,relevance,reason),text_similarity=float(s),matched_ingredients=sorted(matched),ingredient_coverage=overlap,same_recipe=same))
    return sorted(ranked,key=lambda c:(c["score"],c["similarity"],c["id"]),reverse=True)[:k]

def stats(name):
    cs=[c for c in rows("cases") if dish_key(c["recipe"])==dish_key(name) and c["source"]=="使用者回報"]
    n=len(cs)
    return n, sum(c["outcome"]=="成功" for c in cs)/n if n else None, sum(c["minutes"] for c in cs)/n if n else None

def recommend(have,minutes,level="不限",strict_time=False):
    have=set(ingredients(have))
    if not have: return []
    cases_by=defaultdict(list)
    for c in rows("cases"):
        if c["source"]=="使用者回報": cases_by[dish_key(c["recipe"])].append(c)
    results=[]
    for r in rows("recipes"):
        if level!="不限" and r["level"]!=level: continue
        if not r["minutes"] or r["minutes"]<=0: continue
        if strict_time and r["minutes"]>minutes: continue
        need=set(ingredients(r["ingredients"]))
        if not need: continue
        matched=_matches(have,need)
        if not matched: continue  # 過濾完全不相符的食譜
        i=len(matched)/len(need)
        t=min(1,max(0,minutes)/r["minutes"])
        cs=cases_by[dish_key(r["name"])]
        success=sum(c["outcome"]=="成功" for c in cs)/len(cs) if cs else None
        score=.6*i+.2*t+.2*(success if success is not None else .5)
        results.append(dict(r,score=score,missing=sorted(need-matched),match=i,time_match=t,success_rate=success,report_count=len(cs)))
    return sorted(results,key=lambda r:(r["score"],r["match"],-r["minutes"],r["name"]),reverse=True)

def compare_ratio(name,amounts,anchor):
    ref=FORMULAS[name]
    scale=float(amounts[anchor])/ref[anchor][0]
    if not math.isfinite(scale) or scale<=0:
        raise ValueError("基準食材用量必須大於零")
    result=[]
    for item,(base,unit) in ref.items():
        expected=base*scale
        actual=float(amounts[item])
        if actual<0 or not math.isfinite(actual): raise ValueError("用量無效")
        result.append({"食材":item,"單位":unit,"等比例建議":round(expected,2),"目前用量":round(actual,2),"偏差 (%)":round(100*(actual/expected-1),1)})
    return result

def save_ingredients(names):
    with connect() as c:
        c.executemany("INSERT OR IGNORE INTO custom_ingredients(name) VALUES(?)", [(x,) for x in ingredients(names)])

def add_pantry(name,quantity,unit,purchased,expiry):
    purchased,expiry=date.fromisoformat(str(purchased)),date.fromisoformat(str(expiry))
    quantity=float(quantity)
    if not normalize(name) or not math.isfinite(quantity) or quantity<=0 or expiry<purchased:
        raise ValueError("請確認食材、數量及日期")
    with connect() as c:
        c.execute("INSERT INTO pantry(name,quantity,unit,purchased,expiry) VALUES(?,?,?,?,?)",(normalize(name),quantity,unit,purchased.isoformat(),expiry.isoformat()))

def update_pantry(cid,quantity):
    quantity=float(quantity)
    if not math.isfinite(quantity) or quantity<0: raise ValueError("數量無效")
    with connect() as c: c.execute("UPDATE pantry SET quantity=? WHERE id=?",(quantity,cid))

def remove_pantry(cid):
    with connect() as c: c.execute("DELETE FROM pantry WHERE id=?",(cid,))

def add_journal(recipe,outcome,notes,analysis=""):
    with connect() as c:
        c.execute("INSERT INTO journal(recipe,outcome,notes,analysis,created) VALUES(?,?,?,?,datetime('now','localtime'))",(recipe,outcome,notes,analysis))

def remove_journal(cid):
    with connect() as c: c.execute("DELETE FROM journal WHERE id=?",(cid,))

def favorite(name,enabled=True):
    with connect() as c:
        if enabled:
            if not c.execute("SELECT 1 FROM favorites WHERE recipe=?",(name,)).fetchone():
                c.execute("INSERT INTO favorites(recipe) VALUES(?)",(name,))
        else: c.execute("DELETE FROM favorites WHERE recipe=?",(name,))

def log_usage(request_id,feature,model,prompt,completion,total,seconds,case_count):
    with connect() as c:
        c.execute("INSERT OR IGNORE INTO api_usage(request_id,feature,model,prompt_tokens,completion_tokens,total_tokens,seconds,case_count,created) VALUES(?,?,?,?,?,?,?,?,datetime('now','localtime'))",
                  (request_id,feature,model,prompt,completion,total,float(seconds),case_count))

def usage_summary():
    items=rows("api_usage")
    return {"calls":len(items),"tokens":sum(x["total_tokens"] or 0 for x in items),
            "input":sum(x["prompt_tokens"] or 0 for x in items),"output":sum(x["completion_tokens"] or 0 for x in items),
            "unknown":sum(x["total_tokens"] is None for x in items)}
