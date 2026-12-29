import os
import uuid
from datetime import date, timedelta

import pandas as pd
import streamlit as st

import core
from ai_service import request_ai

st.set_page_config(page_title="SmartCook AI",page_icon="🍳",layout="wide")
try:
    core.init()
except Exception as error:
    st.error(f"資料庫初始化失敗（{type(error).__name__}）。請先備份 cooking.db，確認舊版資料表是否相容。")
    st.stop()

PAGES = ["系統首頁","食譜推薦","食材替代","失敗原因分析","緊急補救","難度與成功率","經驗分享與評價",
         "食材比例分析","料理照片辨識","料理數據儀表板","智慧冰箱管理","個人料理紀錄","食譜收藏","API 使用紀錄","A/B 實驗比較"]

st.markdown("""
<style>
.block-container {max-width: 1180px; padding-top: 2rem;}
[data-testid="stMetricValue"] {font-variant-numeric: tabular-nums;}
[data-testid="stSidebar"] {border-right: 1px solid rgba(94,127,109,.20);}
</style>
""",unsafe_allow_html=True)

st.sidebar.title("🍳 SmartCook AI")
st.sidebar.caption("智慧料理輔助系統")
key=(st.sidebar.text_input("OpenAI API Key（選填）",type="password",help="也可設定 OPENAI_API_KEY 環境變數，不會存入 SQLite。").strip()
     or os.getenv("OPENAI_API_KEY","").strip())
model=st.sidebar.text_input("模型名稱",value=os.getenv("OPENAI_MODEL","gpt-4o-mini"))
st.sidebar.caption("已設定金鑰（尚未驗證）" if key else "本機模式・未設定金鑰")
page=st.sidebar.radio("功能",PAGES)
st.sidebar.divider()
side_usage=st.sidebar.empty()
def refresh_sidebar():
    u=core.usage_summary()
    with side_usage.container():
        st.caption(f"本機資料庫：{len(core.rows('recipes'))} 道食譜")
        st.caption(f"本機紀錄：{u['calls']} 次 API 回應｜{u['tokens']:,} 已知 Tokens")
refresh_sidebar()

if "session_id" not in st.session_state: st.session_state.session_id=uuid.uuid4().hex
if "ai_results" not in st.session_state: st.session_state.ai_results={}

# 回答保留於工作階段，切換功能或下載不重新請求 API。
def clear_result(slot):
    st.session_state.ai_results.pop(slot,None)

def run_ai(slot,feature,query,cases,photo=None,context=None):
    clear_result(slot)
    if not key:
        st.info("未設定 API Key，保留本機資料庫結果，沒有發送 API 請求。")
        return False
    with st.spinner("AI 正在分析料理資訊…"):
        try:
            result=request_ai(key,model,feature,query,cases,photo=photo,context=context)
        except Exception as exc:
            st.error(f"API 呼叫失敗（{type(exc).__name__}）。請確認金鑰、模型、網路、帳號額度；本機功能仍可使用。")
            return False
    st.session_state.ai_results[slot]=result
    st.session_state.last_analysis=result["text"]
    st.session_state.last_query=query
    refresh_sidebar()
    return True

def show_case_source(c):
    if c.get("source") == core.PUBLIC_SOURCE:
        st.caption("公開討論技巧摘要｜料理名稱為本系統分類，非本專題實測。評價為本機投票。")
        if c.get("source_url","").startswith("https://cooking.stackexchange.com/questions/"):
            st.caption("Seasoned Advice： "+c.get("source_title",""))
            st.link_button("查看原始社群討論", c["source_url"])

