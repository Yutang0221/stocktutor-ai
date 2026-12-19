import os
import importlib
import inspect
import tutor
if "errors" not in inspect.signature(tutor.generate).parameters:
    importlib.reload(tutor)
import re
from tutor import example, wants_example, topic_for
import streamlit as st
from tutor import BOOK, TOPICS, MODES, QUESTIONS, make_quiz, generate

st.set_page_config(page_title="股學堂 · StockTutor", page_icon="🌱")
s = st.session_state
pages = ["首頁", "知識教室", "AI 家教", "互動測驗", "學習成果"]
for k, v in dict(page=pages[0], topic=TOPICS[0], mode=MODES[0], history=[], records=[], quiz=None, serial=0).items():
    s.setdefault(k, v)


def config(name, default=""):
    if os.getenv(name):
        return os.getenv(name)
    try:
        return st.secrets.get(name, default)
    except FileNotFoundError:
        return default


key = config("GEMINI_API_KEY")
model = config("GEMINI_MODEL", "gemini-3.1-flash-lite")


def go(i, topic=None):
    s.page = pages[i]
    if topic is not None:
        s.pop("last_topic", None)
        s.topic = TOPICS[topic]


def reset_quiz():
    s.quiz = None


def source(ok):
    return "Gemini · " + model if ok else ("模型未回應，改用內建教材" if key else "內建教材")


with st.sidebar:
    st.header("🌱 股學堂")
    st.caption("STOCKTUTOR   /   股市入門")
    st.radio("導覽", pages, key="page", label_visibility="collapsed")
    st.divider()
    st.selectbox("學習主題", TOPICS, key="topic", on_change=lambda: s.pop("last_topic", None))
    st.selectbox("解說程度", MODES, key="mode")
    st.caption("已設定 Gemini · " + model if key else "教材模式 · 尚未設定 Gemini 金鑰")
    st.caption("僅供教學，案例皆為虛構。學習紀錄限本次連線。")

t = TOPICS.index(s.topic)
b = BOOK[t]
p = pages.index(s.page)
st.caption(f"STOCKTUTOR    /    0{p+1}    /    {s.page}")
if p == 0:
    st.title("從一股開始，讀懂股票")
    st.write("選一個想弄懂的問題，跟著小禾公司的例子算一次，再試試自己的理解。")
    for i, title in enumerate(TOPICS):
        with st.container(border=True):
            col, action = st.columns([4, 1])
            col.subheader(f"0{i+1}　{title}")
            col.write(BOOK[i][0])
            action.button("開始學習", key=f"learn{i}", on_click=go, args=(1,i), type="primary")
    st.button("直接問家教 →", on_click=go, args=(2,))
elif p == 1:
    st.title(s.topic)
    st.write(b[MODES.index(s.mode)])
    st.info(b[3])
    st.subheader("自己算算看")
    a, c = st.columns(2)
    x = a.number_input(["公司總股數","股價（元）","股價（元）"][t], 1, 100000, [1000,100,60][t])
    y = c.number_input(["持有股數","每股盈餘（元）","每股年配息（元）"][t], 0, x if t==0 else 100000, min(x,10) if t==0 else [0,5,3][t])
    st.caption(b[2])
    st.metric(["持股比例","本益比","現金股息殖利率"][t], (f"{x/y:.2f} 倍" if y else "盈餘為零，無法計算") if t==1 else f"{y/x:.2%}")
    st.warning(b[4])
    st.button("我有問題", on_click=go, args=(2,))
    st.button("開始測驗 →", type="primary", on_click=go, args=(3,))
