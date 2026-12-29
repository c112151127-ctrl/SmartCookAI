"""離線測試：不需 API Key，不發送網路請求，不修改使用者的資料庫。"""
import json
import sqlite3
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace

import core
from ai_service import build_messages, request_ai, citation_check

class SmartCookTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.old=core.DB
        core.DB=Path(self.tmp.name)/"test.db"
        core.init()
    def tearDown(self):
        core.DB=self.old
        self.tmp.cleanup()

    def test_init_and_sources(self):
        self.assertEqual(len(core.rows("recipes")),28)
        self.assertEqual(len(core.rows("cases")),30)
        core.init()
        self.assertEqual(len(core.rows("cases")),30)
        self.assertEqual(core.stats("蛋炒飯"),(0,None,None))

    def test_recommend_curry(self):
        have=["豬肉末","意大利麵","咖哩塊","洋蔥"]
        found=core.recommend(have,30,"初學者")
        self.assertEqual(found[0]["name"],"咖哩豬絞肉義大利麵")
        self.assertEqual(found[0]["match"],1)
        self.assertAlmostEqual(found[0]["score"],.9)
        self.assertEqual(core.recommend(["未收錄食材"],30),[])
        self.assertEqual(core.recommend([],30),[])
        self.assertTrue(all(r["minutes"]<=15 for r in core.recommend(have,15,strict_time=True)))

    def test_retrieval_ranking(self):
        found=core.retrieve("海綿蛋糕烤完塌陷",recipe="海綿蛋糕")
        self.assertTrue(found)
        self.assertEqual(found[0]["recipe"],"海綿蛋糕")
        self.assertIn("塌陷",found[0]["problem"])
        self.assertAlmostEqual(found[0]["score"],.8*found[0]["similarity"]+.2*found[0]["helpfulness"])
        self.assertEqual(core.retrieve("極罕見星際零件"),[])
        self.assertEqual(core.retrieve(""),[])

    def test_recommend_includes_cases(self):
        have=["豬絞肉","義大利麵","咖哩塊","洋蔥"]
        results=core.recommend(have,30)
        found=core.retrieve_for_recommendation(have,results[:3])
        self.assertTrue(found)
        self.assertLessEqual(len(found),5)
        self.assertTrue(any(c["recipe"]=="咖哩豬絞肉義大利麵" for c in found))
        self.assertEqual(len({c["id"] for c in found}),len(found))
        self.assertTrue(all(c["same_recipe"] or c["matched_ingredients"] for c in found))
        self.assertEqual(core.retrieve_for_recommendation(["不知名食材"]),[])
        self.assertEqual(core.retrieve_for_recommendation([]),[])
        # 未被收錄為固定食譜的料理，仍藉由標籤找到。
        cid=core.add_case(("椰香豬肉","失敗","醬汁太濃","收汁過久","調整水分",25),"椰奶,豬絞肉","測試資料")
        self.assertEqual(core.retrieve_for_recommendation(["椰奶"]),[])
        self.assertEqual(core.retrieve_for_recommendation(["椰奶"],include_test=True)[0]["id"],cid)

    def test_votes_and_feedback(self):
        cid=core.add_case(("蛋炒飯","成功","實際回報","控制火力","分批炒",15),"白飯,雞蛋","使用者回報")
        self.assertEqual(core.stats("蛋炒飯"),(1,1.0,15.0))
        self.assertTrue(core.vote(cid,True,"session_a"))
        self.assertFalse(core.vote(cid,False,"session_a"))
        self.assertTrue(core.vote(cid,False,"session_b"))
        c=next(x for x in core.rows("cases") if x["id"]==cid)
        self.assertEqual((c["likes"],c["dislikes"]),(1,1))
        self.assertAlmostEqual(core.helpfulness(c),.5)
        tid=core.add_case(("蛋炒飯","失敗","測試","測試原因","測試建議",20),"白飯","測試資料")
        self.assertEqual(core.stats("蛋炒飯"),(1,1.0,15.0))
        self.assertTrue(core.delete_test_case(tid))
        self.assertFalse(core.delete_test_case(cid))

    def test_tools(self):
        core.save_ingredients(["椰奶","椰奶","鮮奶"])
        self.assertEqual({r["name"] for r in core.rows("custom_ingredients")},{"椰奶","牛奶"})
        amounts={"麵粉":200,"雞蛋":2,"牛奶":240,"泡打粉":8,"糖":15}
        result=core.compare_ratio("原味鬆餅",amounts,"麵粉")
        self.assertEqual(next(r for r in result if r["食材"]=="糖")["偏差 (%)"],-50)
        with self.assertRaises(ValueError):core.compare_ratio("原味鬆餅",dict(amounts,麵粉=0),"麵粉")
        today=date.today()
        core.add_pantry("鮮奶",300,"ml",today,today+timedelta(days=3))
        r=core.rows("pantry")[0];self.assertEqual(r["name"],"牛奶")
        core.update_pantry(r["id"],100);self.assertEqual(core.rows("pantry")[0]["quantity"],100)
        core.remove_pantry(r["id"]);self.assertEqual(core.rows("pantry"),[])
        core.favorite("蛋炒飯");core.favorite("蛋炒飯");self.assertEqual(len(core.rows("favorites")),1)
        core.favorite("蛋炒飯",False);self.assertEqual(core.rows("favorites"),[])
        core.add_journal("蛋炒飯","成功","心得","AI 記錄")
        r=core.rows("journal")[0];self.assertEqual(r["analysis"],"AI 記錄")
        core.remove_journal(r["id"]);self.assertEqual(core.rows("journal"),[])

    def test_mock_api_request_and_usage(self):
        cases=core.retrieve_for_recommendation(["豬絞肉","義大利麵","咖哩塊"],core.recommend(["豬絞肉","義大利麵","咖哩塊"],30)[:3])
        self.assertTrue(cases)
        cid=cases[0]["id"]
        capture={}
        def fake_create(**kwargs):
            capture.update(kwargs)
            return SimpleNamespace(id="mock-1",model="mock-model",
                choices=[SimpleNamespace(message=SimpleNamespace(content=f"分析【案例 #{cid}】。另有【案例 #999999】"),finish_reason="stop")],
                usage=SimpleNamespace(prompt_tokens=240,completion_tokens=60,total_tokens=300))
        client=SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=fake_create)))
        result=request_ai("fake-key","mock","食譜推薦（RAG）","推薦食譜",cases,client=client)
        payload=json.loads(capture["messages"][1]["content"])
        self.assertIn(cid,[x["id"] for x in payload["cases"]])
        self.assertEqual(result["cited"],[cid]);self.assertEqual(result["invalid"],[999999])
        self.assertEqual(core.usage_summary()["tokens"],300)
        self.assertEqual(core.rows("api_usage")[0]["case_count"],len(cases))
        self.assertNotIn("fake-key",str(core.rows("api_usage")))
        # 比對相同回應 ID 不重複紀錄。
        request_ai("fake-key","mock","食譜推薦（RAG）","推薦食譜",cases,client=client)
        self.assertEqual(core.usage_summary()["calls"],1)
        self.assertEqual(json.loads(build_messages("問題",[])[1]["content"])["cases"],[])
        pic=build_messages("分析圖片",[],("image/png",b"demo"))
        self.assertEqual(pic[1]["content"][1]["type"],"image_url")
        self.assertRaises(ValueError,build_messages,"問題",[],("image/gif",b"demo"))

    def test_old_database_migration(self):
        # 模擬最早版 ZIP 的資料庫結構，保留使用者既有食譜、回報與評價。
        core.DB=Path(self.tmp.name)/"old.db"
        with sqlite3.connect(core.DB) as c:
            c.executescript("""
            CREATE TABLE recipes(id INTEGER PRIMARY KEY,name TEXT UNIQUE,ingredients TEXT,minutes INTEGER,level TEXT,steps TEXT);
            CREATE TABLE cases(id INTEGER PRIMARY KEY,recipe TEXT,outcome TEXT,problem TEXT,cause TEXT,advice TEXT,minutes INTEGER,likes INTEGER DEFAULT 0,dislikes INTEGER DEFAULT 0,source TEXT);
            CREATE TABLE meta(key TEXT PRIMARY KEY);
            INSERT INTO meta VALUES('seed');
            INSERT INTO recipes VALUES(1,'自訂料理','雞蛋,香蕉',10,'初學者','我自己的步驟');
            INSERT INTO cases VALUES(1,'自訂料理','成功','我的真實回報','原因','建議',10,5,2,'使用者回報');
            """)
        core.init()
        self.assertEqual(next(r for r in core.rows("recipes") if r["id"]==1)["steps"],"我自己的步驟")
        self.assertEqual(core.stats("自訂料理"),(1,1,10))
        self.assertEqual(next(r for r in core.rows("cases") if r["id"]==1)["likes"],5)
        self.assertIn("tags",core.rows("cases")[0])
        self.assertEqual(core.rows("api_usage"),[])

if __name__=="__main__":
    unittest.main(verbosity=2)