def show_cases(cases,title="查看相關料理案例",expanded=False,recommendation=False):
    with st.expander(f"{title}（{len(cases)} 筆）",expanded=expanded):
        if not cases:
            st.info("目前沒有足夠相關的案例；若使用 AI，僅能提供一般推論。")
            return
        real=sum(c["source"]=="使用者回報" for c in cases)
        public=sum(c["source"]==core.PUBLIC_SOURCE for c in cases)
        st.caption(f"公開社群整理 {public} 筆；使用者回報 {real} 筆；示範或測試資料 {len(cases)-real-public} 筆。排序分數不是正確率或成功率。")
        for c in cases:
            with st.container(border=True):
                st.markdown(f"**案例 #{c['id']}｜{c['recipe']}**")
                st.caption(f"{c['source']}｜{c['outcome']}｜排序 {c['score']*100:.1f} 分")
                st.write(c["problem"])
                st.write("可能原因／成功關鍵："+c["cause"])
                st.write("建議："+c["advice"])
                show_case_source(c)
                st.caption(f"{c.get('match_reason','')}｜{'關聯度' if recommendation else '文字相似度'} {c['similarity']:.1%}｜有用性 {c['helpfulness']:.1%}｜👍 {c.get('likes') or 0}　👎 {c.get('dislikes') or 0}")

def show_ai(slot,heading="AI 分析結果"):
    result=st.session_state.ai_results.get(slot)
    if not result: return
    st.subheader(heading)
    st.markdown(result["text"])
    if result["invalid"]:
        st.warning("AI 回答包含本次未提供的案例編號："+", ".join(map(str,result["invalid"]))+"。請勿將這些引用視為有效依據。")
    if result["cases"] and not result["cited"]:
        st.info("AI 未引用可核對的案例編號，無法確認建議依據。")
    if result["finish_reason"]=="length":
        st.warning("回答可能因輸出長度上限而截斷。")
    if result["log_error"]:
        st.warning("本次已收到 API 回應，但本機使用紀錄寫入失敗。請查看官方 Usage。")
    u=result["usage"]
    def fmt(x): return f"{x:,}" if x is not None else "未回傳"
    with st.expander("API 使用量與來源驗證",expanded=True):
        st.success("收到 OpenAI API 回應")
        st.caption(f"模型：{u['model']}｜耗時：{u['seconds']:.2f} 秒｜傳入案例：{u['case_count']} 筆")
        a,b,c=st.columns(3)
        a.metric("輸入 Tokens",fmt(u["prompt_tokens"]))
        b.metric("輸出 Tokens",fmt(u["completion_tokens"]))
        c.metric("總 Tokens",fmt(u["total_tokens"]))
        if result["cited"]:
            st.caption("有效案例編號："+", ".join("#"+str(x) for x in result["cited"])+"（僅驗證編號存在，不代表內容正確）")
        st.caption("實際費用以 OpenAI Usage Dashboard 為準；不自行推估扣款。")
    st.download_button("下載本次 AI 回答",result["text"],f"{slot}_analysis.txt",key=f"download_{slot}")

def current_pantry():
    available=[]
    for row in core.rows("pantry"):
        try:
            if date.fromisoformat(row["expiry"])>=date.today() and row["quantity"]>0: available.append(row)
        except (ValueError,TypeError): pass
    return available

def show_recipe(r):
    with st.container(border=True):
        st.subheader(r["name"])
        st.write(f"推薦 {r['score']*100:.1f} 分｜食材符合 {r['match']:.0%}｜{r['minutes']} 分鐘｜{r['level']}")
        st.progress(float(r["match"]))
        st.write("缺少食材："+("、".join(r["missing"]) or "無"))
        st.write("建議用量："+(r.get("quantities") or "未收錄詳細用量"))
        st.write("料理步驟："+r["steps"])
        if r.get("success_rate") is not None:
            st.caption(f"回報成功率：{r['success_rate']:.0%}（{r['report_count']} 筆使用者回報）")
        else: st.caption("無真實回報，成功率項以 0.5 中性值計算。")
        for item in r["missing"]:
            if item in core.SUBSTITUTES: st.caption(f"{item}：{core.SUBSTITUTES[item]}")
        saved=any(f["recipe"]==r["name"] for f in core.rows("favorites"))
        if st.button("已收藏" if saved else "加入收藏",disabled=saved,key=f"rec_fav_{r['id']}"):
            core.favorite(r["name"]);st.rerun()

