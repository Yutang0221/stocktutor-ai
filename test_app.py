import os
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from tutor import QUESTIONS, TOPICS

def test_flow():
    with patch.dict(os.environ, GEMINI_API_KEY=""):
        a = AppTest.from_file("app.py", default_timeout=12).run()
        def click(name):
            next(b for b in a.button if b.label==name).click().run()
            assert not a.exception
        for t,topic in enumerate(TOPICS):
            a.sidebar.radio[0].set_value("首頁").run()
            a.button[t].click().run()
            click("我有問題")
            examples = []
            for _ in range(4):
                click("再舉一個例子")
                assert TOPICS[t] in a.session_state.history[-1][2]
                examples.append(a.session_state.history[-1][1])
            assert len(set(examples)) == 4
            for q in QUESTIONS[t]:
                click(q)
                assert topic in a.session_state.history[-1][1]
            click("試試小測驗 →")
            for kind in ["計算題","觀念題"]:
                a.main.radio[0].set_value(kind).run()
                r = a.session_state.quiz
                assert not a.info and not a.warning
                choice = next(x for x in r["options"] if (x==r["answer"])==(kind=="計算題"))
                a.main.radio[1].set_value(choice).run()
                click("送出答案")
                assert a.info
                click("再練一題")
        a.sidebar.radio[0].set_value("學習成果").run()
        assert a.metric[-1].value=="50%" and len(a.expander)==3

def test_stream():
    import io
    from tutor import generate, wants_example
    assert wants_example("可以再給我另外一個例子嗎？")
    assert not wants_example("請用股價 80 元舉例")
    data = b'data: {"candidates":[{"content":{"parts":[{"text":"a"}]}}]}\n\ndata: {"candidates":[{"content":{"parts":[{"text":"b"}]},"finishReason":"STOP"}]}\n'
    updates = []
    with patch("urllib.request.urlopen", return_value=io.BytesIO(data)):
        assert generate("mock", "mock", 0, "", "", updates.append) == "ab"
    assert updates == ["a", "ab"]

if __name__ == "__main__":
    test_stream()
    test_flow()
    print("PASS")