elif p == 2:
    st.title("想問點什麼？")
    st.caption("股市自由問答 · " + s.mode + " ｜ 可跨主題提問，未連接即時行情")
    if not key:
        st.info("目前提供教材查詢，無法理解任意問題或自訂數字。設定 Gemini 後可自由追問。")
    else:
        st.caption("問題及近期對話會送至 Gemini，請勿輸入個資。")
    for role, msg, label in s.history:
        with st.chat_message(role):
            st.write(msg)
            if label:
                st.caption(label)
    q = st.chat_input("例如：ETF 和個股差在哪？利率變動如何影響股價？", max_chars=1200)
    for col, item in zip(st.columns(2)*2, QUESTIONS[t]+["可以再簡單一點嗎？","再舉一個例子"]):
        if col.button(item, use_container_width=True):
            q = item
    def clear_chat():
        s.history.clear()
        s.pop("last_topic", None)
    st.button("清除對話", on_click=clear_chat)
    st.button("試試小測驗 →", on_click=go, args=(3,), type="primary")
    if q and q.strip():
        fresh = "last_topic" not in s
        j = topic_for(q, s.get("last_topic", t))
        s.last_topic = j
        d = BOOK[j]
        counts = s.setdefault("examples", [0, 0, 0])
        follow = wants_example(q) or q == "可以再簡單一點嗎？"
        local = fresh or not s.history or s.history[-2][1] in QUESTIONS[j] or s.history[-1][2].endswith("本機互動案例")
        if (re.search("今天|今日|現在|即時|最新|目前", q)
                and re.search("股價|報價|多少錢|成交價|收盤價", q)
                and not re.search("為什麼|如何計算|怎麼算|假設|如果", q)):
            label = "行情查詢指引 · 未連接即時行情"
            symbol = "台積電（2330）" if re.search("台積電|臺積電|2330", q) else "股票名稱或代號"
            reply = (f"目前無法直接讀取即時股價。查台股可到[證交所基本市況報導](https://mis.twse.com.tw/stock/index.jsp)，"
                     f"搜尋{symbol}，確認交易日期與報價時間。休市時顯示的可能是前一個交易日的價格。")
        elif wants_example(q) and local:
            reply = example(j, counts[j])
            counts[j] += 1
            label = TOPICS[j] + " · 本機互動案例"
        else:
            st.chat_message("user").write(q)
            output = st.chat_message("assistant").empty()
            output.caption("正在準備回答…")
            if fresh:
                s.context_start = len(s.history)
            recent = [(role, msg[:1200]) for role, msg, _ in s.history[s.get("context_start", 0):][-8:]]
            task = {"近期對話": recent, "最新問題": q}
            if q in QUESTIONS[j] or (follow and local):
                task["教材"] = [TOPICS[j], *d]
            compact = re.sub(r"\s+", "", q)
            code = re.search(r"(?<!\d)\d{4,6}[A-Z]?(?!\d)", compact)
            buy = bool(re.search(r"(?:怎麼|如何|怎樣|在哪裡|去哪裡|哪裡).{0,10}(?:買|下單|申購)|(?:購買|買入|下單).{0,12}(?:流程|步驟|操作)", compact)
                       and not re.search("美股|港股|海外|期貨|虛擬幣|該不該|值得|適合|要不要|買點|買幾|買多少", compact)
                       and (code or re.search("台積電|臺積電|股票|台股|券商|ETF|零股|下單|元大台灣", compact, re.I)))
            if buy:
                target = code.group() if code else "股票或 ETF 名稱或代號"
                if target == "0050" or "元大台灣50" in compact:
                    target = "0050（元大台灣50，台股 ETF）"
                elif target == "2330" or "台積電" in compact or "臺積電" in compact:
                    target = "台積電（2330）"
            errors = []
            reply = generate(key, model, j, s.mode, task, progress=output.markdown, errors=errors)
            if not reply and errors and ("503" in errors[-1] or "逾時" in errors[-1]):
                output.caption("連線暫時不穩，正在重試一次…")
                reply = generate(key, model, j, s.mode, task, progress=output.markdown, errors=errors)
            label = source(bool(reply))
            if not reply:
                if re.fullmatch(r"我?(?:想|要|想要)買(?:入|進)?.{1,12}(?:股票|ETF)[。？！?]?", compact, re.I):
                    label = "內建引導"
                    reply = "你想了解如何用券商 App 下單，還是想先了解這檔標的的業務、估值和風險？"
                elif buy:
                    label = "內建教材 · 台股交易流程"
                    reply = ("台股現股買進流程如下。\n\n"
                             "1. 向券商開立證券戶，設定交割帳戶。\n"
                             f"2. 在券商 App 搜尋{target}，確認股票名稱。\n"
                             "3. 選整股或零股。若只想買 1 股，選零股，數量填 1 股。\n"
                             "4. 核對買進方向、委託價格、數量及費用後再決定是否送出。\n"
                             "5. 送出委託不代表成交。查詢成交紀錄，並依券商通知準備交割款。\n\n"
                             "[證交所教學｜怎麼委託買賣？](https://academy.twse.com.tw/page/library/trade/1.html)")
                elif q in QUESTIONS[j] or (local and follow) or q in ("股票是什麼？", "本益比是什麼？", "股息殖利率是什麼？"):
                    reply = "相關教材 · " + TOPICS[j] + "\n\n" + "\n\n".join([d[0] if "簡單" in q else d[MODES.index(s.mode)], d[3], d[4]])
                else:
                    label = "Gemini 暫時無法回覆" if key else "教材模式"
                    reply = "目前未取得完整回答，請稍後再試。" if key else "設定 Gemini 後可自由提問。"
                if key:
                    label += " · Gemini " + (errors[-1] if errors else "未傳回完整內容")
        s.history.extend([("user", q, ""), ("assistant", reply, label)])
        st.rerun()