st.title("SmartCook AI 智慧料理助手" if page=="系統首頁" else page)
st.caption("料理前準備・料理中診斷・料理後回饋｜Crowd Wisdom × LLM")
st.caption("教學原型：公開社群整理不是本專題實測，示範案例不是真實調查；AI 建議不可當作食品安全證明。")

if page=="系統首頁":
    cs=core.rows("cases")
    real=[c for c in cs if c["source"]=="使用者回報"]
    a,b,c,d,e=st.columns(5)
    a.metric("資料庫食譜",len(core.rows("recipes")));b.metric("公開社群經驗",sum(x["source"]==core.PUBLIC_SOURCE for x in cs));c.metric("示範案例",sum(x["source"]=="示範資料" for x in cs));d.metric("使用者回報",len(real));e.metric("測試案例",sum(x["source"]=="測試資料" for x in cs))
    st.caption("公開社群經驗來自 Seasoned Advice 的料理討論摘要，可在「經驗分享與評價」查閱原始連結；不納入自報成功率。")
    cols=st.columns(3)
    for col,(title,detail) in zip(cols,[("料理前","食譜推薦、食材替代、智慧冰箱、食譜收藏"),("料理中","失敗分析、緊急補救、比例分析、照片辨識"),("料理後","經驗分享、成功率、數據統計及個人紀錄")]):
        with col.container(border=True):
            st.subheader(title);st.write(detail)
    st.markdown("**群眾智慧循環：** 分享經驗 → 儲存 → 評價 → 檢索排序 → AI 分析 → 再回饋")
    st.info("請從左側選取功能。無 API Key 仍可使用本機推薦、檢索、統計與管理功能。設定金鑰後，只有按下 AI 分析或推薦等按鈕才會呼叫 API。")
    st.caption("資料與操作紀錄儲存在本機 cooking.db；多人同時使用公用網頁時資料並非個人隔離。")

