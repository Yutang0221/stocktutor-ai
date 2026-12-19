# 股學堂 StockTutor
在目前這台電腦雙擊 start.cmd 啟動，保留命令視窗。按 Ctrl+C 停止。若已有網站執行，直接使用已開啟的網址。

## 重新安裝
在此目錄用 PowerShell 執行
```
uv venv --python 3.12
uv pip install -r requirements.txt
.venv\Scripts\python.exe test_app.py
.venv\Scripts\python.exe -m streamlit run app.py --server.address localhost
```

## 啟用 Gemini
在 .streamlit 資料夾新增 secrets.toml，填入下列設定後重啟。模型請依帳戶可用的 generateContent 模型調整。金鑰只放在本機或雲端 Secrets，不要截圖或上傳。
```toml
GEMINI_API_KEY = "填入自己的金鑰"
GEMINI_MODEL = "gemini-3.1-flash-lite"
```
[申請金鑰](https://aistudio.google.com/apikey) · [Gemini 文件](https://ai.google.dev/gemini-api/docs/quickstart)

沒設定金鑰時，以固定教材和本機題庫練習。設定後，提問與最近六則訊息、出題要求及錯題選項可能傳給 Gemini。模型可能產生錯誤或消耗額度。計算題由模型提供參數，程式檢查範圍並計算答案。觀念題由模型改寫題幹，仍需核對是否符合原意。連線失敗時回到內建內容。紀錄僅保留在目前 Streamlit 連線。

## 展示與檢查
選本益比，調整股價和每股盈餘，進入家教提問，再切換程度追問。進入測驗故意選錯，檢查解析和學習成果。六組提問見 tutor.py 的 QUESTIONS。test_app.py 只驗證教材模式。正式展示前另外記錄真實模型回覆及 Prompt 調整前後截圖，Prompt 在 tutor.py 和 app.py。

教材採用虛構案例，殖利率限現金股利。延伸閱讀 [證交所投資人知識網](https://investoredu.twse.com.tw/Pages/TWSE_InvestmentQA.aspx?ID=1)。