elif p == 3:
    st.title(s.topic + "練習")
    kind = st.radio("題型", ["計算題","觀念題"], horizontal=True, on_change=reset_quiz)
    ai_request = st.button("請 Gemini 另出一題", disabled=not key,
                           help="一般練習立即出題，只有選用 Gemini 才需要等待連線。")
    if ai_request or not s.quiz or s.quiz["topic"] != t or s.quiz["kind"] != kind:
        s.serial += 1
        variant = sum(r["topic"] == t and r["kind"] == kind for r in s.records) % 2
        if ai_request:
            with st.spinner("Gemini 正在出題…"):
                item, ai = make_quiz(key, model, t, s.mode, kind=="計算題", variant)
            label = source(True) if ai else "內建題庫（未取得可用的 AI 題目）"
        else:
            from tutor import exercise
            item = exercise(t, kind=="計算題", variant)
            label = "內建題庫"
        s.quiz = dict(topic=t, kind=kind, **item, label=label)
    r = s.quiz
    done = "choice" in r
    st.caption("出題來源 · " + r["label"] + " ｜ 由程式判分")

    st.subheader(r["q"])
    if not done:
        choice = st.radio("選擇你的答案", r["options"], index=None, key=f"answer{s.serial}")
        if st.button("送出答案", type="primary", disabled=choice is None):
            r.update(choice=choice, ok=choice==r["answer"], feedback="")
            s.records.append(r)
            st.rerun()
    else:
        if r["ok"]:
            st.success("答對了！你選了 " + r["choice"])
        else:
            st.warning(f"你選了 {r['choice']}，正確答案是 {r['answer']}。")
        st.info(r["why"])
        if not r["ok"]:
            if not r["feedback"] and key and st.button("請 Gemini 分析我的錯誤"):
                output = st.empty()
                output.caption("正在分析錯因…")
                r["feedback"] = generate(key, model, t, s.mode, f"題目 {r['q']}，學生選 {r['choice']}，正解 {r['answer']}，依據 {r['why']}。用一百字內說明可能混淆處與檢查方法。", progress=output.markdown)
                output.empty()
                if not r["feedback"]:
                    st.caption("這次沒收到 Gemini 回覆，可稍後重試。")
            st.caption(source(True) if r["feedback"] else "教材補充")
            st.write(r["feedback"] or b[4] + " 可以對照這個例子：" + b[5])
        st.button("再練一題", on_click=reset_quiz, type="primary")
        st.button("查看成果", on_click=go, args=(4,))
else:
    st.title("本次學習成果")
    n = len(s.records)
    right = sum(r["ok"] for r in s.records)
    for col, name, val in zip(st.columns(4), ["已作答","答對","答錯","正確率"], [n,right,n-right,f"{right/n:.0%}" if n else "—"]):
        col.metric(name,val)
    scores = []
    for i, title in enumerate(TOPICS):
        rows = [r for r in s.records if r["topic"]==i]
        rate = sum(r["ok"] for r in rows)/len(rows) if rows else 0
        st.progress(rate, text=title + (f"　{rate:.0%} · {len(rows)} 題" if rows else "　尚未練習"))
        if rows and rate < 1:
            scores.append((rate,i))
    if scores:
        i = min(scores)[1]
        st.button("建議先複習 → " + TOPICS[i], on_click=go, args=(1,i), type="primary")
        for i,r in enumerate(reversed(s.records)):
            if not r["ok"]:
                with st.expander(r["q"]):
                    st.write(f"你的答案為 {r['choice']}，正解為 {r['answer']}。")
                    st.write(r["why"])
                    st.write(r["feedback"] or BOOK[r["topic"]][4])
    else:
        st.write("目前沒有錯題。")
    st.button("前往練習", on_click=go, args=(3,))