elif page=="食譜推薦":
    st.subheader("選擇目前擁有的食材")
    groups={g:sorted(set(core.ingredients(values))) for g,values in core.GROUPS.items()}
    known={x for group in groups.values() for x in group}
    database={x for recipe in core.rows("recipes") for x in core.ingredients(recipe["ingredients"])}
    groups["其他與自訂"]=sorted((database|{r["name"] for r in core.rows("custom_ingredients")})-known)
    have=[]
    cols=st.columns(2)
    for i,(category,options) in enumerate(groups.items()):
        with cols[i%2].expander(category,expanded=False):
            have.extend(st.multiselect("選擇食材",options,key=f"food_{category}"))
    custom=st.text_input("自訂食材（逗號分隔）",placeholder="例如：椰奶、韓式辣醬、杏仁")
    custom_list=core.ingredients(custom)
    if st.button("儲存自訂食材",disabled=not custom_list):
        core.save_ingredients(custom_list);st.success("下次可從其他與自訂分類選取。")
    use_pantry=st.checkbox("加入冰箱內未超過標示效期的食材")
    inventory=current_pantry() if use_pantry else []
    have=core.ingredients(have+custom_list+[r["name"] for r in inventory])
    st.write("目前食材："+"、".join(have) if have else "尚未選擇食材")
    if inventory: st.caption("冰箱效期不代表食品安全，仍須確認保存情況。")
    quantities=st.text_area("食材用量（選填）",placeholder="例如：雞蛋 2 顆、牛奶 100 ml",max_chars=1200)
    minutes=st.slider("可用時間（分鐘）",5,120,30)
    level=st.selectbox("料理程度",["不限","初學者","進階"])
    strict=st.checkbox("本機食譜嚴格限制時間",value=False)
    ai=st.checkbox("同時使用 AI 推薦（需 API Key）",value=bool(key))
    rag=st.checkbox("AI 參考群眾料理案例（RAG）",value=True,disabled=not ai)
    demo=st.checkbox("納入示範案例（教學用）",value=False,help="預設只檢索公開社群經驗與使用者真實回報。")
    tests=st.checkbox("納入功能測試案例（僅供展示）",value=False)
    if st.button("推薦食譜",type="primary"):
        clear_result("recommend")
        st.session_state.pop("recommend_snapshot",None)
        if not have: st.warning("請至少選擇一種食材。")
        else:
            results=core.recommend(have,minutes,level,strict)[:5]
            related=core.retrieve_for_recommendation(have,results[:3],k=5,include_test=tests,include_demo=demo)
            st.session_state.recommend_snapshot={"results":results,"cases":related,"have":have,"ai":ai,"rag":rag}
            if ai:
                context={"ingredients":have,"quantities":quantities or "使用者未提供，不可假設擁有足量",
                         "pantry_quantities":[{"name":x["name"],"quantity":x["quantity"],"unit":x["unit"]} for x in inventory],
                         "minutes":minutes,"level":level,
                         "database_candidates":[{"name":r["name"],"ingredients":r["ingredients"],"missing":r["missing"],"minutes":r["minutes"],"level":r["level"]} for r in results[:3]],
                         "mode":"群眾案例＋LLM" if rag else "僅 LLM（不提供料理案例）"}
                query=f"依現有食材與條件，優先推薦最多三道適合的料理。時間上限 {minutes} 分鐘；若超出請明確標示。提供建議用量、步驟、額外食材、替代方式、失敗預防及案例參考。"
                run_ai("recommend","食譜推薦（RAG）" if rag else "食譜推薦（無案例）",query,related if rag else [],context=context)
    saved_snapshot=st.session_state.get("recommend_snapshot")
    if saved_snapshot:
        st.divider()
        st.subheader("資料庫食譜推薦")
        st.caption("本次查詢食材："+"、".join(saved_snapshot["have"]))
        if not saved_snapshot["results"]: st.info("沒有食材重疊且符合篩選條件的本機食譜；AI 可另行建議。")
        for r in saved_snapshot["results"]: show_recipe(r)
        st.caption("分數＝60% 食材符合度＋20% 時間符合度＋20% 自報成功率（缺資料以 0.5 計）。基本調味料未必列全。")
        show_cases(saved_snapshot["cases"],"本次檢索的料理經驗",expanded=True,recommendation=True)
        if saved_snapshot["ai"] and not saved_snapshot["rag"]:
            st.info("本次選擇無案例模式：上述案例只在頁面展示，未送入 AI。")
        show_ai("recommend","AI 智慧食譜推薦")

elif page in ("食材替代","失敗原因分析","緊急補救"):
    recipe=st.text_input("料理名稱",placeholder="例如：海綿蛋糕",max_chars=100)
    item=st.text_input("缺少的食材",max_chars=80) if page=="食材替代" else ""
    if core.normalize(item) in core.SUBSTITUTES: st.info("本機替代建議："+core.SUBSTITUTES[core.normalize(item)])
    problem=st.text_area("描述食材、用量、設備、料理過程或問題",placeholder="例如：蛋糕出爐後中間塌陷",max_chars=2500)
    ai=st.checkbox("使用 AI 分析",value=bool(key))
    demo=st.checkbox("納入示範案例（教學用）",value=False)
    tests=st.checkbox("納入功能測試案例",value=False)
    if st.button("開始分析",type="primary"):
        clear_result(page);st.session_state.pop("case_"+page,None)
        if not recipe.strip() or not (item.strip() or problem.strip()):
            st.warning("請填寫料理名稱與問題。")
        else:
            q=f"{recipe} {item} {problem}"
            related=core.retrieve(q,recipe=recipe,include_test=tests,include_demo=demo)
            st.session_state["case_"+page]=related
            if ai: run_ai(page,page,f"{page}：{q}",related)
    if "case_"+page in st.session_state:
        show_cases(st.session_state["case_"+page],expanded=True)
        show_ai(page)

elif page=="難度與成功率":
    names=sorted({r["name"] for r in core.rows("recipes")}|{c["recipe"] for c in core.rows("cases") if c["source"]=="使用者回報"})
    name=st.selectbox("料理",names)
    n,c,t=core.stats(name)
    a,b,d=st.columns(3);a.metric("使用者回報筆數",n);b.metric("自報成功率",f"{c:.0%}" if c is not None else "資料不足");d.metric("平均時間",f"{t:.1f} 分鐘" if t is not None else "資料不足")
    st.write("預設難度："+next((r["level"] for r in core.rows("recipes") if r["name"]==name),"尚未標註"))
    st.caption("預設難度為人工標註；成功率僅統計使用者回報，不包含公開社群整理、示範或測試資料，也不代表實際成功機率。")
    show_cases(core.retrieve(name,k=5,recipe=name,include_demo=False))

elif page=="食材比例分析":
    name=st.selectbox("參考配方",list(core.FORMULAS))
    ref=core.FORMULAS[name]
    anchor=st.selectbox("比例基準食材",list(ref))
    amounts={item:st.number_input(f"{item}（{unit}）",min_value=0.0,value=float(base),key=f"ratio_{name}_{item}") for item,(base,unit) in ref.items()}
    st.caption("參考配方為教學範例；以基準食材等比例縮放。偏差超過 20% 為提示門檻，不能代表必然失敗。")
    ai=st.checkbox("同時使用 AI 說明",value=bool(key))
    if st.button("分析比例",type="primary"):
        clear_result("ratio");st.session_state.pop("ratio_snapshot",None)
        try:
            result=core.compare_ratio(name,amounts,anchor)
        except ValueError as e: st.warning(str(e))
        else:
            st.session_state.ratio_snapshot={"name":name,"result":result}
            if ai:run_ai("ratio",page,f"料理：{name}。比較目前用量與參考配方，說明可能影響與調整方式；不要將參考配方當成唯一標準。",core.retrieve(name,recipe=name,include_demo=False),context={"ratio":result})
    snap=st.session_state.get("ratio_snapshot")
    if snap:
        st.write("本次分析："+snap["name"]);st.dataframe(snap["result"],use_container_width=True)
        for r in snap["result"]:
            d=r["偏差 (%)"]
            if abs(d)>20: st.warning(f"{r['食材']} 相對參考配方{'偏多' if d>0 else '偏少'} {abs(d):.1f}%")
        if all(abs(r["偏差 (%)"])<=20 for r in snap["result"]):st.success("各項用量在參考提示範圍內，不代表保證成功。")
        show_ai("ratio")

elif page=="料理照片辨識":
    name=st.text_input("料理名稱",max_chars=100)
    detail=st.text_area("料理過程與問題",placeholder="例如：烘烤後表面焦黑",max_chars=2000)
    photo=st.file_uploader("上傳料理照片",type=["jpg","jpeg","png","webp"])
    st.caption("按下分析後，照片與描述會傳至 OpenAI API；請勿上傳含個資的照片。照片不能證明內部熟度或食品安全。")
    if photo and photo.size<=10*1024*1024:st.image(photo,width=320)
    if st.button("分析照片",type="primary"):
        clear_result("photo")
        if not photo or not name.strip():st.warning("請輸入料理名稱及上傳照片。")
        elif photo.size>10*1024*1024:st.warning("照片必須小於或等於 10 MB。")
        else:
            mime={"jpg":"image/jpeg","jpeg":"image/jpeg","png":"image/png","webp":"image/webp"}.get(photo.name.rsplit(".",1)[-1].lower(),"")
            related=core.retrieve(name+" "+detail,recipe=name,include_demo=False)
            run_ai("photo",page,f"料理：{name}；描述：{detail}。區分可見外觀、可能原因及無法確認的事項，提供改善方式。",related,photo=(mime,photo.getvalue()))
    if st.session_state.ai_results.get("photo"):show_cases(st.session_state.ai_results["photo"]["cases"])
    show_ai("photo")

elif page=="經驗分享與評價":
    st.caption("請勿填寫個資。真實回報列入自報統計；功能測試請勾選測試資料，避免污染研究結果。")
    with st.form("experience",clear_on_submit=False):
        name=st.text_input("料理名稱",max_chars=100)
        outcome=st.radio("料理結果",["成功","失敗"],horizontal=True)
        problem=st.text_area("料理情況",max_chars=1000)
        cause=st.text_area("可能原因或成功關鍵",max_chars=1000)
        advice=st.text_area("改善方式或心得",max_chars=1000)
        tags=st.text_input("使用食材（逗號分隔，推薦檢索會參考）",max_chars=500)
        minutes=st.number_input("製作時間（分鐘）",min_value=1,max_value=600,value=20)
        test=st.checkbox("這是功能測試，不是真實料理回報")
        if st.form_submit_button("新增經驗",type="primary"):
            try:cid=core.add_case((name,outcome,problem,cause,advice,int(minutes)),tags,source="測試資料" if test else "使用者回報")
            except ValueError as err:st.warning(str(err))
            else:st.success(f"已新增案例 #{cid}。可回到食譜推薦或失敗分析重新檢索。")
    st.subheader("瀏覽料理案例")
    search=st.text_input("搜尋料理或問題",max_chars=100)
    source=st.selectbox("資料來源",["全部",core.PUBLIC_SOURCE,"使用者回報","示範資料","測試資料"])
    all_cases=sorted(core.rows("cases"),key=lambda c:c["id"],reverse=True)
    filtered=[c for c in all_cases if (source=="全部" or c["source"]==source) and (not search.strip() or search.strip().casefold() in " ".join(str(c.get(x) or "") for x in ("recipe","problem","cause","tags","advice","source_title")).casefold())]
    voted={r["case_id"] for r in core.rows("case_votes") if r["session_id"]==st.session_state.session_id}
    if not filtered:st.info("沒有符合條件的案例。")
    st.caption(f"符合條件：{len(filtered)} 筆｜公開社群摘要保留原始討論連結，並不代表正式驗證。")
    if source==core.PUBLIC_SOURCE and filtered:
        fields=["id","recipe","outcome","problem","cause","advice","tags","source","source_title","source_url","likes","dislikes"]
        st.download_button("匯出目前公開社群案例 CSV",pd.DataFrame(filtered)[fields].to_csv(index=False).encode("utf-8-sig"),"public_community_cases.csv","text/csv")
    st.caption("同一瀏覽器工作階段每筆案例只能投一次；重新建立工作階段仍可能再次投票，並非正式防灌票機制。")
    for c in filtered:
        with st.expander(f"#{c['id']} {c['recipe']}｜{c['outcome']}｜{c['problem']}｜{c['source']}"):
            st.write("食材／技巧標籤："+(c.get("tags") or "未提供"))
            st.write("可能原因／成功關鍵："+c["cause"]);st.write("改善方式："+c["advice"])
            show_case_source(c)
            a,b=st.columns(2);disabled=c["id"] in voted
            if a.button(f"👍 有幫助（{c['likes'] or 0}）",key=f"yes_{c['id']}",disabled=disabled):
                core.vote(c["id"],True,st.session_state.session_id);st.rerun()
            if b.button(f"👎 沒有幫助（{c['dislikes'] or 0}）",key=f"no_{c['id']}",disabled=disabled):
                core.vote(c["id"],False,st.session_state.session_id);st.rerun()
            if c["source"]=="測試資料":
                if st.button("刪除此測試案例",key=f"testdel_{c['id']}"):
                    core.delete_test_case(c["id"]);st.rerun()

elif page=="料理數據儀表板":
    cs=[c for c in core.rows("cases") if c["source"]=="使用者回報"]
    st.caption("只統計使用者自報資料，不含公開社群整理、示範或測試案例。")
    if not cs:st.info("目前沒有真實使用者回報，請先透過經驗分享新增實際料理經驗。")
    else:
        df=pd.DataFrame(cs)
        a,b,c=st.columns(3);a.metric("回報筆數",len(df));b.metric("自報成功率",f"{(df.outcome=='成功').mean():.0%}");c.metric("平均時間",f"{df.minutes.mean():.1f} 分鐘")
        st.subheader("料理回報次數");st.bar_chart(df.recipe.value_counts())
        st.subheader("各料理成功／失敗次數");st.bar_chart(pd.crosstab(df.recipe,df.outcome))
        fail=df.loc[df.outcome=="失敗","problem"]
        if not fail.empty:st.subheader("失敗情況（原始描述）");st.bar_chart(fail.value_counts())
        fields=["id","recipe","outcome","problem","cause","advice","minutes","source","likes","dislikes"]
        st.dataframe(df[fields],use_container_width=True);st.download_button("匯出真實回報 CSV",df[fields].to_csv(index=False).encode("utf-8-sig"),"cooking_reports.csv","text/csv")

elif page=="智慧冰箱管理":
    with st.form("pantry_add"):
        name=st.text_input("食材名稱",max_chars=80)
        a,b=st.columns(2);qty=a.number_input("數量",min_value=0.01,value=1.0);unit=b.selectbox("單位",["g","kg","ml","L","顆","份","包"])
        a,b=st.columns(2);purchased=a.date_input("購買日期",value=date.today());expiry=b.date_input("標示有效日期",value=date.today()+timedelta(days=3))
        if st.form_submit_button("新增庫存",type="primary"):
            try:core.add_pantry(name,qty,unit,purchased,expiry)
            except ValueError as e:st.warning(str(e))
            else:st.success("已新增庫存")
    st.caption("效期提醒僅依輸入日期計算，不代表食品安全；保存不當或有腐敗疑慮請勿食用。")
    for r in sorted(core.rows("pantry"),key=lambda x:x["expiry"]):
        with st.container(border=True):
            st.write(f"**{r['name']}**｜{r['quantity']:g} {r['unit']}｜效期 {r['expiry']}")
            try:days=(date.fromisoformat(r["expiry"])-date.today()).days
            except (ValueError,TypeError):st.warning("舊資料日期格式無效，請重新新增後移除舊庫存。")
            else:
                if days<0:st.error("已超過標示效期")
                elif days<=3:st.warning(f"距標示效期 {days} 天")
                else:st.caption(f"距標示效期 {days} 天")
            q=st.number_input("剩餘數量",min_value=0.0,value=float(r["quantity"]),key=f"qty_{r['id']}")
            a,b=st.columns(2)
            if a.button("更新數量",key=f"upd_{r['id']}"):core.update_pantry(r["id"],q);st.rerun()
            if b.button("移除",key=f"del_{r['id']}"):core.remove_pantry(r["id"]);st.rerun()
    available=current_pantry()
    urgent={core.normalize(r["name"]) for r in available if (date.fromisoformat(r["expiry"])-date.today()).days<=3}
    st.subheader("庫存食譜推薦")
    results=core.recommend([r["name"] for r in available],60)
    results.sort(key=lambda r:(len(urgent & set(core.ingredients(r["ingredients"]))),r["score"]),reverse=True)
    for r in results[:5]:st.write(f"{r['name']}｜食材符合 {r['match']:.0%}｜缺少：{'、'.join(r['missing']) or '無'}")
    if not results:st.info("目前沒有符合的庫存食譜。")

elif page=="個人料理紀錄":
    with st.form("journal_add"):
        name=st.text_input("料理名稱",max_chars=100)
        outcome=st.radio("結果",["成功","失敗","尚未完成"],horizontal=True)
        notes=st.text_area("料理過程與改善心得",max_chars=3000)
        analysis=st.text_area("分析結果（可編輯或清除）",value=st.session_state.get("last_analysis",""),max_chars=10000)
        if st.form_submit_button("儲存紀錄"):
            if not name.strip() or not notes.strip():st.warning("請填寫料理名稱及心得。")
            else:core.add_journal(name.strip(),outcome,notes,analysis);st.success("已儲存")
    records=core.rows("journal")
    for r in reversed(records):
        with st.expander(f"{r['created']}｜{r['recipe']}｜{r['outcome']}"):
            st.write(r["notes"]);st.markdown(r["analysis"] or "")
            if st.button("刪除紀錄",key=f"jdel_{r['id']}"):core.remove_journal(r["id"]);st.rerun()
    if records:st.download_button("匯出料理紀錄 CSV",pd.DataFrame(records).to_csv(index=False).encode("utf-8-sig"),"journal.csv","text/csv")
    else:st.info("尚無料理紀錄。")

elif page=="食譜收藏":
    recipes=core.rows("recipes")
    name=st.selectbox("選擇資料庫食譜",[r["name"] for r in recipes])
    if st.button("加入收藏"):core.favorite(name);st.success("已收藏")
    saved={r["recipe"] for r in core.rows("favorites")}
    for r in recipes:
        if r["name"] in saved:
            with st.container(border=True):
                st.subheader(r["name"]);st.write(r.get("quantities") or r["ingredients"]);st.write(r["steps"])
                if st.button("取消收藏",key=f"fav_{r['id']}"):core.favorite(r["name"],False);st.rerun()
    if not saved:st.info("尚無收藏。")
    st.caption("目前收藏限本機資料庫食譜。AI 回答可下載或存入個人料理紀錄。")

elif page=="API 使用紀錄":
    u=core.usage_summary()
    a,b,c,d=st.columns(4);a.metric("本機成功回應",u["calls"]);b.metric("輸入 Tokens",f"{u['input']:,}");c.metric("輸出 Tokens",f"{u['output']:,}");d.metric("總 Tokens",f"{u['tokens']:,}")
    st.caption("只統計此版本資料庫內已收到的 API 回應，不代表整個 OpenAI 帳戶用量。缺回傳用量的請求不計入已知 Token；失敗請求可能仍有提供者端紀錄。")
    if u["unknown"]:st.warning(f"{u['unknown']} 筆回應未提供總 Token。")
    items=core.rows("api_usage")
    if items:
        df=pd.DataFrame(items).sort_values("id",ascending=False)
        cols=["created","feature","model","prompt_tokens","completion_tokens","total_tokens","seconds","case_count"]
        st.dataframe(df[cols],use_container_width=True)
        st.bar_chart(df.groupby("feature")["total_tokens"].sum())
        st.download_button("匯出 API 使用紀錄 CSV",df[cols].to_csv(index=False).encode("utf-8-sig"),"api_usage.csv","text/csv")
    else:st.info("目前沒有 API 紀錄；請先執行 AI 推薦或分析。")
    st.markdown("[查看 OpenAI 官方 Usage Dashboard](https://platform.openai.com/usage)。費用以官方帳單為準。")

elif page=="A/B 實驗比較":
    st.caption("比較同一個問題與同一模型，有無加入群眾案例。每按一次會各呼叫模型一次（共兩次 API），需付費；不代表正式研究結果。")
    name=st.text_input("料理名稱",value="海綿蛋糕",max_chars=100)
    problem=st.text_area("實驗問題",value="蛋糕烤完後出現塌陷，可能原因及改善方式？",max_chars=2500)
    demo=st.checkbox("納入示範案例（教學用）",value=False)
    if st.button("執行 A/B 比較（2 次 API 請求）",type="primary"):
        clear_result("ab_a");clear_result("ab_b")
        if not name.strip() or not problem.strip():st.warning("請輸入料理名稱及問題。")
        elif not key:st.info("需要 API Key，尚未發送請求。")
        else:
            q=name+"："+problem
            related=core.retrieve(q,recipe=name,k=5,include_demo=demo)
            if not related:st.warning("沒有相關案例，兩組可能同樣是一般回答，無法評估案例效果。")
            if run_ai("ab_a","實驗 A：一般 LLM",q,[]):
                run_ai("ab_b","實驗 B：案例＋LLM",q,related)
    a,b=st.columns(2)
    with a:show_ai("ab_a","A｜一般 LLM")
    with b:
        if st.session_state.ai_results.get("ab_b"):show_cases(st.session_state.ai_results["ab_b"]["cases"],"B 組提供案例")
        show_ai("ab_b","B｜群眾案例＋LLM")
    st.caption("建議以相同問題重複測試，由實際評估者盲評正確性、完整性、實用性與案例可追溯性；不可直接把單次回答當作效益證明。")
